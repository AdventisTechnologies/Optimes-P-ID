"""
CadOCR & Auto-Ballooning FAI Web Application Backend Server
FastAPI server providing REST APIs for Multi-Branch CAD Processing, OCR, YOLO GD&T,
Auto-Ballooning Inspection, AS9102 Reporting, and Static Frontend Serving.
"""

import sys
if __name__ == "__main__":
    print("[INFO] Starting Optimus P&ID Backend Server...", flush=True)
    print("[INFO] Loading libraries and deep learning models (PaddleOCR, PyTorch, OpenCV)... Please wait ~10s.", flush=True)

import os
try:
    import torch
except Exception:
    pass
import time
import threading
import re
import urllib.parse
import glob
import io
import zipfile
import datetime
import json
import uuid
import shutil
import cv2
import numpy as np
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, File, UploadFile, HTTPException, Query, Body, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Pipeline modules for Optimus P&ID
import pymupdf
from main import (
    process_pdf,
    run_ocr_and_ballooning_pipeline,
    download_outputs,
    process_multipage_pdf,
    parse_page_selection
)
from pid_association import PIDAssociationEngine, export_bom_csv
import database

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOADS_DIR = os.path.join(BASE_DIR, "downloads")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.append(SCRIPTS_DIR)
try:
    from generate_bom_categorized import build_categorized_bom
except Exception:
    build_categorized_bom = None
os.makedirs(DOWNLOADS_DIR, exist_ok=True)
os.makedirs(FRONTEND_DIR, exist_ok=True)

app = FastAPI(
    title="Optimus P&ID Inspection & Auto-Ballooning API",
    description="High-precision P&ID Diagram OCR, YOLO Equipment & Symbol Detection, Multi-Branch Layers & Inspection Backend",
    version="2.2.0"
)

# CORS middleware for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class MeasurementPayload(BaseModel):
    balloon_number: int
    measured_value: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class BatchMeasurementsPayload(BaseModel):
    measurements: List[MeasurementPayload]


# Legacy mechanical CAD files to strictly ignore (preventing CAD shaft/part blueprints from showing in P&ID app)
CAD_IGNORE_IDS = {
    "1", "11", "24", "324", "3b", "43", "8", "9", "NumberTest1B", "Test2", "f2",
    "architecture_diagram", "page_10", "1789037548936-246ad59b-788f-43e6-abfc-61cf8b81498a_5"
}

_PDF_PAGE_COUNT_CACHE: Dict[str, int] = {}


def get_available_documents() -> List[Dict[str, Any]]:
    """Scan workspace and downloads to list all available P&ID drawings and their processing status."""
    docs = {}
    
    # 1. Look for existing raw P&ID drawings in project root (excluding legacy CAD samples)
    candidate_extensions = [".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"]
    search_dirs = [BASE_DIR, os.path.join(BASE_DIR, "samples")]
    
    for s_dir in search_dirs:

        if not os.path.exists(s_dir):
            continue
        for ext in candidate_extensions:
            for fpath in glob.glob(os.path.join(s_dir, f"*{ext}")):
                fname = os.path.basename(fpath)
                # Ignore output/generated images in root
                if fname.startswith("output_") or fname.startswith("test_") or fname.startswith("crop_"):
                    continue
                base_id = os.path.splitext(fname)[0]
                if base_id in CAD_IGNORE_IDS:
                    continue
                if base_id not in docs:
                    total_pages = 1
                    if fpath.lower().endswith(".pdf"):
                        if fpath in _PDF_PAGE_COUNT_CACHE:
                            total_pages = _PDF_PAGE_COUNT_CACHE[fpath]
                        else:
                            try:
                                doc_obj = pymupdf.open(fpath)
                                total_pages = len(doc_obj)
                                doc_obj.close()
                                _PDF_PAGE_COUNT_CACHE[fpath] = total_pages
                            except Exception:
                                total_pages = 1

                    docs[base_id] = {
                        "id": base_id,
                        "filename": fname,
                        "filepath": fpath,
                        "processed": False,
                        "total_pages": total_pages,
                        "is_multipage": total_pages > 1,
                        "processed_pages": [],
                        "total_characteristics": 0,
                        "dimensions": {"width": 0, "height": 0},
                        "available_layers": []
                    }

    # 2. Check processed files in downloads/
    json_reports = glob.glob(os.path.join(DOWNLOADS_DIR, "*_inspection_report.json"))
    for j_path in json_reports:
        base_id = os.path.basename(j_path).replace("_inspection_report.json", "")
        if base_id in CAD_IGNORE_IDS:
            continue
        
        try:
            with open(j_path, "r", encoding="utf-8") as f:
                report_data = json.load(f)
        except Exception:
            report_data = {}
            
        dim = report_data.get("image_dimensions", {"width": 0, "height": 0})
        total = report_data.get("total_characteristics", 0)
        drawing_file = report_data.get("drawing_file", f"{base_id}.pdf")
        
        pdf_total = docs.get(base_id, {}).get("total_pages", 1)
        total_pages = max(pdf_total, report_data.get("total_pages", 1))
        processed_pages = report_data.get("processed_pages", [1])
        
        # Check existing layers
        layers = []
        layer_checks = [
            ("grayscale", f"{base_id}_grayscale.png"),
            ("black_and_white", f"{base_id}_black_and_white.png"),
            ("branch_1_text", f"{base_id}_branch_1_text.png"),
            ("branch_2_lines", f"{base_id}_branch_2_lines.png"),
            ("branch_3_arrows", f"{base_id}_branch_3_arrows.png"),
            ("branch_4_contours", f"{base_id}_branch_4_contours.png"),
            ("ocr_annotated", f"{base_id}_ocr_annotated.png"),
            ("auto_ballooned", f"{base_id}_auto_ballooned.png"),
            ("yolo_annotated", f"{base_id}_yolo_annotated.png"),
            ("pdf_pack", f"{base_id}_multi_branch_layers.pdf")
        ]
        for key, fname in layer_checks:
            if os.path.exists(os.path.join(DOWNLOADS_DIR, fname)):
                layers.append(key)
                
        docs[base_id] = {
            "id": base_id,
            "filename": drawing_file,
            "filepath": os.path.join(BASE_DIR, drawing_file) if os.path.exists(os.path.join(BASE_DIR, drawing_file)) else (docs.get(base_id, {}).get("filepath", "")),
            "processed": True,
            "total_pages": total_pages,
            "is_multipage": total_pages > 1,
            "processed_pages": processed_pages,
            "total_characteristics": total,
            "dimensions": dim,
            "available_layers": layers
        }
        
    return list(docs.values())


@app.get("/api/health")
def health_check():
    return {
        "status": "online",
        "service": "Optimus P&ID · Intelligent Piping & Instrumentation Inspection Engine",
        "downloads_dir": DOWNLOADS_DIR
    }


@app.get("/api/documents")
def list_documents():
    """Return all available P&ID drawings with metadata, prioritizing Mam's_PID and processed drawings."""
    doc_list = get_available_documents()
    def doc_sort_key(x):
        return (not x["processed"], x["id"] != "Mam's_PID", x["id"].lower())
    doc_list.sort(key=doc_sort_key)
    return {"documents": doc_list, "count": len(doc_list)}


# In-memory caching for sub-millisecond API response
_INSPECTION_CACHE: Dict[str, Dict[str, Any]] = {}
_INSPECTION_MTIME: Dict[str, float] = {}
_THUMBNAIL_CACHE: Dict[str, bytes] = {}

def load_cached_json(path: str) -> Optional[Dict[str, Any]]:
    if not os.path.exists(path):
        return None
    try:
        mtime = os.path.getmtime(path)
        if path in _INSPECTION_CACHE and _INSPECTION_MTIME.get(path) == mtime:
            return _INSPECTION_CACHE[path]
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        _INSPECTION_CACHE[path] = data
        _INSPECTION_MTIME[path] = mtime
        return data
    except Exception:
        return None


