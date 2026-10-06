"""
CadOCR & Auto-Ballooning FAI Web Application Backend Server
FastAPI server providing REST APIs for Multi-Branch CAD Processing, OCR, YOLO GD&T,
Auto-Ballooning Inspection, AS9102 Reporting, and Static Frontend Serving.
"""

import os
try:
    import torch
except Exception:
    pass
import time
import re
import sys
import glob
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

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOADS_DIR = os.path.join(BASE_DIR, "downloads")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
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
                    try:
                        if fpath.lower().endswith(".pdf"):
                            doc_obj = pymupdf.open(fpath)
                            total_pages = len(doc_obj)
                            doc_obj.close()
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


@app.get("/api/document/{doc_id}")
def get_document_report(doc_id: str, page: Optional[int] = Query(None)):
    """Return full inspection report JSON, characteristics array, and layer URLs."""
    json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
    if not os.path.exists(json_path):
        raise HTTPException(status_code=404, detail=f"Inspection report for '{doc_id}' not found. Run pipeline first.")
    
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    total_pages = data.get("total_pages", 1)
    # Re-verify total pages against source PDF file
    candidates = [
        os.path.join(BASE_DIR, f"{doc_id}.pdf"),
        os.path.join(BASE_DIR, "samples", f"{doc_id}.pdf"),
        os.path.abspath(os.path.join(BASE_DIR, "..", f"{doc_id}.pdf"))
    ]
    for c in candidates:
        if os.path.exists(c):
            try:
                doc_obj = pymupdf.open(c)
                total_pages = max(total_pages, len(doc_obj))
                doc_obj.close()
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
            candidates.append(os.path.join(BASE_DIR, "output_ocr_annotated.png"))

    for fpath in candidates:
        if os.path.exists(fpath):
            return FileResponse(fpath, media_type="image/png")

    raise HTTPException(status_code=404, detail=f"Layer file '{layer_name}' (page {page}) not found.")


@app.get("/api/download/{doc_id}/{file_type}")
def download_file(doc_id: str, file_type: str, page: Optional[int] = Query(None)):
    """Download CSV, JSON, PNG, or PDF."""
    file_map = {
        "csv": (f"{doc_id}_inspection_report.csv", "text/csv"),
        "json": (f"{doc_id}_inspection_report.json", "application/json"),
        "ballooned_png": (f"{doc_id}_page_{page}_auto_ballooned.png" if page else f"{doc_id}_auto_ballooned.png", "image/png"),
        "ocr_png": (f"{doc_id}_page_{page}_ocr_annotated.png" if page else f"{doc_id}_ocr_annotated.png", "image/png"),
        "yolo_png": (f"{doc_id}_page_{page}_yolo_annotated.png" if page else f"{doc_id}_yolo_annotated.png", "image/png"),
        "pdf": (f"{doc_id}_multi_branch_layers.pdf", "application/pdf"),
        "all_ballooned_pdf": (f"{doc_id}_auto_ballooned_all_pages.pdf", "application/pdf"),
    }
    
    if file_type not in file_map:
        raise HTTPException(status_code=400, detail=f"Invalid file type '{file_type}'. Allowed: {list(file_map.keys())}")
        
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
    if not os.path.exists(json_path):
        raise HTTPException(status_code=404, detail=f"Inspection report for '{doc_id}' not found.")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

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
    """Export the Bill of Materials (BOM) inventory as CSV or JSON."""
    res = get_pid_association(doc_id, page=page, max_distance=max_distance, filter_mode=filter_mode)
    bom_inventory = res.get("bom_inventory", {})

    if format == "json":
        return JSONResponse(content=bom_inventory)

    csv_filename = f"{doc_id}_BOM_page_{page}.csv" if page else f"{doc_id}_BOM.csv"
    csv_path = os.path.join(DOWNLOADS_DIR, csv_filename)
    export_bom_csv(bom_inventory, csv_path)
    return FileResponse(csv_path, media_type="text/csv", filename=csv_filename)


# Real-time processing progress tracker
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


@app.post("/api/process/{doc_id}")
def process_existing_drawing(
    doc_id: str,
    pages: str = Query("all", description="Page numbers to process (e.g. 'all', '1,2,5', '1-3')"),
    use_yolo: bool = Query(True, description="Enable or disable YOLO GD&T model detection stream"),
    dpi: float = Query(300.0, description="Target DPI for CAD vector rasterization"),
    tile_size: int = Query(2500, description="Tile size for massive canvas rendering"),
    max_dimension: int = Query(12000, description="Ceiling for max drawing dimension"),
    force: bool = Query(False, description="Force re-processing even if cached")
):
    """Execute the full multi-page 4-Branch + optional YOLO + RapidOCR + Ballooning pipeline on an existing file, with smart caching."""
    # Instant cache check: if all requested pages are already processed, return immediately
    if not force and check_pages_already_cached(doc_id, pages):
        print(f"[API] Drawing '{doc_id}' requested pages '{pages}' are already fully processed and cached. Returning report immediately.")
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
            progress_callback=progress_cb
        )
        PROCESSING_PROGRESS.update({
            "is_processing": False,
            "percent": 100,
            "status": "Complete",
            "updated_at": time.time()
        })
        return get_document_report(doc_id)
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
            progress_callback=progress_cb
        )
        PROCESSING_PROGRESS.update({
            "is_processing": False,
            "percent": 100,
            "status": "Complete",
            "updated_at": time.time()
        })
        return get_document_report(base_id)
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
    """Return a crisp lightweight thumbnail for page selection modal."""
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
            return FileResponse(img_path, media_type="image/png")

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


# Serve frontend static assets
if os.path.exists(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8008, reload=False)