@app.get("/api/document/{doc_id}")
def get_document_report(doc_id: str, page: Optional[int] = Query(None)):
    """Return full inspection report JSON, characteristics array, and layer URLs."""
    json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
    data = load_cached_json(json_path)
    if not data:
        raise HTTPException(status_code=404, detail=f"Inspection report for '{doc_id}' not found. Run pipeline first.")
        
    total_pages = data.get("total_pages", 1)
    # Re-verify total pages against source PDF file
    candidates = [
        os.path.join(BASE_DIR, f"{doc_id}.pdf"),
        os.path.join(BASE_DIR, "samples", f"{doc_id}.pdf"),
        os.path.abspath(os.path.join(BASE_DIR, "..", f"{doc_id}.pdf"))
    ]
    for c in candidates:
        if os.path.exists(c):
            if c in _PDF_PAGE_COUNT_CACHE:
                total_pages = max(total_pages, _PDF_PAGE_COUNT_CACHE[c])
            else:
                try:
                    doc_obj = pymupdf.open(c)
                    cnt = len(doc_obj)
                    doc_obj.close()
                    _PDF_PAGE_COUNT_CACHE[c] = cnt
                    total_pages = max(total_pages, cnt)
                except Exception:
                    pass
            break

    processed_pages = data.get("processed_pages", [1])
    active_page = page if page is not None else (processed_pages[0] if processed_pages else 1)
    
    # Layer URLs for active page
    layer_map = {
        "grayscale": f"/api/layer/{doc_id}/grayscale?page={active_page}",
        "black_and_white": f"/api/layer/{doc_id}/black_and_white?page={active_page}",
        "branch_1_text": f"/api/layer/{doc_id}/branch_1_text?page={active_page}",
        "branch_2_lines": f"/api/layer/{doc_id}/branch_2_lines?page={active_page}",
        "branch_3_arrows": f"/api/layer/{doc_id}/branch_3_arrows?page={active_page}",
        "branch_4_contours": f"/api/layer/{doc_id}/branch_4_contours?page={active_page}",
        "ocr_annotated": f"/api/layer/{doc_id}/ocr_annotated?page={active_page}",
        "auto_ballooned": f"/api/layer/{doc_id}/auto_ballooned?page={active_page}",
        "yolo_annotated": f"/api/layer/{doc_id}/yolo_annotated?page={active_page}",
    }
    
    available = {}
    for key, path_suffix in [
        ("grayscale", f"{doc_id}_page_{active_page}_grayscale.png"),
        ("black_and_white", f"{doc_id}_page_{active_page}_black_and_white.png"),
        ("branch_1_text", f"{doc_id}_page_{active_page}_branch_1_text.png"),
        ("branch_2_lines", f"{doc_id}_page_{active_page}_branch_2_lines.png"),
        ("branch_3_arrows", f"{doc_id}_page_{active_page}_branch_3_arrows.png"),
        ("branch_4_contours", f"{doc_id}_page_{active_page}_branch_4_contours.png"),
        ("ocr_annotated", f"{doc_id}_page_{active_page}_ocr_annotated.png"),
        ("auto_ballooned", f"{doc_id}_page_{active_page}_auto_ballooned.png"),
        ("yolo_annotated", f"{doc_id}_page_{active_page}_yolo_annotated.png"),
    ]:
        fallback_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_{key}.png")
        if os.path.exists(os.path.join(DOWNLOADS_DIR, path_suffix)) or os.path.exists(fallback_path):
            available[key] = layer_map[key]
            
    data["layer_urls"] = available
    data["doc_id"] = doc_id
    data["current_page"] = active_page
    data["total_pages"] = total_pages
    data["is_multipage"] = total_pages > 1
    data["processed_pages"] = processed_pages

    # Dynamically resolve exact image dimensions for the active page
    page_dims = data.get("page_dimensions", {})
    active_page_str = str(active_page)
    if active_page_str in page_dims:
        data["image_dimensions"] = page_dims[active_page_str]
    else:
        for cand_img in [
            os.path.join(DOWNLOADS_DIR, f"{doc_id}_page_{active_page}_auto_ballooned.png"),
            os.path.join(DOWNLOADS_DIR, f"{doc_id}_page_{active_page}_grayscale.png"),
            os.path.join(DOWNLOADS_DIR, f"{doc_id}_page_{active_page}_ocr_annotated.png"),
            os.path.join(DOWNLOADS_DIR, f"{doc_id}_auto_ballooned.png"),
            os.path.join(DOWNLOADS_DIR, f"{doc_id}_grayscale.png"),
        ]:
            if os.path.exists(cand_img):
                try:
                    from PIL import Image
                    with Image.open(cand_img) as img_obj:
                        iw, ih = img_obj.size
                        data["image_dimensions"] = {"width": iw, "height": ih}
                        if "page_dimensions" not in data:
                            data["page_dimensions"] = {}
                        data["page_dimensions"][active_page_str] = {"width": iw, "height": ih}
                        break
                except Exception:
                    pass
    
    # Calculate summary metrics for active page
    chars = data.get("characteristics", [])
    types_count = {}
    for c in chars:
        ctype = c.get("characteristic_type", "OTHER")
        types_count[ctype] = types_count.get(ctype, 0) + 1
        
    data["summary_stats"] = {
        "total_characteristics": len(chars),
        "types_breakdown": types_count,
        "measured_count": sum(1 for c in chars if c.get("measured_value") is not None),
        "pass_count": sum(1 for c in chars if c.get("status") == "PASS"),
        "fail_count": sum(1 for c in chars if c.get("status") == "FAIL"),
    }
    
    return data


@app.get("/api/layer/{doc_id}/{layer_name}")
def get_document_layer(doc_id: str, layer_name: str, page: Optional[int] = Query(None)):
    """Serve specific high-resolution image layer with optional page parameter."""
    allowed_layers = [
        "grayscale", "black_and_white", "branch_1_text", "branch_2_lines",
        "branch_3_arrows", "branch_4_contours", "ocr_annotated",
        "auto_ballooned", "yolo_annotated"
    ]
    
    if layer_name not in allowed_layers:
        raise HTTPException(status_code=400, detail=f"Unknown layer '{layer_name}'. Allowed: {allowed_layers}")
        
    candidates = []
    if page is not None:
        candidates.append(os.path.join(DOWNLOADS_DIR, f"{doc_id}_page_{page}_{layer_name}.png"))
    
    # Only fallback to unpaged or page 1 file if page is None or 1
    if page is None or page == 1:
        candidates.append(os.path.join(DOWNLOADS_DIR, f"{doc_id}_{layer_name}.png"))
        candidates.append(os.path.join(DOWNLOADS_DIR, f"{doc_id}_page_1_{layer_name}.png"))
        if layer_name == "ocr_annotated":
            candidates.append(os.path.join(BASE_DIR, "outputs", "output_ocr_annotated.png"))
            candidates.append(os.path.join(BASE_DIR, "output_ocr_annotated.png"))

    for fpath in candidates:
        if os.path.exists(fpath):
            return FileResponse(fpath, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})

    # Dynamic fallback: render page from source PDF if layer image not found
    pdf_candidates = [
        os.path.join(BASE_DIR, f"{doc_id}.pdf"),
        os.path.join(BASE_DIR, "samples", f"{doc_id}.pdf"),
        os.path.join(BASE_DIR, "samples", f"{doc_id}"),
        os.path.abspath(os.path.join(BASE_DIR, "..", f"{doc_id}.pdf"))
    ]
    for p_path in pdf_candidates:
        if os.path.exists(p_path) and p_path.lower().endswith(".pdf"):
            try:
                doc_obj = pymupdf.open(p_path)
                p_idx = (page - 1) if page and page > 0 else 0
                if 0 <= p_idx < len(doc_obj):
                    p_page = doc_obj.load_page(p_idx)
                    mat = pymupdf.Matrix(300 / 72.0, 300 / 72.0)
                    pix = p_page.get_pixmap(matrix=mat)
                    dyn_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_page_{p_idx+1}_{layer_name}.png")
                    pix.save(dyn_path)
                    doc_obj.close()
                    return FileResponse(dyn_path, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})
                doc_obj.close()
            except Exception as e:
                print(f"[DynamicLayer] Render error: {e}")
                pass

    raise HTTPException(status_code=404, detail=f"Layer file '{layer_name}' (page {page}) not found.")


@app.get("/api/thumbnail/{doc_id}/{page}")
def get_page_thumbnail(doc_id: str, page: int):
    """Return lightweight thumbnail for given document and page (fast render)."""
    thumb_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_thumb_{page}.png")
    if os.path.exists(thumb_path):
        return FileResponse(thumb_path, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})

    pdf_candidates = [
        os.path.join(BASE_DIR, f"{doc_id}.pdf"),
        os.path.join(BASE_DIR, "samples", f"{doc_id}.pdf"),
        os.path.join(BASE_DIR, "samples", f"{doc_id}"),
        os.path.abspath(os.path.join(BASE_DIR, "..", f"{doc_id}.pdf"))
    ]
    for p_path in pdf_candidates:
        if os.path.exists(p_path) and p_path.lower().endswith(".pdf"):
            try:
                doc_obj = pymupdf.open(p_path)
                p_idx = page - 1
                if 0 <= p_idx < len(doc_obj):
                    p_page = doc_obj.load_page(p_idx)
                    mat = pymupdf.Matrix(0.25, 0.25)
                    pix = p_page.get_pixmap(matrix=mat)
                    pix.save(thumb_path)
                    doc_obj.close()
                    return FileResponse(thumb_path, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})
                doc_obj.close()
            except Exception:
                pass
    fallback_thumb = os.path.join(FRONTEND_DIR, "assets", f"page_thumb_{min(page, 8)}.png")
    if os.path.exists(fallback_thumb):
        return FileResponse(fallback_thumb, media_type="image/png")
    raise HTTPException(status_code=404, detail="Thumbnail not available")


@app.get("/api/download/{doc_id}/{file_type}")
def download_file(doc_id: str, file_type: str, page: Optional[int] = Query(None)):
    """Download CSV, JSON, PNG, or PDF across all sheets."""
    import urllib.parse, re
    clean_id = urllib.parse.unquote(doc_id).strip()
    safe_name = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', clean_id)

    if file_type == "json":
        data = database.export_hierarchical_json(doc_id=clean_id, page=page)
        return Response(
            content=json.dumps(data, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}_hierarchical_instruments.json"'}
        )
    if file_type == "csv":
        csv_text = database.export_instrumentation_csv(doc_id=clean_id, page=page)
        return Response(
            content=csv_text,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}_instruments.csv"'}
        )
    if file_type in ["bom_json", "bom-json"]:
        bom_data, _ = build_categorized_bom(doc_id=clean_id, page=page) if build_categorized_bom else ({}, "")
        return Response(
            content=json.dumps(bom_data, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}_bill_of_materials.json"'}
        )
    if file_type in ["bom_csv", "bom-csv"]:
        _, bom_csv = build_categorized_bom(doc_id=clean_id, page=page) if build_categorized_bom else ({}, "")
        return Response(
            content=bom_csv,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}_bill_of_materials.csv"'}
        )

    file_map = {
        "ballooned_png": (f"{doc_id}_page_{page}_auto_ballooned.png" if page else f"{doc_id}_auto_ballooned.png", "image/png"),
        "ocr_png": (f"{doc_id}_page_{page}_ocr_annotated.png" if page else f"{doc_id}_ocr_annotated.png", "image/png"),
        "yolo_png": (f"{doc_id}_page_{page}_yolo_annotated.png" if page else f"{doc_id}_yolo_annotated.png", "image/png"),
        "pdf": (f"{doc_id}_multi_branch_layers.pdf", "application/pdf"),
        "all_ballooned_pdf": (f"{doc_id}_auto_ballooned_all_pages.pdf", "application/pdf"),
    }
    
    if file_type not in file_map:
        raise HTTPException(status_code=400, detail=f"Invalid file type '{file_type}'. Allowed: {list(file_map.keys()) + ['csv', 'json']}")
        
    fname, mtype = file_map[file_type]
    fpath = os.path.join(DOWNLOADS_DIR, fname)
    if not os.path.exists(fpath):
        fallback_name = f"{doc_id}_{file_type}.png" if "png" in file_type else f"{doc_id}_multi_branch_layers.pdf"
        fallback_path = os.path.join(DOWNLOADS_DIR, fallback_name)
        if os.path.exists(fallback_path):
            return FileResponse(fallback_path, media_type=mtype, filename=fallback_name)
        raise HTTPException(status_code=404, detail=f"File '{fname}' not found.")
        
    return FileResponse(fpath, media_type=mtype, filename=fname)


@app.get("/api/pid/association/{doc_id}")
def get_pid_association(
    doc_id: str,
    page: Optional[int] = Query(None),
    max_distance: float = Query(350.0),
    filter_mode: str = Query("standard"),
    min_confidence: float = Query(0.2)
):
    """Run Hungarian bipartite matching between YOLO symbols and OCR tags for a document page."""
    min_conf_val = float(min_confidence.default if hasattr(min_confidence, "default") else min_confidence)
    max_dist_val = float(max_distance.default if hasattr(max_distance, "default") else max_distance)
    filter_mode_val = str(filter_mode.default if hasattr(filter_mode, "default") else filter_mode)

    json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
    data = load_cached_json(json_path)
    if not data:
        raise HTTPException(status_code=404, detail=f"Inspection report for '{doc_id}' not found.")

    chars = data.get("characteristics", [])
    if page is not None:
        chars = [c for c in chars if int(c.get("page_number", c.get("sheet", 1))) == int(page)]

    symbols = []
    ocr_texts = []

    for c in chars:
        conf = float(c.get("confidence", 1.0))
        if conf < min_conf_val:
            continue
        cat = str(c.get("characteristic_type", "OTHER")).upper()
        bbox = c.get("bounding_box") or c.get("bbox")
        if not bbox:
            continue

        if cat in ["VALVE", "INSTRUMENT", "EQUIPMENT", "PUMP", "TANK", "MOTOR", "REACTOR", "HEAT_EXCHANGER", "OBJECT", "COMPONENT"] or c.get("is_object"):
            symbols.append(c)
        else:
            ocr_texts.append(c)

    # Load custom mappings if present
    custom_mappings = {}
    map_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_mappings.json")
    if os.path.exists(map_path):
        try:
            with open(map_path, "r", encoding="utf-8") as f:
                custom_mappings = json.load(f).get("mappings", {})
        except Exception:
            custom_mappings = {}

    engine = PIDAssociationEngine(max_association_distance=max_dist_val)
    result = engine.associate(
        symbols,
        ocr_texts,
        max_distance=max_dist_val,
        filter_mode=filter_mode_val,
        custom_mappings=custom_mappings
    )
    result["custom_mappings"] = custom_mappings
    result["doc_id"] = doc_id
    result["page"] = page
    return result


class CustomMappingPayload(BaseModel):
    mappings: Dict[str, Any]


@app.get("/api/pid/mapping/{doc_id}")
def get_pid_mapping(doc_id: str):
    """Retrieve custom user-assigned component-tag mappings for a document."""
    map_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_mappings.json")
    if os.path.exists(map_path):
        try:
            with open(map_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"mappings": {}}


def clean_pure_tag(s: str) -> str:
    if not s:
        return ""
    s = str(s).strip()
    prev = ""
    while s != prev:
        prev = s
        s = re.sub(r"^[A-Z0-9_-]+(?:\s+[A-Z0-9_-]+)*\s*\(\s*(.*)\s*\)$", r"\1", s, flags=re.I).strip()
        s = re.sub(r"^(?:BALL_VALVE|VALVE|EQUIPMENT|PUMP|TANK|INSTRUMENT|NOTE|COMPONENT|TAG|VALVE_TAG)\s*[:\-]\s*", "", s, flags=re.I).strip()
        s = re.sub(r"^NOTE\s*\([^)]*\)\s*[:\-]?\s*", "", s, flags=re.I).strip()
        s = re.sub(r"^(?:ball\s+valve\s+tag\s+id|valve\s+tag\s+id|tag\s+id|serial\s+no|tag\s+no|tag)\s*[:\-]?\s*", "", s, flags=re.I).strip()
        m = re.match(r"^(?:NOTE|TAG)\s*\(\s*([^)]+)\s*\)$", s, flags=re.I)
        if m:
            s = m.group(1).strip()
    return s.strip()


@app.post("/api/pid/mapping/{doc_id}")
def save_pid_mapping(doc_id: str, payload: CustomMappingPayload):
    """Save custom user-assigned component-tag mappings to disk and update inspection report."""
    clean_mappings = {}
    for k, m in (payload.mappings or {}).items():
        if m and m.get("tag_text"):
            p_tag = clean_pure_tag(m.get("tag_text"))
            if p_tag:
                clean_mappings[str(k)] = {
                    "symbol_id": m.get("symbol_id", int(k) if str(k).isdigit() else k),
                    "tag_text": p_tag,
                    "tag_id": m.get("tag_id"),
                    "canonical_name": re.sub(r"\s*\(.*\)$", "", str(m.get("canonical_name") or "VALVE")).strip() or "VALVE",
                    "manual": True
                }

    map_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_mappings.json")
    with open(map_path, "w", encoding="utf-8") as f:
        json.dump({"mappings": clean_mappings}, f, indent=2)

    # Sync back into inspection report if characteristics exist
    json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
    if os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                rep = json.load(f)
            chars = rep.get("characteristics", [])
            for c in chars:
                b_str = str(c.get("balloon_number"))
                if b_str in clean_mappings:
                    m = clean_mappings[b_str]
                    t_val = m["tag_text"]
                    c["assigned_tag"] = t_val
                    c["associated_tag"] = t_val
                    base_type = c.get("characteristic_type") or "VALVE"
                    base_type = re.sub(r"\s*\(.*\)$", "", str(base_type)).strip() or "VALVE"
                    c["cleaned_text"] = f"{base_type}: {t_val}"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(rep, f, indent=2)
        except Exception as e:
            print(f"[Warning] Failed to update inspection report with mappings: {e}")

    return {"status": "success", "saved_count": len(clean_mappings)}


@app.get("/api/pid/bom/export/{doc_id}")
def export_bom_endpoint(
    doc_id: str,
    format: str = Query("csv"),
    page: Optional[int] = Query(None),
    max_distance: float = Query(350.0),
    filter_mode: str = Query("standard")
):
    """Export the Bill of Materials (BOM) matching bill_of_materials_all.json / .csv specification across all sheets."""
    clean_id = urllib.parse.unquote(doc_id).strip()
    safe_name = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', clean_id)
    if build_categorized_bom:
        bom_data, bom_csv = build_categorized_bom(doc_id=clean_id, page=page)
    else:
        bom_data, bom_csv = {}, "Document ID,Sheet,#,Category,Diameter/Tag,Coordinates,Confidence\n"

    if format == "json":
        return Response(
            content=json.dumps(bom_data, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}_bill_of_materials.json"'}
        )

    return Response(
        content=bom_csv,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_bill_of_materials.csv"'}
    )


@app.get("/api/export/{doc_id}/instrumentation/json")
def export_instrumentation_json_endpoint(doc_id: str, page: Optional[int] = Query(None)):
    """Export document instrumentation characteristics in hierarchical document-first JSON format across all sheets."""
    clean_id = urllib.parse.unquote(doc_id).strip()
    safe_name = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', clean_id)
    data = database.export_hierarchical_json(doc_id=clean_id, page=page)
    return Response(
        content=json.dumps(data, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_hierarchical_instruments.json"'}
    )


@app.get("/api/export/{doc_id}/instrumentation/csv")
def export_instrumentation_csv_endpoint(doc_id: str, page: Optional[int] = Query(None)):
    """Export document instrumentation characteristics matching ocr_yolo_detections_all.csv format across all sheets."""
    clean_id = urllib.parse.unquote(doc_id).strip()
    safe_name = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', clean_id)
    csv_text = database.export_instrumentation_csv(doc_id=clean_id, page=page)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_instruments.csv"'}
    )


@app.get("/api/export/{doc_id}/bom/json")
def export_bom_json_endpoint(doc_id: str, page: Optional[int] = Query(None)):
    """Export document Bill of Materials matching bill_of_materials_all.json specification across all sheets."""
    clean_id = urllib.parse.unquote(doc_id).strip()
    safe_name = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', clean_id)
    if build_categorized_bom:
        bom_data, _ = build_categorized_bom(doc_id=clean_id, page=page)
    else:
        bom_data = {"error": "BOM generator not loaded"}
    return Response(
        content=json.dumps(bom_data, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_bill_of_materials.json"'}
    )


@app.get("/api/export/{doc_id}/bom/csv")
def export_bom_csv_endpoint(doc_id: str, page: Optional[int] = Query(None)):
    """Export document Bill of Materials matching bill_of_materials_all.csv specification across all sheets."""
    clean_id = urllib.parse.unquote(doc_id).strip()
    safe_name = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', clean_id)
    if build_categorized_bom:
        _, bom_csv = build_categorized_bom(doc_id=clean_id, page=page)
    else:
        bom_csv = "Document ID,Sheet,#,Category,Diameter/Tag,Coordinates,Confidence\n"
    return Response(
        content=bom_csv,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_bill_of_materials.csv"'}
    )


@app.get("/api/export/all/json")
def export_all_json_endpoint():
    """Export entire processed project data across all documents in a unified Master JSON combining both hierarchical documents and categorized BOM."""
    hier_path = os.path.join(BASE_DIR, "exports", "database_ready", "hierarchical_documents_all.json")
    bom_path = os.path.join(BASE_DIR, "exports", "database_ready", "bill_of_materials_all.json")
    
    hier_data = None
    if os.path.exists(hier_path):
        try:
            with open(hier_path, "r", encoding="utf-8") as f:
                hier_data = json.load(f)
        except Exception:
            pass
    if not hier_data:
        hier_data = database.export_hierarchical_json(doc_id=None, page=None)

    bom_data = None
    if os.path.exists(bom_path):
        try:
            with open(bom_path, "r", encoding="utf-8") as f:
                bom_data = json.load(f)
        except Exception:
            pass
    if not bom_data and build_categorized_bom:
        bom_data, _ = build_categorized_bom(doc_id=None, page=None)
    elif not bom_data:
        bom_data = {}

    master = {
        "project_name": "OptiMES P&ID Engineering Analysis & Digitization Platform",
        "format_specification": "Combined Hierarchical Documents & Categorized Bill of Materials Standard",
        "export_timestamp": datetime.datetime.now().isoformat(),
        "total_documents": len(hier_data.get("documents", [])),
        "total_components": bom_data.get("total_components", 0),
        "categories_summary": bom_data.get("categories_summary", {}),
        "categories": bom_data.get("categories", {}),
        "documents": hier_data.get("documents", []),
        "bill_of_materials": bom_data
    }
    return Response(
        content=json.dumps(master, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=optimes_all_processed_data.json"}
    )


@app.get("/api/export/all/csv")
def export_all_csv_endpoint():
    """Export all processed components across all documents in CSV format matching bill_of_materials_all.csv."""
    bom_csv_path = os.path.join(BASE_DIR, "exports", "database_ready", "bill_of_materials_all.csv")
    if os.path.exists(bom_csv_path):
        with open(bom_csv_path, "r", encoding="utf-8") as f:
            bom_csv = f.read()
    elif build_categorized_bom:
        _, bom_csv = build_categorized_bom(doc_id=None, page=None)
    else:
        bom_csv = "Document ID,Sheet,#,Category,Diameter/Tag,Coordinates,Confidence\n"

    return Response(
        content=bom_csv,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=optimes_all_processed_data.csv"}
    )


@app.get("/api/export/all/zip")
def export_all_zip_endpoint():
    """Export a complete master package containing all JSON and CSV exports in a single ZIP file."""
    mem_zip = io.BytesIO()
    with zipfile.ZipFile(mem_zip, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        hier_path = os.path.join(BASE_DIR, "exports", "database_ready", "hierarchical_documents_all.json")
        bom_path = os.path.join(BASE_DIR, "exports", "database_ready", "bill_of_materials_all.json")
        bom_csv_path = os.path.join(BASE_DIR, "exports", "database_ready", "bill_of_materials_all.csv")
        ocr_csv_path = os.path.join(BASE_DIR, "exports", "database_ready", "ocr_yolo_detections_all.csv")

        if os.path.exists(hier_path):
            with open(hier_path, "r", encoding="utf-8") as f:
                hier_content = f.read()
                hier_data = json.loads(hier_content)
            zf.writestr("hierarchical_documents_all.json", hier_content)
        else:
            hier_data = database.export_hierarchical_json(doc_id=None, page=None)
            zf.writestr("hierarchical_documents_all.json", json.dumps(hier_data, indent=2))

        if os.path.exists(bom_path):
            with open(bom_path, "r", encoding="utf-8") as f:
                bom_content = f.read()
                bom_data = json.loads(bom_content)
            zf.writestr("bill_of_materials_all.json", bom_content)
        elif build_categorized_bom:
            bom_data, _ = build_categorized_bom(doc_id=None, page=None)
            zf.writestr("bill_of_materials_all.json", json.dumps(bom_data, indent=2))
        else:
            bom_data = {}

        if os.path.exists(bom_csv_path):
            with open(bom_csv_path, "r", encoding="utf-8") as f:
                zf.writestr("bill_of_materials_all.csv", f.read())
        elif build_categorized_bom:
            _, b_csv = build_categorized_bom(doc_id=None, page=None)
            zf.writestr("bill_of_materials_all.csv", b_csv)

        if os.path.exists(ocr_csv_path):
            with open(ocr_csv_path, "r", encoding="utf-8") as f:
                zf.writestr("ocr_yolo_detections_all.csv", f.read())
        else:
            zf.writestr("ocr_yolo_detections_all.csv", database.export_instrumentation_csv(doc_id=None, page=None))

        # Unified Master JSON
        master = {
            "project_name": "OptiMES P&ID Engineering Analysis & Digitization Platform",
            "format_specification": "Combined Hierarchical Documents & Categorized Bill of Materials Standard",
            "export_timestamp": datetime.datetime.now().isoformat(),
            "total_documents": len(hier_data.get("documents", [])),
            "total_components": bom_data.get("total_components", 0),
            "categories_summary": bom_data.get("categories_summary", {}),
            "categories": bom_data.get("categories", {}),
            "documents": hier_data.get("documents", []),
            "bill_of_materials": bom_data
        }
        zf.writestr("optimes_all_processed_master.json", json.dumps(master, indent=2))

    mem_zip.seek(0)
    return Response(
        content=mem_zip.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=optimes_all_processed_package.zip"}
    )


@app.get("/api/bom/categorized")
def get_global_categorized_bom():
    """Retrieve global categorized Bill of Materials matching Image 1 & 2 specification."""
    fpath = os.path.join(BASE_DIR, "exports", "database_ready", "bill_of_materials_all.json")
    if os.path.exists(fpath):
        with open(fpath, "r", encoding="utf-8") as f:
            return json.load(f)
    raise HTTPException(status_code=404, detail="Categorized BOM not generated yet.")


@app.get("/api/bom/categorized/{doc_id}")
def get_document_categorized_bom(doc_id: str):
    """Retrieve document-specific categorized Bill of Materials matching Image 1 & 2 specification."""
    fpath = os.path.join(BASE_DIR, "exports", "database_ready", "bill_of_materials_all.json")
    if os.path.exists(fpath):
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
        for doc in data.get("documents", []):
            if doc.get("document_id") == doc_id:
                return doc
    raise HTTPException(status_code=404, detail=f"BOM for document '{doc_id}' not found.")


# Real-time processing progress tracker
PIPELINE_CANCEL_EVENT = threading.Event()

PROCESSING_PROGRESS: Dict[str, Any] = {
    "is_processing": False,
    "doc_id": None,
    "current_page": 0,
    "total_pages": 0,
    "current_step": 0,
    "total_steps": 0,
    "percent": 0,
    "status": "Ready",
    "updated_at": 0
}


@app.get("/api/process/status")
def get_processing_status():
    """Return real-time processing status and percentage for the active pipeline task."""
    return PROCESSING_PROGRESS


@app.post("/api/process/cancel")
def cancel_processing():
    """Immediately halts any active multi-page or single-page pipeline processing."""
    PIPELINE_CANCEL_EVENT.set()
    PROCESSING_PROGRESS.update({
        "is_processing": False,
        "percent": 0,
        "status": "Cancelled by user",
        "updated_at": time.time()
    })
    print("[API] Cancellation signal sent to running pipeline.", flush=True)
    return {"status": "cancelled", "message": "Pipeline processing cancellation requested."}


def check_pages_already_cached(doc_id: str, pages_str: str) -> bool:
    """Verify if the requested pages for doc_id are already fully processed and layer images exist on disk."""
    json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
    if not os.path.exists(json_path):
        return False
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        processed_pages = set(data.get("processed_pages", []))
        total_doc_pages = data.get("total_pages", 1)

        if not pages_str or str(pages_str).strip().lower() == "all":
            requested = set(range(1, total_doc_pages + 1))
        else:
            requested = set()
            for part in str(pages_str).split(","):
                part = part.strip()
                if not part:
                    continue
                if "-" in part:
                    s, e = part.split("-", 1)
                    requested.update(range(int(s), int(e) + 1))
                else:
                    try:
                        requested.add(int(part))
                    except ValueError:
                        pass
        if not requested:
            requested = {1}

        # Check if all requested pages are in processed_pages
        if not requested.issubset(processed_pages):
            return False

        # Ensure auto_ballooned layer image exists for each requested page
        for p in requested:
            balloon_img = os.path.join(DOWNLOADS_DIR, f"{doc_id}_page_{p}_auto_ballooned.png")
            if not os.path.exists(balloon_img) and not os.path.exists(os.path.join(DOWNLOADS_DIR, f"{doc_id}_auto_ballooned.png")):
                return False

        return True
    except Exception as e:
        print(f"[CacheCheck] Error verifying cache for {doc_id}: {e}")
        return False


@app.post("/api/import/inspect")
async def inspect_uploaded_file(file: UploadFile = File(...)):
    """Inspect an uploaded PDF or image file and return metadata (page count, dimensions, etc.) without full processing."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename required.")
    
    orig_name = file.filename
    base_id = os.path.splitext(orig_name)[0].replace(" ", "_")
    ext = os.path.splitext(orig_name)[1].lower()
    
    # Save uploaded file to BASE_DIR so it can be accessed for processing and rendering
    save_path = os.path.join(BASE_DIR, f"{base_id}{ext}")
    content = await file.read()
    with open(save_path, "wb") as f:
        f.write(content)
        
    total_pages = 1
    page_dims = {}
    if ext == ".pdf":
        try:
            doc_obj = pymupdf.open(save_path)
            total_pages = len(doc_obj)
            _PDF_PAGE_COUNT_CACHE[save_path] = total_pages
            for i in range(min(total_pages, 100)):
                pg = doc_obj.load_page(i)
                rect = pg.rect
                page_dims[str(i + 1)] = {
                    "width": int(rect.width * 300 / 72.0),
                    "height": int(rect.height * 300 / 72.0)
                }
            doc_obj.close()
        except Exception as e:
            print(f"[Inspect] PDF open error: {e}")
            total_pages = 1
    elif ext in [".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"]:
        try:
            img = cv2.imread(save_path)
            if img is not None:
                h, w = img.shape[:2]
                page_dims["1"] = {"width": w, "height": h}
        except Exception:
            pass

    return {
        "status": "success",
        "doc_id": base_id,
        "filename": orig_name,
        "total_pages": total_pages,
        "page_dimensions": page_dims
    }


@app.get("/api/import/inspect/{doc_id}")
def inspect_existing_document(doc_id: str):
    """Inspect an existing document in workspace/samples by ID."""
    clean_id = urllib.parse.unquote(doc_id).strip()
    candidates = [
        os.path.join(BASE_DIR, f"{clean_id}.pdf"),
        os.path.join(BASE_DIR, "samples", f"{clean_id}.pdf"),
        os.path.join(BASE_DIR, "samples", f"{clean_id}"),
        os.path.join(BASE_DIR, clean_id)
    ]
    target_path = None
    for c in candidates:
        if os.path.exists(c):
            target_path = c
            break
            
    if not target_path:
        for s in glob.glob(os.path.join(BASE_DIR, "samples", "*")):
            if os.path.splitext(os.path.basename(s))[0] == clean_id:
                target_path = s
                break

    if not target_path:
        return {
            "status": "unknown",
            "doc_id": clean_id,
            "filename": f"{clean_id}.pdf",
            "total_pages": 1
        }

    fname = os.path.basename(target_path)
    base_id = os.path.splitext(fname)[0]
    ext = os.path.splitext(fname)[1].lower()
    total_pages = 1
    if ext == ".pdf":
        try:
            doc_obj = pymupdf.open(target_path)
            total_pages = len(doc_obj)
            doc_obj.close()
        except Exception:
            total_pages = 1
            
    return {
        "status": "success",
        "doc_id": base_id,
        "filename": fname,
        "total_pages": total_pages
    }


@app.post("/api/process/{doc_id}")
def process_existing_drawing(
    doc_id: str,
    pages: str = Query("all", description="Page numbers to process (e.g. 'all', '1,2,5', '1-3')"),
    use_yolo: bool = Query(True, description="Enable or disable YOLO GD&T model detection stream"),
    dpi: float = Query(300.0, description="Target DPI for CAD vector rasterization"),
    tile_size: int = Query(2500, description="Tile size for massive canvas rendering"),
    max_dimension: int = Query(12000, description="Ceiling for max drawing dimension"),
    force: bool = Query(False, description="Force re-processing even if cached"),
    custom_doc_id: Optional[str] = Query(None, description="Custom Document ID for database retrieval"),
    revision: Optional[str] = Query(None, description="Document Revision number for database retrieval")
):
    """Execute the full multi-page 4-Branch + optional YOLO + RapidOCR + Ballooning pipeline on an existing file, with smart caching."""
    # Instant cache check: if all requested pages are already processed, return immediately
    if not force and check_pages_already_cached(doc_id, pages):
        print(f"[API] Drawing '{doc_id}' requested pages '{pages}' are already fully processed and cached. Returning report immediately.")
        if custom_doc_id or revision:
            try:
                rep_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
                if os.path.exists(rep_path):
                    with open(rep_path, "r", encoding="utf-8") as rf:
                        rep_data = json.load(rf)
                    if custom_doc_id:
                        rep_data["document_id"] = custom_doc_id
                    if revision:
                        rep_data["revision"] = revision
                    with open(rep_path, "w", encoding="utf-8") as wf:
                        json.dump(rep_data, wf)
                    database.sync_report_to_db(rep_data, doc_id=custom_doc_id or doc_id, revision=revision)
            except Exception as e:
                print(f"[DatabaseSync] Notice: Cache update error: {e}")
        PROCESSING_PROGRESS.update({
            "is_processing": False,
            "doc_id": doc_id,
            "percent": 100,
            "status": "Complete (Cached)",
            "updated_at": time.time()
        })
        return get_document_report(doc_id)

    candidates = [
        os.path.join(BASE_DIR, "samples", f"{doc_id}.pdf"),
        os.path.join(BASE_DIR, "samples", f"{doc_id}.jpg"),
        os.path.join(BASE_DIR, "samples", f"{doc_id}.png"),
        os.path.join(BASE_DIR, f"{doc_id}.pdf"),
        os.path.join(BASE_DIR, f"{doc_id}.jpg"),
        os.path.join(BASE_DIR, f"{doc_id}.png"),
        os.path.abspath(os.path.join(BASE_DIR, "..", f"{doc_id}.pdf")),
        os.path.abspath(os.path.join(BASE_DIR, "..", f"{doc_id}.jpg")),
        os.path.abspath(os.path.join(BASE_DIR, "..", f"{doc_id}.png")),
    ]
    
    src_file = None
    for c in candidates:
        if os.path.exists(c):
            src_file = c
            break
            
    if not src_file:
        raise HTTPException(status_code=404, detail=f"Source drawing for '{doc_id}' not found in workspace.")
        
    def progress_cb(step, total_steps, page, total_pages, msg):
        if PIPELINE_CANCEL_EVENT.is_set():
            raise InterruptedError("Processing aborted by user")
        pct = int(((step - 1) / max(total_steps, 1)) * 100)
        PROCESSING_PROGRESS.update({
            "is_processing": True,
            "doc_id": doc_id,
            "current_page": page,
            "total_pages": total_pages,
            "current_step": step,
            "total_steps": total_steps,
            "percent": pct,
            "status": msg,
            "updated_at": time.time()
        })

    try:
        PIPELINE_CANCEL_EVENT.clear()
        PROCESSING_PROGRESS.update({
            "is_processing": True,
            "doc_id": doc_id,
            "current_page": 1,
            "total_pages": 1,
            "current_step": 1,
            "total_steps": 1,
            "percent": 5,
            "status": f"Initializing pipeline for {doc_id}...",
            "updated_at": time.time()
        })
        print(f"[API] Processing drawing: {src_file} (pages='{pages}', use_yolo={use_yolo}, dpi={dpi}, tile_size={tile_size}, max_dim={max_dimension})...")
        process_multipage_pdf(
            pdf_path=src_file,
            page_selection=pages,
            output_dir=DOWNLOADS_DIR,
            use_yolo=use_yolo,
            target_dpi=dpi,
            tile_size=tile_size,
            max_dimension=max_dimension,
            progress_callback=progress_cb,
            is_cancelled_func=PIPELINE_CANCEL_EVENT.is_set
        )
        # Non-invasive sync to P&ID Database (Document -> Sheets -> Objects)
        try:
            rep_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
            if os.path.exists(rep_path):
                with open(rep_path, "r", encoding="utf-8") as rf:
                    rep_data = json.load(rf)
                if custom_doc_id:
                    rep_data["document_id"] = custom_doc_id
                if revision:
                    rep_data["revision"] = revision
                with open(rep_path, "w", encoding="utf-8") as wf:
                    json.dump(rep_data, wf)
                database.sync_report_to_db(rep_data, doc_id=custom_doc_id or doc_id, file_path=src_file, revision=revision)
        except Exception as dbe:
            print(f"[DatabaseSync] Notice: Background database sync for {doc_id}: {dbe}")

        PROCESSING_PROGRESS.update({
            "is_processing": False,
            "percent": 100,
            "status": "Complete",
            "updated_at": time.time()
        })
        return get_document_report(doc_id)
    except InterruptedError:
        print(f"[API] Processing for {doc_id} was halted by user request.", flush=True)
        PROCESSING_PROGRESS.update({
            "is_processing": False,
            "percent": 0,
            "status": "Cancelled by user",
            "updated_at": time.time()
        })
        return JSONResponse(status_code=499, content={"status": "cancelled", "detail": "Processing cancelled by user."})
    except Exception as e:
        PROCESSING_PROGRESS.update({
            "is_processing": False,
            "percent": 0,
            "status": f"Error: {str(e)}",
            "updated_at": time.time()
        })
        raise HTTPException(status_code=500, detail=f"Pipeline processing failed: {str(e)}")


@app.post("/api/upload")
async def upload_and_process(
    file: UploadFile = File(...),
    pages: str = Form("all"),
    use_yolo: bool = Form(True),
    dpi: float = Form(300.0),
    tile_size: int = Form(2500),
    max_dimension: int = Form(12000),
    force: bool = Form(False)
):
    """Upload a new engineering drawing, execute multi-page pipeline, and return inspection report."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename required.")
        
    orig_name = file.filename
    base_id = os.path.splitext(orig_name)[0].replace(" ", "_")
    ext = os.path.splitext(orig_name)[1].lower()
    
    if ext not in [".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"]:
        raise HTTPException(status_code=400, detail=f"Unsupported format '{ext}'. Must be PDF or image.")
        
    save_path = os.path.join(BASE_DIR, f"{base_id}{ext}")
    
    # Check if already processed
    if not force and check_pages_already_cached(base_id, pages):
        print(f"[API] Uploaded drawing '{base_id}' already has pages '{pages}' processed. Returning cached report.")
        return get_document_report(base_id)

    def progress_cb(step, total_steps, page, total_pages, msg):
        if PIPELINE_CANCEL_EVENT.is_set():
            raise InterruptedError("Processing aborted by user")
        pct = int(((step - 1) / max(total_steps, 1)) * 100)
        PROCESSING_PROGRESS.update({
            "is_processing": True,
            "doc_id": base_id,
            "current_page": page,
            "total_pages": total_pages,
            "current_step": step,
            "total_steps": total_steps,
            "percent": pct,
            "status": msg,
            "updated_at": time.time()
        })

    try:
        content = await file.read()
        with open(save_path, "wb") as f:
            f.write(content)
            
        PIPELINE_CANCEL_EVENT.clear()
        PROCESSING_PROGRESS.update({
            "is_processing": True,
            "doc_id": base_id,
            "current_page": 1,
            "total_pages": 1,
            "current_step": 1,
            "total_steps": 1,
            "percent": 5,
            "status": f"Initializing pipeline for {base_id}...",
            "updated_at": time.time()
        })
        print(f"[API] Uploaded file saved to {save_path}. Running pipeline (pages='{pages}', use_yolo={use_yolo}, dpi={dpi}, tile_size={tile_size}, max_dim={max_dimension})...")
        process_multipage_pdf(
            pdf_path=save_path,
            page_selection=pages,
            output_dir=DOWNLOADS_DIR,
            use_yolo=use_yolo,
            target_dpi=dpi,
            tile_size=tile_size,
            max_dimension=max_dimension,
            progress_callback=progress_cb,
            is_cancelled_func=PIPELINE_CANCEL_EVENT.is_set
        )
        # Non-invasive sync to P&ID Database (Document -> Sheets -> Objects)
        try:
            rep_path = os.path.join(DOWNLOADS_DIR, f"{base_id}_inspection_report.json")
            if os.path.exists(rep_path):
                with open(rep_path, "r", encoding="utf-8") as rf:
                    rep_data = json.load(rf)
                database.sync_report_to_db(rep_data, doc_id=base_id, file_path=save_path)
        except Exception as dbe:
            print(f"[DatabaseSync] Notice: Background database sync for {base_id}: {dbe}")

        PROCESSING_PROGRESS.update({
            "is_processing": False,
            "percent": 100,
            "status": "Complete",
            "updated_at": time.time()
        })
        return get_document_report(base_id)
    except InterruptedError:
        print(f"[API] Upload processing for {base_id} was halted by user request.", flush=True)
        PROCESSING_PROGRESS.update({
            "is_processing": False,
            "percent": 0,
            "status": "Cancelled by user",
            "updated_at": time.time()
        })
        return JSONResponse(status_code=499, content={"status": "cancelled", "detail": "Processing cancelled by user."})
    except Exception as e:
        PROCESSING_PROGRESS.update({
            "is_processing": False,
            "percent": 0,
            "status": f"Error: {str(e)}",
            "updated_at": time.time()
        })
        raise HTTPException(status_code=500, detail=f"Upload & processing failed: {str(e)}")


@app.post("/api/measurements/{doc_id}")
def update_measurements(doc_id: str, payload: BatchMeasurementsPayload):
    """Save actual measured inspection values, update Pass/Fail statuses, and persist to JSON report."""
    json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
    if not os.path.exists(json_path):
        raise HTTPException(status_code=404, detail=f"Inspection report for '{doc_id}' not found.")
        
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    measure_map = {m.balloon_number: m for m in payload.measurements}
    
    for item in data.get("characteristics", []):
        b_num = item.get("balloon_number")
        if b_num in measure_map:
            m = measure_map[b_num]
            if m.measured_value is not None:
                item["measured_value"] = m.measured_value
                min_l = item.get("min_limit")
                max_l = item.get("max_limit")
                
                # Auto-evaluate Pass/Fail if limits exist
                if min_l is not None and max_l is not None:
                    if min_l <= m.measured_value <= max_l:
                        item["status"] = "PASS"
                    else:
                        item["status"] = "FAIL"
                else:
                    item["status"] = m.status or "PASS"
            else:
                item["measured_value"] = None
                item["status"] = m.status or "UNMEASURED"
                
            if m.notes is not None:
                item["notes"] = m.notes

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        
    return {"status": "success", "updated_count": len(payload.measurements)}


class CharacteristicsPayload(BaseModel):
    characteristics: List[Dict[str, Any]]


@app.post("/api/characteristics/{doc_id}")
def update_characteristics(doc_id: str, payload: CharacteristicsPayload):
    """Save full characteristic list updates (additions, moves, deletions) to JSON report."""
    json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
    if not os.path.exists(json_path):
        raise HTTPException(status_code=404, detail=f"Inspection report for '{doc_id}' not found.")
        
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    data["characteristics"] = payload.characteristics
    data["total_characteristics"] = len(payload.characteristics)
    
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        
    _INSPECTION_CACHE[json_path] = data
    _INSPECTION_MTIME[json_path] = os.path.getmtime(json_path)
        
    return {"status": "success", "total_characteristics": len(payload.characteristics)}


@app.post("/api/search-and-highlight")
async def search_and_highlight_dimensions(
    file: UploadFile = File(...),
    targets: str = Form(..., description="Comma-separated target dimensions to search for (e.g. '12.5, M8, 45°')"),
    use_yolo: bool = Form(True)
):
    """
    Upload an image or PDF drawing along with specific target dimensions to search for.
    Highlights ONLY matching dimensions on the image and returns the annotated PNG image directly.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename required.")
        
    target_list = [t.strip().strip("'\"").lower() for t in targets.split(",") if t.strip()]
    if not target_list:
        raise HTTPException(status_code=400, detail="Please provide at least one target dimension in 'targets'.")
        
    orig_name = file.filename
    base_id = os.path.splitext(orig_name)[0].replace(" ", "_")
    ext = os.path.splitext(orig_name)[1].lower()
    
    if ext not in [".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"]:
        raise HTTPException(status_code=400, detail=f"Unsupported format '{ext}'. Must be PDF or image.")
        
    save_path = os.path.join(BASE_DIR, f"temp_search_{base_id}{ext}")
    
    try:
        content = await file.read()
        with open(save_path, "wb") as f:
            f.write(content)
            
        print(f"[API] Search & Highlight processing '{save_path}' for targets: {target_list}")
        gray, binary, branches = process_pdf(save_path)
        ocr_img, ballooned_img, characteristics, *_ = run_ocr_and_ballooning_pipeline(
            gray_img=gray,
            branches=branches,
            pdf_file=save_path,
            output_dir=DOWNLOADS_DIR,
            use_yolo=use_yolo
        )
        
        # Prepare canvas for highlighting
        highlight_canvas = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR) if len(gray.shape) == 2 else gray.copy()
        
        match_count = 0
        
        def is_target_match(target_item: str, text_content: str) -> bool:
            # Prevents '0.1' from partial-matching inside '20.13' or '10.15'
            pattern = r'(?<![\d\.])' + re.escape(target_item) + r'(?![\d\.])'
            return bool(re.search(pattern, text_content, re.IGNORECASE))

        for char in characteristics:
            raw_text = char.get("cleaned_text") or char.get("raw_ocr_text") or char.get("text") or ""
            text = raw_text.lower()
            bbox = char.get("bounding_box") or char.get("bbox") or [0, 0, 0, 0]
            bx, by, bw, bh = bbox
            
            # Check if any user target matches the text with word/number boundaries
            matched_targets = [t for t in target_list if is_target_match(t, text)]
            if matched_targets:
                match_count += 1
                
                # Draw semi-transparent bright yellow highlight box
                overlay = highlight_canvas.copy()
                cv2.rectangle(overlay, (bx - 6, by - 6), (bx + bw + 6, by + bh + 6), (0, 255, 255), -1)
                cv2.addWeighted(overlay, 0.4, highlight_canvas, 0.6, 0, highlight_canvas)
                
                # Red bounding box outline
                cv2.rectangle(highlight_canvas, (bx - 6, by - 6), (bx + bw + 6, by + bh + 6), (0, 0, 255), 2)
                
                # Target badge header
                badge_text = f"TARGET MATCH #{match_count}: {raw_text}"
                cv2.putText(highlight_canvas, badge_text, (bx - 6, max(by - 10, 15)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 200), 2)

        _, img_encoded = cv2.imencode(".png", highlight_canvas)
        return Response(content=img_encoded.tobytes(), media_type="image/png")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search and highlight failed: {str(e)}")
    finally:
        if os.path.exists(save_path):
            try:
                os.remove(save_path)
            except Exception:
                pass


# ---------------------------------------------------------
# Import Modal, Thumbnail & REST Specification Endpoints
# ---------------------------------------------------------

@app.get("/api/import/inspect/{doc_id}")
def inspect_document_info(doc_id: str):
    """Return document metadata, filename, and page count for the import modal."""
    candidates = [
        os.path.join(BASE_DIR, f"{doc_id}.pdf"),
        os.path.join(BASE_DIR, "samples", f"{doc_id}.pdf"),
        os.path.join(BASE_DIR, f"{doc_id}.png"),
        os.path.join(BASE_DIR, "samples", f"{doc_id}.png"),
        os.path.join(BASE_DIR, f"{doc_id}.jpg"),
        os.path.join(BASE_DIR, "samples", f"{doc_id}.jpg"),
    ]
    for s_dir in [BASE_DIR, os.path.join(BASE_DIR, "samples")]:
        for ext in [".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"]:
            candidates.append(os.path.join(s_dir, f"{doc_id}{ext}"))
            candidates.append(os.path.join(s_dir, doc_id))

    found_path = None
    for c in candidates:
        if os.path.exists(c) and not os.path.isdir(c):
            found_path = c
            break

    total_pages = 1
    fname = f"{doc_id}.pdf"
    if found_path:
        fname = os.path.basename(found_path)
        if found_path.lower().endswith(".pdf"):
            try:
                doc_obj = pymupdf.open(found_path)
                total_pages = len(doc_obj)
                doc_obj.close()
            except Exception:
                total_pages = 1
    else:
        json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
        if os.path.exists(json_path):
            try:
                with open(json_path, "r", encoding="utf-8") as f:
                    rep = json.load(f)
                    total_pages = rep.get("total_pages", 1)
                    fname = rep.get("drawing_file", f"{doc_id}.pdf")
            except Exception:
                pass

    return {
        "doc_id": doc_id,
        "filename": fname,
        "total_pages": total_pages
    }


@app.post("/api/import/inspect")
async def inspect_uploaded_file(file: UploadFile = File(...)):
    """Inspect newly uploaded PDF or image file and return its page count and metadata."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename required.")

    orig_name = file.filename
    base_id = os.path.splitext(orig_name)[0].replace(" ", "_")
    ext = os.path.splitext(orig_name)[1].lower()

    if ext not in [".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"]:
        raise HTTPException(status_code=400, detail=f"Unsupported format '{ext}'. Must be PDF or image.")

    save_path = os.path.join(BASE_DIR, f"{base_id}{ext}")
    try:
        content = await file.read()
        with open(save_path, "wb") as f:
            f.write(content)

        total_pages = 1
        if ext == ".pdf":
            try:
                doc_obj = pymupdf.open(save_path)
                total_pages = len(doc_obj)
                doc_obj.close()
            except Exception:
                total_pages = 1

        return {
            "doc_id": base_id,
            "filename": orig_name,
            "total_pages": total_pages
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File inspection failed: {str(e)}")


@app.get("/api/thumbnail/{doc_id}/{page}")
def get_page_thumbnail(doc_id: str, page: int):
    """Return a crisp lightweight thumbnail for page selection modal and minimap."""
    cache_key = f"{doc_id}_{page}"
    if cache_key in _THUMBNAIL_CACHE:
        return Response(content=_THUMBNAIL_CACHE[cache_key], media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})

    candidates = [
        os.path.join(DOWNLOADS_DIR, f"{doc_id}_page_{page}_grayscale.png"),
        os.path.join(DOWNLOADS_DIR, f"{doc_id}_page_{page}_auto_ballooned.png"),
        os.path.join(DOWNLOADS_DIR, f"{doc_id}_page_{page}_black_and_white.png"),
    ]
    if page == 1:
        candidates.extend([
            os.path.join(DOWNLOADS_DIR, f"{doc_id}_grayscale.png"),
            os.path.join(DOWNLOADS_DIR, f"{doc_id}_auto_ballooned.png"),
            os.path.join(DOWNLOADS_DIR, f"{doc_id}_black_and_white.png"),
        ])
    for img_path in candidates:
        if os.path.exists(img_path):
            try:
                # Fast downscale to ~300px width for instant loading (20KB vs 10MB)
                img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
                if img is not None:
                    h, w = img.shape[:2]
                    scale = 300.0 / max(w, 1)
                    thumb = cv2.resize(img, (300, max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
                    _, buf = cv2.imencode(".jpg", thumb, [cv2.IMWRITE_JPEG_QUALITY, 80])
                    thumb_bytes = buf.tobytes()
                    _THUMBNAIL_CACHE[cache_key] = thumb_bytes
                    return Response(content=thumb_bytes, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})
            except Exception:
                pass
            return FileResponse(img_path, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})

    pdf_candidates = [
        os.path.join(BASE_DIR, f"{doc_id}.pdf"),
        os.path.join(BASE_DIR, "samples", f"{doc_id}.pdf"),
    ]
    for p_path in pdf_candidates:
        if os.path.exists(p_path):
            try:
                doc = pymupdf.open(p_path)
                if 1 <= page <= len(doc):
                    p_obj = doc[page - 1]
                    pix = p_obj.get_pixmap(dpi=72)
                    doc.close()
                    return Response(content=pix.tobytes("png"), media_type="image/png")
                doc.close()
            except Exception as e:
                pass

    raise HTTPException(status_code=404, detail=f"Thumbnail for '{doc_id}' page {page} not found.")


class GenericProcessPayload(BaseModel):
    pdf_file: Optional[str] = None
    doc_id: Optional[str] = None
    page_selection: Optional[str] = "all"
    pages: Optional[str] = "all"
    use_yolo: Optional[bool] = True
    dpi: Optional[float] = 300.0


@app.post("/api/process")
def process_document_pages_generic(payload: GenericProcessPayload):
    """Generic process route accepting JSON payload matching ui-config.md specification."""
    target_id = payload.doc_id or payload.pdf_file or "Mam's_PID"
    target_id = os.path.splitext(os.path.basename(target_id))[0]
    pages_to_run = payload.page_selection or payload.pages or "all"
    use_yolo_flag = True if payload.use_yolo is None else bool(payload.use_yolo)
    return process_existing_drawing(
        doc_id=target_id,
        pages=pages_to_run,
        use_yolo=use_yolo_flag,
        dpi=payload.dpi or 300.0
    )


# ---------------------------------------------------------
# REST Specification Aliases (Matching ui-config.md Table 4.3)
# ---------------------------------------------------------

@app.get("/api/documents/{doc_id}/pages/{page}")
def get_document_page_alias(doc_id: str, page: int):
    return get_document_report(doc_id, page=page)


@app.get("/api/documents/{doc_id}/associations")
def get_associations_alias(doc_id: str, page: Optional[int] = Query(None)):
    return get_pid_association(doc_id, page=page)


class LinkAssociationPayload(BaseModel):
    tag_id: str
    instrument_id: str
    page: Optional[int] = 1


@app.post("/api/documents/{doc_id}/associations/link")
def link_association_alias(doc_id: str, payload: LinkAssociationPayload):
    map_res = get_pid_mapping(doc_id)
    mappings = map_res.get("mappings", {})
    key = str(payload.instrument_id)
    mappings[key] = {
        "symbol_id": payload.instrument_id,
        "tag_text": payload.tag_id,
        "tag_id": payload.tag_id,
        "canonical_name": "VALVE",
        "manual": True
    }
    return save_pid_mapping(doc_id, CustomMappingPayload(mappings=mappings))


@app.delete("/api/documents/{doc_id}/associations/link")
def unlink_association_alias(doc_id: str, tag_id: Optional[str] = Query(None), instrument_id: Optional[str] = Query(None)):
    map_res = get_pid_mapping(doc_id)
    mappings = map_res.get("mappings", {})
    to_delete = []
    for k, v in mappings.items():
        if (instrument_id and str(k) == str(instrument_id)) or (tag_id and v.get("tag_text") == tag_id):
            to_delete.append(k)
    for k in to_delete:
        del mappings[k]
    return save_pid_mapping(doc_id, CustomMappingPayload(mappings=mappings))


@app.put("/api/documents/{doc_id}/characteristics/{char_id}")
def update_characteristic_alias(doc_id: str, char_id: str, update_data: Dict[str, Any]):
    json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
    if not os.path.exists(json_path):
        raise HTTPException(status_code=404, detail="Report not found")
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    for c in data.get("characteristics", []):
        if str(c.get("balloon_number")) == str(char_id) or str(c.get("id")) == str(char_id):
            c.update(update_data)
            break
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    _INSPECTION_CACHE[json_path] = data
    _INSPECTION_MTIME[json_path] = os.path.getmtime(json_path)
    return {"status": "success", "char_id": char_id}


@app.delete("/api/documents/{doc_id}/characteristics/{char_id}")
def delete_characteristic_alias(doc_id: str, char_id: str):
    json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
    if not os.path.exists(json_path):
        raise HTTPException(status_code=404, detail="Report not found")
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    chars = [c for c in data.get("characteristics", []) if str(c.get("balloon_number")) != str(char_id) and str(c.get("id")) != str(char_id)]
    data["characteristics"] = chars
    data["total_characteristics"] = len(chars)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    _INSPECTION_CACHE[json_path] = data
    _INSPECTION_MTIME[json_path] = os.path.getmtime(json_path)
    return {"status": "deleted", "char_id": char_id}


@app.get("/api/documents/{doc_id}/pages/{page}/layers/{layer}")
def get_layer_alias(doc_id: str, page: int, layer: str):
    return get_document_layer(doc_id, layer, page=page)


@app.get("/api/documents/{doc_id}/export/{format}")
def export_alias(doc_id: str, format: str, page: Optional[int] = Query(None)):
    if format == "csv":
        return export_bom_endpoint(doc_id, format="csv", page=page)
    return download_file(doc_id, format, page=page)


@app.post("/api/search_and_highlight")
async def search_and_highlight_alias(file: UploadFile = File(...), targets: str = Form(...), use_yolo: bool = Form(True)):
    return await search_and_highlight_dimensions(file=file, targets=targets, use_yolo=use_yolo)


# ==============================================================================
# P&ID DATABASE HIERARCHY REST API (Document -> Sheet -> Object -> Details)
# ==============================================================================

@app.get("/api/db/documents")
def db_list_documents():
    """
    Query A: Display all processed P&ID documents with object counts and metadata.
    SELECT d.id, d.document_id, d.drawing_file, d.revision, d.processing_status, COUNT(o.id) AS total_objects
    FROM pid_documents d LEFT JOIN pid_objects o ON o.document_id = d.id GROUP BY d.id ORDER BY d.created_at DESC;
    """
    try:
        docs = database.get_documents_with_counts()
        return {"documents": docs, "count": len(docs)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database query error: {str(e)}")


@app.get("/api/db/documents/{doc_id}/objects")
def db_get_document_objects(doc_id: str, sheet: Optional[int] = Query(None)):
    """
    Query B: Retrieve objects detected ONLY in the selected document (and optional sheet).
    Ensures objects from other P&ID documents are NEVER mixed into the result.
    SELECT o.id AS object_id, o.balloon_number, s.sheet_number, o.characteristic_type,
           o.cleaned_text, o.assigned_tag, o.confidence_percent
    FROM pid_objects o JOIN pid_sheets s ON s.id = o.sheet_id
    WHERE o.document_id = $1 ORDER BY s.sheet_number, o.balloon_number;
    """
    try:
        objects = database.get_document_objects(doc_id, sheet_number=sheet)
        return {
            "document_id": doc_id,
            "sheet_number": sheet,
            "objects": objects,
            "count": len(objects)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database query error: {str(e)}")


@app.get("/api/db/objects/{object_id}")
def db_get_object_details(object_id: str):
    """
    Query C: Retrieve the complete details of a clicked object.
    SELECT d.document_id, d.drawing_file, s.sheet_number, o.*
    FROM pid_objects o JOIN pid_documents d ON d.id = o.document_id JOIN pid_sheets s ON s.id = o.sheet_id
    WHERE o.id = $1;
    """
    try:
        details = database.get_object_details(object_id)
        if not details:
            raise HTTPException(status_code=404, detail=f"Object with ID '{object_id}' not found.")
        return details
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database query error: {str(e)}")


@app.get("/api/db/export/hierarchical")
def db_export_hierarchical(doc_id: Optional[str] = Query(None), page: Optional[int] = Query(None)):
    """
    Section 5: Recommended JSON structure.
    Returns nested document-first hierarchy: Document -> Sheets -> Objects -> Details.
    """
    try:
        clean_id = urllib.parse.unquote(doc_id).strip() if doc_id else None
        data = database.export_hierarchical_json(doc_id=clean_id, page=page)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database export error: {str(e)}")


@app.post("/api/db/sync")
def db_trigger_sync():
    """Scan downloads and exports directories to ensure database is 100% up to date."""
    try:
        stats = database.sync_all_existing_data()
        hierarchical_path = os.path.join(BASE_DIR, "exports", "database_ready", "hierarchical_documents_all.json")
        database.export_hierarchical_json(hierarchical_path)
        return {"status": "success", "synced": stats}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Sync error: {str(e)}")


# Serve frontend static assets
if os.path.exists(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*60, flush=True)
    print("🚀 Optimus P&ID Server is live!", flush=True)
    print("👉 Open in browser: http://127.0.0.1:8008", flush=True)
    print("="*60 + "\n", flush=True)
    uvicorn.run("server:app", host="0.0.0.0", port=8008, reload=False)
