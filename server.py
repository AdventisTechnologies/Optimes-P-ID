"""
CadOCR & Auto-Ballooning FAI Web Application Backend Server
FastAPI server providing REST APIs for Multi-Branch CAD Processing, OCR, YOLO GD&T,
Auto-Ballooning Inspection, AS9102 Reporting, and Static Frontend Serving.
"""

import os
import sys

# Register PyTorch CUDA & cuDNN DLL directory early so ONNXRuntime can load CUDAExecutionProvider on RTX 5080
try:
    import torch
    torch_lib = os.path.join(os.path.dirname(torch.__file__), "lib")
    if os.path.exists(torch_lib):
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(torch_lib)
            except Exception:
                pass
        os.environ["PATH"] = torch_lib + os.pathsep + os.environ.get("PATH", "")
except Exception:
    pass

if __name__ == "__main__":
    print("[INFO] Starting Optimus P&ID Backend Server...", flush=True)
    print("[INFO] Loading libraries and deep learning models (PaddleOCR, PyTorch, OpenCV)... Please wait ~10s.", flush=True)
import time
import threading
import asyncio
import re
import urllib.parse
import glob
import io
import csv
import zipfile
import datetime
import json
import uuid
import shutil
import cv2
import numpy as np
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, Request, File, UploadFile, HTTPException, Query, Body, Form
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
from pid_association import PIDAssociationEngine, export_bom_csv, organize_ocr_elements
import database
try:
    from mongo_client import load_project_env
    load_project_env()
except Exception as _env_err:
    print(f"[Warning] .env preload notice: {_env_err}", flush=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOADS_DIR = os.path.join(BASE_DIR, "downloads")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")
SAMPLES_DIR = os.path.join(BASE_DIR, "samples")
if SCRIPTS_DIR not in sys.path:
    sys.path.append(SCRIPTS_DIR)
try:
    from generate_bom_categorized import build_categorized_bom
except Exception:
    build_categorized_bom = None

try:
    import workflow_mongo_sync
except Exception as _wme:
    print(f"[Warning] workflow_mongo_sync import failed: {_wme}", flush=True)
    workflow_mongo_sync = None
os.makedirs(DOWNLOADS_DIR, exist_ok=True)
os.makedirs(FRONTEND_DIR, exist_ok=True)
os.makedirs(SAMPLES_DIR, exist_ok=True)

app = FastAPI(
    title="Optimus P&ID Inspection & Auto-Ballooning API",
    description="High-precision P&ID Diagram OCR, YOLO Equipment & Symbol Detection, Multi-Branch Layers & Inspection Backend",
    version="2.2.0"
)

# CORS middleware configured via CORS_ALLOWED_ORIGINS in .env
_cors_raw = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:7500,http://127.0.0.1:7500")
_cors_origins = [o.strip() for o in _cors_raw.split(",") if o.strip()] or ["http://127.0.0.1:7500"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_no_cache_headers(request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path == "/" or path.endswith((".html", ".css", ".js")):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


class MeasurementPayload(BaseModel):
    balloon_number: int
    measured_value: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class BatchMeasurementsPayload(BaseModel):
    measurements: List[MeasurementPayload]


class LoginPayload(BaseModel):
    username: str
    password: str
    role: Optional[str] = None


class SignupPayload(BaseModel):
    employee_id: str
    employee_name: str
    designation: str
    department: str
    email_id: str
    password: str
    phone_no: str


class ApprovalPayload(BaseModel):
    doc_id: Optional[str] = None
    manager_name: Optional[str] = None
    comments: Optional[str] = None
    notes: Optional[str] = None
    priority: Optional[str] = None


class WorkflowActionPayload(BaseModel):
    doc_id: Optional[str] = None
    user_name: Optional[str] = None
    role: Optional[str] = None
    comments: Optional[str] = None
    reason: Optional[str] = None
    email: Optional[str] = None
    reviewer_name: Optional[str] = None
    manager_name: Optional[str] = None
    revision: Optional[str] = None
    priority: Optional[str] = None


# Legacy mechanical CAD files to strictly ignore (preventing CAD shaft/part blueprints from showing in P&ID app)
CAD_IGNORE_IDS = {
    "1", "11", "24", "324", "3b", "43", "8", "9", "NumberTest1B", "Test2", "f2",
    "architecture_diagram", "page_10", "1789037548936-246ad59b-788f-43e6-abfc-61cf8b81498a_5"
}

_PDF_PAGE_COUNT_CACHE: Dict[str, int] = {}


def get_doc_workflow_stage(doc_id: str) -> str:
    """Get the current workflow stage for a document:
    'draft', 'submitted_to_reviewer', 'submitted_to_manager', or 'approved'.
    """
    clean_id = urllib.parse.unquote(str(doc_id)).strip()
    approval_file = os.path.join(DOWNLOADS_DIR, f"{clean_id}_approval.json")
    if os.path.exists(approval_file):
        try:
            with open(approval_file, "r", encoding="utf-8") as f:
                appr = json.load(f)
                if appr.get("approved"):
                    return "approved"
        except Exception:
            pass

    status_file = os.path.join(DOWNLOADS_DIR, f"{clean_id}_workflow_status.json")
    if os.path.exists(status_file):
        try:
            with open(status_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                stage = data.get("stage")
                if stage:
                    return stage
        except Exception:
            pass

    return "draft"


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
            ("vlm_annotated", f"{base_id}_vlm_annotated.png"),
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

    # Page images can be written before the aggregate report is finalized. Keep
    # those drawings discoverable so the frontend can show the pages that exist.
    page_outputs = {}
    page_re = re.compile(r"^(?P<doc>.+)_page_(?P<page>\d+)_(?P<layer>[a-z_]+)\.png$", re.IGNORECASE)
    for image_path in glob.glob(os.path.join(DOWNLOADS_DIR, "*_page_*_*.png")):
        match = page_re.match(os.path.basename(image_path))
        if not match:
            continue
        doc_id = match.group("doc")
        page_num = int(match.group("page"))
        layer = match.group("layer").lower()
        page_outputs.setdefault(doc_id, {}).setdefault(page_num, set()).add(layer)

    for doc_id, page_map in page_outputs.items():
        if doc_id in docs and docs[doc_id].get("processed"):
            continue
        page_nums = sorted(page for page, layers in page_map.items()
                           if "auto_ballooned" in layers or "grayscale" in layers or "ocr_annotated" in layers)
        if not page_nums:
            continue
        source_path = next((os.path.join(s_dir, f"{doc_id}{ext}")
                            for s_dir in search_dirs for ext in candidate_extensions
                            if os.path.isfile(os.path.join(s_dir, f"{doc_id}{ext}"))), "")
        total_pages = max(page_nums)
        if source_path.lower().endswith(".pdf"):
            try:
                with pymupdf.open(source_path) as source_pdf:
                    total_pages = max(total_pages, len(source_pdf))
            except Exception:
                pass
        available_layers = sorted({layer for layers in page_map.values() for layer in layers})
        docs[doc_id] = {
            "id": doc_id,
            "filename": os.path.basename(source_path) if source_path else f"{doc_id}.pdf",
            "filepath": source_path,
            "processed": True,
            "report_available": False,
            "total_pages": total_pages,
            "is_multipage": total_pages > 1,
            "processed_pages": page_nums,
            "total_characteristics": 0,
            "dimensions": {"width": 0, "height": 0},
            "available_layers": available_layers,
        }
        
    for base_id, doc in docs.items():
        st = get_doc_workflow_stage(base_id)
        doc["workflow_stage"] = st
        doc["stage"] = st
        doc["approved"] = (st == "approved")

    return list(docs.values())


@app.get("/api/health")
def health_check():
    return {
        "status": "online",
        "service": "Optimus P&ID · Intelligent Piping & Instrumentation Inspection Engine",
        "downloads_dir": DOWNLOADS_DIR
    }


@app.get("/api/documents")
def list_documents(all: bool = False, role: Optional[str] = Query(None)):
    """Return available P&ID drawings with metadata.
    Role-based gating (Purpose 2):
      - Originator: Can access all documents (draft, submitted_to_reviewer, submitted_to_manager, approved).
      - Reviewer: Can ONLY access documents that have been submitted to Reviewer (submitted_to_reviewer, submitted_to_manager, approved).
      - Manager: Can ONLY access documents that have been submitted to Manager (submitted_to_manager, approved).
    """
    if not isinstance(role, str):
        role = None
    doc_list = get_available_documents()
    if not all:
        doc_list = [d for d in doc_list if d.get("processed", False)]
    else:
        def doc_sort_key(x):
            return (not x["processed"], x["id"] != "Mam's_PID", x["id"].lower())
        doc_list.sort(key=doc_sort_key)

    if role:
        r_lower = role.strip().lower()
        if r_lower == "reviewer":
            allowed = {"submitted_to_reviewer", "review_started", "sent_back_to_reviewer", "submitted_to_manager", "approved"}
            doc_list = [d for d in doc_list if d.get("workflow_stage") in allowed]
        elif r_lower == "manager":
            allowed = {"submitted_to_manager", "approved"}
            doc_list = [d for d in doc_list if d.get("workflow_stage") in allowed]
        # Originator sees all

    return {"documents": doc_list, "count": len(doc_list)}


@app.get("/api/documents/mongo-suggestions")
def get_mongo_document_suggestions(q: Optional[str] = Query(None)):
    """Retrieve suggestions of existing P&ID documents stored in MongoDB.
    Allows user to verify whether a PDF / Document ID already exists in the project.
    """
    from mongo_client import get_existing_mongodb_documents
    docs = get_existing_mongodb_documents(query_str=q)
    return {"status": "success", "count": len(docs), "documents": docs}


@app.get("/api/documents/mongo-check")
def check_document_mongo(doc_id: str = Query(...), revision: Optional[str] = Query(None)):
    """Check whether a specific document_id already exists in MongoDB."""
    from mongo_client import check_document_exists_in_mongo
    res = check_document_exists_in_mongo(doc_id=doc_id, rev=revision)
    return res


@app.get("/api/documents/mongo-revisions")
def get_mongo_revision_suggestions(doc_id: Optional[str] = Query(None), q: Optional[str] = Query(None)):
    """Retrieve revision suggestions for a document checked from MongoDB."""
    from mongo_client import get_mongo_document_revisions
    return get_mongo_document_revisions(doc_id=doc_id, query_str=q)


@app.get("/api/documents/mongo-check-revision")
def check_mongo_revision(doc_id: str = Query(...), revision: str = Query(...)):
    """Check whether a specific revision exists for doc_id in MongoDB."""
    from mongo_client import check_revision_exists_in_mongo
    return check_revision_exists_in_mongo(doc_id=doc_id, rev=revision)



# In-memory caching for sub-millisecond API response
_INSPECTION_CACHE: Dict[str, Dict[str, Any]] = {}
_INSPECTION_MTIME: Dict[str, Any] = {}
_THUMBNAIL_CACHE: Dict[str, bytes] = {}

def load_cached_json(path: str) -> Optional[Dict[str, Any]]:
    if not os.path.exists(path):
        return None
    try:
        stat = os.stat(path)
        mtime = (stat.st_mtime_ns, stat.st_size)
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
def get_document_report(doc_id: str, page: Optional[int] = Query(None), role: Optional[str] = Query(None)):
    """Return full inspection report JSON, characteristics array, and layer URLs.
    Enforces role access gating (Purpose 2).
    """
    if not isinstance(role, str):
        role = None
    if not isinstance(page, int):
        page = None
    clean_id = urllib.parse.unquote(doc_id).strip()
    stage = get_doc_workflow_stage(clean_id)
    if role:
        r_lower = role.strip().lower()
        if r_lower == "reviewer" and stage not in {"submitted_to_reviewer", "review_started", "sent_back_to_reviewer", "submitted_to_manager", "approved"}:
            raise HTTPException(
                status_code=403,
                detail=f"Access Denied: Document '{clean_id}' has not been submitted to the Reviewer yet (or was withdrawn/sent back)."
            )
        elif r_lower == "manager" and stage not in {"submitted_to_manager", "approved"}:
            raise HTTPException(
                status_code=403,
                detail=f"Access Denied: Document '{clean_id}' has not been submitted to the Manager yet."
            )

    json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
    data = load_cached_json(json_path)
    if not data:
        # Serve existing page renders even when processing stopped before the
        # aggregate OCR/FAI report was written. This is an image-only view.
        page_images = glob.glob(os.path.join(DOWNLOADS_DIR, f"{doc_id}_page_*_*.png"))
        image_pages = sorted({int(m.group(1)) for p in page_images
                              if (m := re.search(r"_page_(\d+)_", os.path.basename(p)))})
        if not image_pages:
            raise HTTPException(status_code=404, detail=f"Inspection report for '{doc_id}' not found. Run pipeline first.")
        data = {
            "drawing_file": f"{doc_id}.pdf",
            "total_pages": max(image_pages),
            "processed_pages": image_pages,
            "total_characteristics": 0,
            "characteristics": [],
            "page_dimensions": {},
            "image_only": True,
            "report_available": False,
        }

    # Add draft-profile checks to legacy reports at read time so existing
    # downloads gain validation lineage without rewriting their source files.
    try:
        from pid_standards_validation import validate_pid_classification
        drawing_name = data.get("drawing_file") or f"{clean_id}.pdf"
        for characteristic in data.get("characteristics", []):
            if characteristic.get("standards_validation"):
                continue
            raw_text = characteristic.get("raw_ocr_text") or characteristic.get("cleaned_text") or ""
            validation = validate_pid_classification(
                raw_text,
                {"type": characteristic.get("characteristic_type", "UNKNOWN")}
            )
            characteristic["standards_validation"] = validation
            raw_category = str(characteristic.get("characteristic_type") or "").upper()
            is_yolo_symbol = raw_text.strip().upper() == raw_category and raw_category in {
                "VALVE", "EQUIPMENT", "PUMP", "TANK", "MOTOR", "INSTRUMENT", "COMPONENT", "OBJECT"
            }
            characteristic["classification_lineage"] = {
                "drawing_file": drawing_name,
                "pid_number": os.path.splitext(os.path.basename(drawing_name))[0],
                "page_number": characteristic.get("page_number") or characteristic.get("sheet"),
                "balloon_number": characteristic.get("balloon_number"),
                "detection_source": characteristic.get("detection_source") or ("YOLO" if is_yolo_symbol else "OCR"),
                "raw_ocr_text": raw_text,
                "bounding_box": characteristic.get("bounding_box"),
                "classification_rule": validation.get("rule_id"),
                "line_number": characteristic.get("line_number"),
                "line_link_status": "LINKED" if characteristic.get("line_number") else "NOT_LINKED",
            }
    except Exception as validation_error:
        print(f"[StandardsValidation] Could not enrich report {clean_id}: {validation_error}")
        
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
    if data.get("image_only"):
        total_pages = max(total_pages, max(processed_pages, default=1))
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
        "vlm_annotated": f"/api/layer/{doc_id}/vlm_annotated?page={active_page}",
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
        ("vlm_annotated", f"{doc_id}_page_{active_page}_vlm_annotated.png"),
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
    
    # Attach document metadata if present
    meta_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_metadata.json")
    if os.path.exists(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as mf:
                data["document_metadata"] = json.load(mf)
        except Exception:
            pass

    # Attach approval state if present
    appr_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_approval.json")
    if os.path.exists(appr_path):
        try:
            with open(appr_path, "r", encoding="utf-8") as af:
                data["approval"] = json.load(af)
        except Exception:
            pass

    # Attach workflow status / priority if present (with MongoDB fallback)
    wf_status_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_workflow_status.json")
    if os.path.exists(wf_status_path):
        try:
            with open(wf_status_path, "r", encoding="utf-8") as wf:
                wf_data = json.load(wf)
                if wf_data.get("priority"):
                    data["priority"] = wf_data.get("priority")
        except Exception:
            pass
    if not data.get("priority") and workflow_mongo_sync:
        try:
            _db = workflow_mongo_sync.get_primary_database()
            if _db is not None:
                _docs_col = workflow_mongo_sync.get_collection_name("MONGO_DOCUMENTS_COLLECTION", "documents")
                _doc_row = _db[_docs_col].find_one({"doc_id": doc_id}, {"priority": 1})
                if _doc_row and _doc_row.get("priority"):
                    data["priority"] = workflow_mongo_sync.normalize_priority(_doc_row.get("priority"))
        except Exception:
            pass

    data["workflow_stage"] = stage
    data["stage"] = stage

    return data


@app.get("/api/layer/{doc_id}/{layer_name}")
def get_document_layer(doc_id: str, layer_name: str, page: Optional[int] = Query(None)):
    """Serve specific high-resolution image layer with optional page parameter."""
    allowed_layers = [
        "grayscale", "black_and_white", "branch_1_text", "branch_2_lines",
        "branch_3_arrows", "branch_4_contours", "ocr_annotated",
        "auto_ballooned", "yolo_annotated", "vlm_annotated"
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
    clean_id = urllib.parse.unquote(doc_id).strip()
    thumb_path = os.path.join(DOWNLOADS_DIR, f"{clean_id}_thumb_{page}.png")
    if os.path.exists(thumb_path):
        return FileResponse(thumb_path, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})

    # Check processed grayscale/auto-ballooned images in downloads/
    cand_images = [
        os.path.join(DOWNLOADS_DIR, f"{clean_id}_page_{page}_grayscale.png"),
        os.path.join(DOWNLOADS_DIR, f"{clean_id}_page_{page}_auto_ballooned.png"),
    ]
    if page == 1:
        cand_images.extend([
            os.path.join(DOWNLOADS_DIR, f"{clean_id}_grayscale.png"),
            os.path.join(DOWNLOADS_DIR, f"{clean_id}_auto_ballooned.png"),
        ])
    for img_path in cand_images:
        if os.path.exists(img_path):
            try:
                img = cv2.imread(img_path)
                if img is not None:
                    h, w = img.shape[:2]
                    scale = 360.0 / max(w, 1)
                    thumb = cv2.resize(img, (360, max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
                    cv2.imwrite(thumb_path, thumb)
                    return FileResponse(thumb_path, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})
            except Exception:
                pass

    # Check raw drawings in samples/ and project root
    pdf_candidates = [
        os.path.join(SAMPLES_DIR, f"{clean_id}.pdf"),
        os.path.join(SAMPLES_DIR, clean_id),
        os.path.join(SAMPLES_DIR, f"{clean_id.replace('_', ' ')}.pdf"),
        os.path.join(SAMPLES_DIR, f"{clean_id.replace(' ', '_')}.pdf"),
        os.path.join(BASE_DIR, f"{clean_id}.pdf"),
        os.path.join(BASE_DIR, "samples", f"{clean_id}.pdf"),
        os.path.join(BASE_DIR, "samples", clean_id),
        os.path.abspath(os.path.join(BASE_DIR, "..", f"{clean_id}.pdf"))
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
                # Page out of range for this existing PDF
                raise HTTPException(status_code=404, detail=f"Page {page} out of bounds for '{doc_id}'")
            except HTTPException:
                raise
            except Exception:
                pass

    raise HTTPException(status_code=404, detail=f"Thumbnail for '{doc_id}' page {page} not found.")


@app.get("/api/download/{doc_id}/{file_type}")
def download_file(doc_id: str, file_type: str, page: Optional[int] = Query(None)):
    """Download CSV, JSON, PNG, or PDF across all sheets."""
    import urllib.parse, re
    clean_id = urllib.parse.unquote(doc_id).strip()
    safe_name = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', clean_id)

    if file_type in ["json", "report_json", "report-json", "fai_json"]:
        rep_path = os.path.join(DOWNLOADS_DIR, f"{clean_id}_inspection_report.json")
        if os.path.exists(rep_path):
            return FileResponse(rep_path, media_type="application/json", filename=f"{safe_name}_inspection_report.json")
        data = database.export_hierarchical_json(doc_id=clean_id, page=page)
        return Response(
            content=json.dumps(data, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}_hierarchical_instruments.json"'}
        )
    if file_type in ["csv", "report_csv", "report-csv", "fai_csv"]:
        csv_path = os.path.join(DOWNLOADS_DIR, f"{clean_id}_inspection_report.csv")
        if os.path.exists(csv_path):
            return FileResponse(csv_path, media_type="text/csv", filename=f"{safe_name}_inspection_report.csv")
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
        "vlm_png": (f"{doc_id}_page_{page}_vlm_annotated.png" if page else f"{doc_id}_vlm_annotated.png", "image/png"),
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
    min_confidence: float = Query(0.70)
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

    def is_yolo_symbol_characteristic(c: Dict[str, Any]) -> bool:
        if c.get("is_object") is True:
            return True
        src = str(c.get("source") or c.get("detection_source") or "").lower()
        if "yolo" in src:
            return True
        if str(c.get("type", "")).upper() == "OBJECT":
            return True
        txt = str(c.get("cleaned_text") or c.get("raw_ocr_text") or c.get("requirement") or "").strip().upper()
        if txt in ["VALVE", "INSTRUMENT", "EQUIPMENT", "PUMP", "TANK", "MOTOR", "REACTOR", "HEAT_EXCHANGER", "OBJECT", "COMPONENT"]:
            return True
        return False

    symbols = []
    ocr_texts = []

    for c in chars:
        conf = float(c.get("confidence", 1.0))
        if is_yolo_symbol_characteristic(c) and conf < 0.70:
            continue
        if conf < min_conf_val:
            continue
        bbox = c.get("bounding_box") or c.get("bbox")
        if not bbox or len(bbox) != 4:
            continue

        if is_yolo_symbol_characteristic(c):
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


@app.get("/api/pid/organized-ocr/{doc_id}")
def get_organized_ocr(doc_id: str, page: Optional[int] = Query(None)):
    """
    Returns strictly organized OCR text elements according to P&ID standards:
    - tags: All verified exact tags
    - instruments: Instrument loop tags (PIT, LIT, FIT, TIT, etc.)
    - valves: All control, manual, and safety valve tags (BAV, SDV, PV, PSV, etc.)
    - equipment: Pumps, vessels, tanks, heat exchangers, compressors
    - lines: Process & utility piping line callouts
    - notes: Drawing notes, title blocks, tolerances, dimensions
    """
    json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
    data = load_cached_json(json_path)
    if not data:
        raise HTTPException(status_code=404, detail=f"Inspection report for '{doc_id}' not found.")

    chars = data.get("characteristics", [])
    if page is not None:
        chars = [c for c in chars if int(c.get("page_number", c.get("sheet", 1))) == int(page)]

    # Separate non-symbol OCR text elements
    ocr_texts = []
    for c in chars:
        cat = str(c.get("characteristic_type", "OTHER")).upper()
        if cat not in ["VALVE", "INSTRUMENT", "EQUIPMENT", "PUMP", "TANK", "MOTOR", "REACTOR", "HEAT_EXCHANGER", "OBJECT", "COMPONENT"] and not c.get("is_object"):
            ocr_texts.append(c)

    organized = organize_ocr_elements(ocr_texts)
    organized["doc_id"] = doc_id
    organized["page"] = page
    return organized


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


@app.get("/api/export/{doc_id}/fused/csv")
@app.get("/api/export/{doc_id}/fused_and_missing/csv")
def export_fused_csv_endpoint(doc_id: str, page: Optional[int] = Query(None)):
    """Export fused pairs and missing elements together in requested Fused Pair CSV format."""
    clean_id = urllib.parse.unquote(doc_id).strip()
    safe_name = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', clean_id)
    assoc_res = get_pid_association(doc_id=clean_id, page=page)
    associations = assoc_res.get("associations", [])
    untagged_symbols = assoc_res.get("untagged_symbols", [])

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Document ID", "Sheet", "YOLO BALLOWN NO", "OCR BALLOWN NO",
        "YOLO EXTRATED", "OCR EXTRATED", "YOLO LOCATION", "OCR LOCATION",
        "Confidence YOLO", "CONFIDENT OCR"
    ])

    # 1. First write all Fused Pairs
    for a in associations:
        sym_id = a.get("symbol_id", "")
        tag_id = a.get("tag_id", "")
        yolo_balloon = str(sym_id) if str(sym_id).startswith("#") else f"#{sym_id}"
        ocr_balloon = (str(tag_id) if str(tag_id).startswith("#") else f"#{tag_id}") if tag_id else ""
        yolo_extrated = a.get("symbol_type") or a.get("component_category") or "VALVE"
        ocr_extrated = a.get("tag_text") or a.get("canonical_name") or ""
        sym_bbox = a.get("symbol_bbox") or [0, 0, 0, 0]
        tag_bbox = a.get("tag_bbox") or [0, 0, 0, 0]
        yolo_loc = f"({sym_bbox[0]}, {sym_bbox[1]})"
        ocr_loc = f"({tag_bbox[0]}, {tag_bbox[1]})"
        sym_c = a.get("symbol_confidence", a.get("confidence", 0.76))
        tag_c = a.get("tag_confidence", 0.99)
        conf_yolo = f"{round(float(sym_c) * (100 if float(sym_c) <= 1 else 1))}%"
        conf_ocr = f"{round(float(tag_c) * (100 if float(tag_c) <= 1 else 1))}%"

        writer.writerow([
            clean_id,
            a.get("sheet", page or 1),
            yolo_balloon,
            ocr_balloon,
            yolo_extrated,
            ocr_extrated,
            yolo_loc,
            ocr_loc,
            conf_yolo,
            conf_ocr
        ])

    # 2. Next write all Missing Untagged Elements
    for u in untagged_symbols:
        sym_id = u.get("id") or u.get("balloon_number", "")
        yolo_balloon = str(sym_id) if str(sym_id).startswith("#") else f"#{sym_id}"
        ocr_balloon = ""
        yolo_extrated = u.get("symbol_type") or u.get("characteristic_type") or "VALVE"
        ocr_extrated = "⚠️ Unmapped (No Tag Found)"
        sym_bbox = u.get("bbox") or u.get("bounding_box") or [0, 0, 0, 0]
        yolo_loc = f"({sym_bbox[0]}, {sym_bbox[1]})"
        ocr_loc = ""
        sym_c = u.get("confidence", 1.0)
        conf_yolo = f"{round(float(sym_c) * (100 if float(sym_c) <= 1 else 1))}%"
        conf_ocr = ""

        writer.writerow([
            clean_id,
            u.get("sheet", page or 1),
            yolo_balloon,
            ocr_balloon,
            yolo_extrated,
            ocr_extrated,
            yolo_loc,
            ocr_loc,
            conf_yolo,
            conf_ocr
        ])

    csv_content = output.getvalue()
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_Fused_and_Missing_BOM.csv"'}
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
    """Export a complete master package containing all CSV exports in a single ZIP file."""
    mem_zip = io.BytesIO()
    with zipfile.ZipFile(mem_zip, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        bom_csv_path = os.path.join(BASE_DIR, "exports", "database_ready", "bill_of_materials_all.csv")
        ocr_csv_path = os.path.join(BASE_DIR, "exports", "database_ready", "ocr_yolo_detections_all.csv")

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
    if build_categorized_bom:
        bom_data, _ = build_categorized_bom(doc_id=None, page=None)
        return bom_data
    raise HTTPException(status_code=404, detail="Categorized BOM not generated yet.")


@app.get("/api/bom/categorized/{doc_id}")
def get_document_categorized_bom(doc_id: str):
    """Retrieve document-specific categorized Bill of Materials matching Image 1 & 2 specification."""
    if build_categorized_bom:
        bom_data, _ = build_categorized_bom(doc_id=doc_id, page=None)
        if bom_data and bom_data.get("documents"):
            return bom_data["documents"][0]
    fpath = os.path.join(BASE_DIR, "exports", "database_ready", "bill_of_materials_all.json")
    if os.path.exists(fpath):
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
        for doc in data.get("documents", []):
            if doc.get("document_id") == doc_id:
                return doc
    raise HTTPException(status_code=404, detail=f"BOM for document '{doc_id}' not found.")


@app.get("/api/bom/separated/{doc_id}")
def get_document_separated_bom(doc_id: str):
    """Retrieve Bill of Materials cleanly separated into YOLO detections and OCR tags."""
    try:
        from export_separated_bom import generate_separated_bom
        clean_id = urllib.parse.unquote(doc_id).strip()
        data = generate_separated_bom(clean_id)
        if data:
            return data
    except Exception as e:
        print(f"[Warning] Separated BOM error: {e}")
    raise HTTPException(status_code=404, detail=f"Separated BOM for '{doc_id}' not found.")


@app.post("/api/pid/bom/store-mongo/{doc_id}")
async def store_bom_mongo_endpoint(doc_id: str, request: Request = None):
    """Store the structured Bill of Materials for a document into MongoDB."""
    try:
        from scripts.store_bom_mongodb import build_and_store_bom_mongo
        clean_id = urllib.parse.unquote(doc_id).strip()
        body_data = {}
        if request:
            try:
                body_data = await request.json()
            except Exception:
                body_data = {}

        result = build_and_store_bom_mongo(
            clean_id,
            originator_name=body_data.get("originator_name") or body_data.get("orginator_name"),
            reviewer_name=body_data.get("reviewer_name"),
            manager_name=body_data.get("manager_name"),
            revision_no=body_data.get("revision_no"),
            custom_metadata=body_data
        )
        if result:
            bom = result.get("bill_of_material", {})
            return {
                "status": "success",
                "message": f"Bill of Materials for '{clean_id}' successfully stored in MongoDB.",
                "document_id": result.get("document_id", clean_id),
                "originator_name": result.get("originator_name"),
                "reviewer_name": result.get("reviewer_name"),
                "manager_name": result.get("manager_name"),
                "revision_no": result.get("revision_no"),
                "date": result.get("date"),
                "discipline": result.get("discipline"),
                "extracted_by_yolo_count": bom.get("extracted_by_yolo", {}).get("count", 0),
                "extracted_by_ocr_count": bom.get("extracted_by_ocr", {}).get("count", 0),
                "tagged_together_count": bom.get("tagged_together", {}).get("count", 0),
                "unmapped_elements_count": bom.get("unmapped_elements", {}).get("count", 0)
            }
    except Exception as e:
        print(f"[MongoDB API Error] {e}")
        raise HTTPException(status_code=500, detail=str(e))
    raise HTTPException(status_code=404, detail=f"Could not build BOM for '{doc_id}' to store in MongoDB.")


@app.get("/api/pid/bom/mongo/{doc_id}")
def get_bom_mongo_endpoint(doc_id: str):
    """Retrieve stored Bill of Materials document directly from MongoDB."""
    try:
        from mongo_client import get_bom_collections
        p_col, _ = get_bom_collections()
        if p_col is None:
            raise HTTPException(status_code=503, detail="MongoDB is not reachable.")
        clean_id = urllib.parse.unquote(doc_id).strip()
        # Find by top-level document_id, document_metadata.document_id, or _id
        doc = p_col.find_one({"document_id": clean_id}, {"_id": 0})
        if not doc:
            doc = p_col.find_one({"document_metadata.document_id": clean_id}, {"_id": 0})
        if not doc:
            doc = p_col.find_one({"_id": clean_id}, {"_id": 0})
        if not doc:
            doc = p_col.find_one({"document_id": {"$regex": f"^{re.escape(clean_id)}", "$options": "i"}}, {"_id": 0})
        if doc:
            return doc
    except Exception as e:
        print(f"[MongoDB Get Error] {e}")
        raise HTTPException(status_code=500, detail=str(e))
    raise HTTPException(status_code=404, detail=f"Bill of Materials for '{doc_id}' not found in MongoDB.")


# =========================================================
# VALIDATOR SHEET & BILL OF MATERIAL RECONCILIATION API
# =========================================================

@app.post("/api/validator/compare")
async def compare_validator_and_bom_endpoint(
    validator_file: Optional[UploadFile] = File(None),
    bom_file: Optional[UploadFile] = File(None),
    doc_id: Optional[str] = Form(None),
    sheet: Optional[str] = Form(None),
    bom_records_json: Optional[str] = Form(None)
):
    """Cross-verify Validator Sheet against Bill of Material Datasheet (CSV or JSON)."""
    try:
        from scripts.bom_validator_engine import parse_sheet_content, compare_validator_and_bom, get_default_pid_bom_records
        
        target_doc = (doc_id or "Mam's_PID").strip()
        val_name = validator_file.filename if validator_file and validator_file.filename else "validator_sheet.csv"
        bom_name = bom_file.filename if bom_file and bom_file.filename else f"{target_doc}_BOM"

        # 1. Parse Validator Sheet
        if validator_file and validator_file.filename:
            val_bytes = await validator_file.read()
            val_records = parse_sheet_content(val_bytes, val_name)
        else:
            val_candidates = [
                os.path.join(SAMPLES_DIR, f"{target_doc}_validation_reference.csv"),
                os.path.join(SAMPLES_DIR, f"{target_doc}_Fused_and_Missing_BOM.csv"),
                os.path.join(DOWNLOADS_DIR, f"{target_doc}_validation_reference.csv"),
                os.path.join(SAMPLES_DIR, "sample_validator_sheet.csv")
            ]
            val_records = []
            val_name = "sample_validator_sheet.csv"
            for vc in val_candidates:
                if os.path.exists(vc):
                    with open(vc, "rb") as f:
                        val_records = parse_sheet_content(f.read(), os.path.basename(vc))
                    val_name = os.path.basename(vc)
                    break

        # 2. Parse BOM Datasheet (from uploaded file, in-memory JSON, or active document records)
        if bom_file and bom_file.filename:
            bom_bytes = await bom_file.read()
            bom_records = parse_sheet_content(bom_bytes, bom_name)
        elif bom_records_json and bom_records_json.strip():
            try:
                parsed_json = json.loads(bom_records_json)
                if isinstance(parsed_json, list):
                    bom_records = parsed_json
                elif isinstance(parsed_json, dict):
                    bom_records = parsed_json.get("items", []) or parsed_json.get("records", [])
                else:
                    bom_records = get_default_pid_bom_records(target_doc)
            except Exception:
                bom_records = get_default_pid_bom_records(target_doc)
        else:
            bom_records = get_default_pid_bom_records(target_doc)
            if not bom_records:
                sample_bom = os.path.join(SAMPLES_DIR, "sample_bom_datasheet.csv")
                if os.path.exists(sample_bom):
                    with open(sample_bom, "rb") as f:
                        bom_records = parse_sheet_content(f.read(), "sample_bom_datasheet.csv")
                    bom_name = "sample_bom_datasheet.csv"

        report = compare_validator_and_bom(
            validator_records=val_records,
            bom_records=bom_records,
            validator_filename=val_name,
            bom_filename=bom_name,
            doc_id=target_doc,
            sheet_filter=sheet
        )

        # Save report JSON in downloads
        out_path = os.path.join(DOWNLOADS_DIR, f"{target_doc}_validation_report.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

        return report
    except Exception as e:
        print(f"[Validator Compare Error] {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/validator/report/{doc_id}")
def get_validation_report_endpoint(doc_id: str):
    """Retrieve existing validation report for a document, or generate on-the-fly."""
    clean_id = urllib.parse.unquote(doc_id).strip()
    out_path = os.path.join(DOWNLOADS_DIR, f"{clean_id}_validation_report.json")
    if os.path.exists(out_path):
        try:
            with open(out_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    from scripts.bom_validator_engine import parse_sheet_content, compare_validator_and_bom, get_default_pid_bom_records
    val_candidates = [
        os.path.join(SAMPLES_DIR, f"{clean_id}_validation_reference.csv"),
        os.path.join(SAMPLES_DIR, f"{clean_id}_Fused_and_Missing_BOM.csv"),
        os.path.join(DOWNLOADS_DIR, f"{clean_id}_validation_reference.csv"),
        os.path.join(SAMPLES_DIR, "sample_validator_sheet.csv")
    ]
    val_records = []
    val_name = "sample_validator_sheet.csv"
    for vc in val_candidates:
        if os.path.exists(vc):
            with open(vc, "rb") as f:
                val_records = parse_sheet_content(f.read(), os.path.basename(vc))
            val_name = os.path.basename(vc)
            break

    bom_records = get_default_pid_bom_records(clean_id)
    report = compare_validator_and_bom(
        validator_records=val_records,
        bom_records=bom_records,
        validator_filename=val_name,
        bom_filename=f"{clean_id}_BOM",
        doc_id=clean_id
    )
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report


@app.get("/api/validator/export/{doc_id}/csv")
def export_validation_report_csv(doc_id: str):
    """Export validation report as CSV download."""
    import io, csv
    rep = get_validation_report_endpoint(doc_id)
    csv_buf = io.StringIO()
    writer = csv.writer(csv_buf)
    writer.writerow(["#", "Status", "Category", "Tag / Identifier", "Sheet", "Validator Description", "BOM Description", "BOM Spec", "Coordinates", "Discrepancy Notes"])
    for idx, it in enumerate(rep.get("items", []), start=1):
        writer.writerow([
            idx,
            it.get("status_display") or it.get("status", ""),
            it.get("category_display") or it.get("category", ""),
            it.get("tag", ""),
            it.get("sheet", 1),
            it.get("validator_description", ""),
            it.get("bom_description", ""),
            it.get("bom_spec", ""),
            it.get("bom_location", ""),
            it.get("discrepancy_note", "")
        ])
    return Response(
        content=csv_buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={doc_id}_validation_report.csv"}
    )


# ==============================================================================
# REVISION CHECKER API ENDPOINTS (Cross-Revision Validation & Segregation)
# ==============================================================================

@app.get("/api/revision/available-revisions")
def get_available_revisions_endpoint():
    """List all available documents and their revisions stored in MongoDB and project directories."""
    try:
        from scripts.revision_checker_engine import get_available_documents_and_revisions
        return get_available_documents_and_revisions()
    except Exception as e:
        print(f"[RevisionChecker API Error] {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/revision/compare")
async def compare_revisions_endpoint(
    doc_id_a: Optional[str] = Form(None),
    rev_a: Optional[str] = Form(None),
    doc_id_b: Optional[str] = Form(None),
    rev_b: Optional[str] = Form(None),
    sheet: Optional[str] = Form(None),
    rev_a_file: Optional[UploadFile] = File(None),
    rev_b_file: Optional[UploadFile] = File(None),
    live_records_a_json: Optional[str] = Form(None),
    live_records_b_json: Optional[str] = Form(None)
):
    """
    Compare two revisions of a P&ID document or uploaded revision datasets.
    Segregates drawing data into Matched, Mismatched, and Recommended Ones.
    """
    try:
        import importlib
        import scripts.revision_checker_engine as rce
        importlib.reload(rce)
        compare_p_and_id_revisions = rce.compare_p_and_id_revisions
        file_content_a = None
        pdf_bytes_a = None
        pdf_filename_a = None
        if rev_a_file and rev_a_file.filename:
            bytes_a = await rev_a_file.read()
            if rev_a_file.filename.lower().endswith(".pdf"):
                pdf_bytes_a = bytes_a
                pdf_filename_a = rev_a_file.filename
            else:
                file_content_a = bytes_a.decode("utf-8", errors="ignore")

        file_content_b = None
        pdf_bytes_b = None
        pdf_filename_b = None
        if rev_b_file and rev_b_file.filename:
            bytes_b = await rev_b_file.read()
            if rev_b_file.filename.lower().endswith(".pdf"):
                pdf_bytes_b = bytes_b
                pdf_filename_b = rev_b_file.filename
            else:
                file_content_b = bytes_b.decode("utf-8", errors="ignore")

        live_records_a = None
        if live_records_a_json and live_records_a_json.strip():
            try:
                live_records_a = json.loads(live_records_a_json)
            except Exception:
                pass

        live_records_b = None
        if live_records_b_json and live_records_b_json.strip():
            try:
                live_records_b = json.loads(live_records_b_json)
            except Exception:
                pass

        clean_doc_a = (doc_id_a or (pdf_filename_a if pdf_filename_a else "1034-PR-PID-061_REV-03")).strip()
        clean_rev_a = (rev_a or "REV_03").strip()
        clean_doc_b = (doc_id_b or (pdf_filename_b if pdf_filename_b else "1034-PR-PID-061_REV_04")).strip()
        clean_rev_b = (rev_b or "REV_04").strip()

        report = compare_p_and_id_revisions(
            doc_id_a=clean_doc_a,
            rev_a=clean_rev_a,
            doc_id_b=clean_doc_b,
            rev_b=clean_rev_b,
            sheet_filter=sheet,
            file_content_a=file_content_a,
            file_content_b=file_content_b,
            live_records_a=live_records_a,
            live_records_b=live_records_b,
            pdf_bytes_a=pdf_bytes_a,
            pdf_filename_a=pdf_filename_a,
            pdf_bytes_b=pdf_bytes_b,
            pdf_filename_b=pdf_filename_b
        )

        # Cache report in downloads
        safe_name = f"{clean_doc_a}_{clean_rev_a}_vs_{clean_doc_b}_{clean_rev_b}".replace(" ", "_").replace("/", "_")
        out_path = os.path.join(DOWNLOADS_DIR, f"{safe_name}_revision_report.json")
        try:
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2)
        except Exception:
            pass

        return report
    except Exception as e:
        print(f"[Revision Compare Error] {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/revision/export/{doc_id}")
def export_revision_report_endpoint(
    doc_id: str,
    rev_a: Optional[str] = Query("REV_01"),
    rev_b: Optional[str] = Query("REV_05"),
    sheet: Optional[str] = Query(None),
    format: Optional[str] = Query("csv")
):
    """Export revision comparison report as CSV or JSON download."""
    from scripts.revision_checker_engine import compare_p_and_id_revisions
    clean_id = urllib.parse.unquote(doc_id).strip()
    report = compare_p_and_id_revisions(
        doc_id_a=clean_id,
        rev_a=rev_a,
        doc_id_b=clean_id,
        rev_b=rev_b,
        sheet_filter=sheet
    )

    if format in ["xlsx", "excel"]:
        xlsx_path = os.path.join(DOWNLOADS_DIR, "1034-PR-PID-061_Revision_Comparison_Audit.xlsx")
        if not os.path.exists(xlsx_path):
            from scripts.generate_pid_revision_audit import run_full_revision_check
            rev03_csv = r"C:\Users\Admin\Downloads\1034-PR-PID-061_REV-03-PID_bill_of_materials.csv"
            rev04_csv = r"C:\Users\Admin\Downloads\1034-PR-PID-061_REV_04_26.05.2026_bill_of_materials.csv"
            out_zip = os.path.join(DOWNLOADS_DIR, "1034-PR-PID-061_category_ordered_json.zip")
            run_full_revision_check(rev03_csv, rev04_csv, xlsx_path, out_zip)
        if os.path.exists(xlsx_path):
            return FileResponse(
                path=xlsx_path,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                filename=f"{clean_id}_{rev_a}_vs_{rev_b}_audit.xlsx"
            )

    if format == "zip":
        zip_path = os.path.join(DOWNLOADS_DIR, "1034-PR-PID-061_category_ordered_json.zip")
        if os.path.exists(zip_path):
            return FileResponse(
                path=zip_path,
                media_type="application/zip",
                filename=f"{clean_id}_category_ordered_json.zip"
            )

    if format == "json":
        return Response(
            content=json.dumps(report, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename={clean_id}_{rev_a}_vs_{rev_b}_revision_report.json"}
        )

    # Generate CSV
    csv_buf = io.StringIO()
    writer = csv.writer(csv_buf)
    writer.writerow(["#", "Status Group", "Revision Status", "Category", f"Base Rev ({rev_a}) Tag", f"Target Rev ({rev_b}) Tag", "Sheet", "Delta Summary", "Recommendation", "Action"])
    for r in report.get("rows", []):
        writer.writerow([
            r.get("num", ""),
            r.get("status_group", ""),
            r.get("status_display", ""),
            r.get("category", ""),
            r.get("tag_a", ""),
            r.get("tag_b", ""),
            r.get("sheet", ""),
            r.get("delta_summary", ""),
            r.get("recommendation", ""),
            r.get("action_label", "")
        ])

    return Response(
        content=csv_buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={clean_id}_{rev_a}_vs_{rev_b}_revision_report.csv"}
    )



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
    """Inspect an uploaded PDF or image file and return metadata (page count, dimensions, thumbnails) without full processing."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename required.")
    
    orig_name = file.filename
    base_id = os.path.splitext(orig_name)[0].replace(" ", "_")
    ext = os.path.splitext(orig_name)[1].lower()
    
    # REQUIREMENT: Store the uploaded PDF file in the samples folder safely without modifying untouched files
    save_path = os.path.join(SAMPLES_DIR, f"{base_id}{ext}")
    content = await file.read()
    should_write = True
    if os.path.exists(save_path):
        try:
            if os.path.getsize(save_path) == len(content):
                with open(save_path, "rb") as cur_f:
                    if cur_f.read() == content:
                        should_write = False
        except Exception:
            should_write = True
    if should_write:
        with open(save_path, "wb") as f:
            f.write(content)

    if orig_name != f"{base_id}{ext}":
        try:
            orig_path = os.path.join(SAMPLES_DIR, orig_name)
            should_write_orig = True
            if os.path.exists(orig_path):
                if os.path.getsize(orig_path) == len(content):
                    with open(orig_path, "rb") as cur_orig:
                        if cur_orig.read() == content:
                            should_write_orig = False
            if should_write_orig:
                with open(orig_path, "wb") as f_orig:
                    f_orig.write(content)
        except Exception:
            pass
        
    total_pages = 1
    page_dims = {}
    thumbnails = {}
    if ext == ".pdf":
        try:
            doc_obj = pymupdf.open(save_path)
            total_pages = len(doc_obj)
            _PDF_PAGE_COUNT_CACHE[save_path] = total_pages
            for i in range(min(total_pages, 100)):
                page_num = i + 1
                pg = doc_obj.load_page(i)
                rect = pg.rect
                page_dims[str(page_num)] = {
                    "width": int(rect.width * 300 / 72.0),
                    "height": int(rect.height * 300 / 72.0)
                }
                # Pre-generate crisp thumbnail for instant UI display
                thumb_path = os.path.join(DOWNLOADS_DIR, f"{base_id}_thumb_{page_num}.png")
                mat = pymupdf.Matrix(0.25, 0.25)
                pix = pg.get_pixmap(matrix=mat)
                pix.save(thumb_path)
                thumbnails[str(page_num)] = f"/api/thumbnail/{urllib.parse.quote(base_id)}/{page_num}"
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
                thumbnails["1"] = f"/api/thumbnail/{urllib.parse.quote(base_id)}/1"
        except Exception:
            pass

    return {
        "status": "success",
        "doc_id": base_id,
        "filename": orig_name,
        "total_pages": total_pages,
        "page_dimensions": page_dims,
        "thumbnails": thumbnails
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


@app.post("/api/import/supporting-doc")
async def upload_supporting_doc(
    doc_id: str = Form(""),
    doc_type: str = Form("datasheet"),
    file: UploadFile = File(...)
):
    """Save supporting documents (Datasheet or Checklist) into downloads directory."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename required")
    safe_name = os.path.basename(file.filename)
    prefix = f"{doc_id}_{doc_type}_" if doc_id else f"{doc_type}_"
    dest_path = os.path.join(DOWNLOADS_DIR, f"{prefix}{safe_name}")
    content = await file.read()
    with open(dest_path, "wb") as f:
        f.write(content)
    return {"status": "success", "filename": safe_name, "saved_as": os.path.basename(dest_path)}


@app.post("/api/process/{doc_id}")
def process_existing_drawing(
    doc_id: str,
    pages: str = Query("all", description="Page numbers to process (e.g. 'all', '1,2,5', '1-3')"),
    use_yolo: bool = Query(True, description="Enable or disable YOLO GD&T model detection stream"),
    use_vlm: bool = Query(False, description="Enable or disable Qwen2.5-VL Vision-Language Model cognitive inspection"),
    dpi: float = Query(300.0, description="Target DPI for CAD vector rasterization"),
    tile_size: int = Query(2500, description="Tile size for massive canvas rendering"),
    max_dimension: int = Query(12000, description="Ceiling for max drawing dimension"),
    force: bool = Query(False, description="Force re-processing even if cached"),
    custom_doc_id: Optional[str] = Query(None, description="Custom Document ID for database retrieval"),
    revision: Optional[str] = Query(None, description="Document Revision number for database retrieval"),
    originator_name: Optional[str] = Query(None, description="Originator name"),
    reviewer_name: Optional[str] = Query(None, description="Reviewer name"),
    manager_name: Optional[str] = Query(None, description="Manager name")
):
    """Execute the full multi-page 4-Branch + optional YOLO + RapidOCR + Ballooning pipeline on an existing file, with smart caching."""
    # Persist metadata to downloads for future retrieval
    if custom_doc_id or revision or originator_name or reviewer_name or manager_name:
        try:
            target_meta_id = custom_doc_id or doc_id
            meta_path = os.path.join(DOWNLOADS_DIR, f"{target_meta_id}_metadata.json")
            m_data = {}
            if os.path.exists(meta_path):
                with open(meta_path, "r", encoding="utf-8") as mf:
                    m_data = json.load(mf)
            if originator_name:
                m_data["originator_name"] = originator_name
                m_data["orginator_name"] = originator_name
            if reviewer_name:
                m_data["reviewer_name"] = reviewer_name
            if manager_name:
                m_data["manager_name"] = manager_name
            if custom_doc_id:
                m_data["document_id"] = custom_doc_id
            if revision:
                m_data["revision_no"] = revision
            with open(meta_path, "w", encoding="utf-8") as mwf:
                json.dump(m_data, mwf, indent=2)
        except Exception as me:
            print(f"[MetadataSync] Notice: {me}")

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

        # Document is imported/processed by Originator: mark initial workflow stage as 'draft'
        # PURPOSE 1: BOM upload to MongoDB is deferred until Originator edits and clicks 'Submit Document To Reviewer'
        try:
            target_id = custom_doc_id or doc_id
            status_file = os.path.join(DOWNLOADS_DIR, f"{target_id}_workflow_status.json")
            with open(status_file, "w", encoding="utf-8") as sf:
                json.dump({
                    "doc_id": target_id,
                    "stage": "draft",
                    "originator_name": originator_name or "Originator",
                    "reviewer_name": reviewer_name or "",
                    "manager_name": manager_name or "",
                    "revision_no": revision,
                    "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }, sf, indent=2)
            print(f"[Workflow Status] Initialized '{target_id}' as 'draft'. BOM MongoDB upload deferred until submit.", flush=True)

            # Record IMPORTED event in MongoDB audit_logs and documents
            if workflow_mongo_sync:
                workflow_mongo_sync.record_import_event(
                    doc_id=target_id,
                    revision=revision or "00",
                    originator_name=originator_name or "Dhanush",
                    reviewer_name=reviewer_name or "",
                    manager_name=manager_name or "",
                    document_name=doc_id,
                    comments="I have uploaded this document",
                    pages=1
                )
        except Exception as sf_err:
            print(f"[Workflow Status Notice] Could not init status file or mongo sync: {sf_err}", flush=True)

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
        print(f"[API] Processing drawing: {src_file} (pages='{pages}', use_yolo={use_yolo}, use_vlm={use_vlm}, dpi={dpi}, tile_size={tile_size}, max_dim={max_dimension})...")
        process_multipage_pdf(
            pdf_path=src_file,
            page_selection=pages,
            output_dir=DOWNLOADS_DIR,
            use_yolo=use_yolo,
            use_vlm=use_vlm,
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

        # Document is imported/processed by Originator: mark initial workflow stage as 'draft'
        # PURPOSE 1: BOM upload to MongoDB is deferred until Originator edits and clicks 'Submit Document To Reviewer'
        try:
            target_id = custom_doc_id or doc_id
            status_file = os.path.join(DOWNLOADS_DIR, f"{target_id}_workflow_status.json")
            with open(status_file, "w", encoding="utf-8") as sf:
                json.dump({
                    "doc_id": target_id,
                    "stage": "draft",
                    "originator_name": originator_name or "Originator",
                    "reviewer_name": reviewer_name or "",
                    "manager_name": manager_name or "",
                    "revision_no": revision,
                    "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }, sf, indent=2)
            print(f"[Workflow Status] Initialized '{target_id}' as 'draft'. BOM MongoDB upload deferred until submit.", flush=True)

            # Record IMPORTED event in MongoDB audit_logs and documents
            if workflow_mongo_sync:
                workflow_mongo_sync.record_import_event(
                    doc_id=target_id,
                    revision=revision or "00",
                    originator_name=originator_name or "Dhanush",
                    reviewer_name=reviewer_name or "",
                    manager_name=manager_name or "",
                    document_name=doc_id,
                    comments="I have uploaded this document",
                    pages=1
                )
        except Exception as sf_err:
            print(f"[Workflow Status Notice] Could not init status file or mongo sync: {sf_err}", flush=True)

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


@app.post("/api/auth/login")
def auth_login(payload: LoginPayload):
    """Authenticate user with credentials against MongoDB (MONGODB in .env -> Optimes_p&id).
    Matches email_id, username, employee_name, or employee_id.
    """
    uname = (payload.username or "").strip()
    pwd = (payload.password or "").strip()

    if not uname:
        raise HTTPException(status_code=400, detail="Username or email is required.")
    if not pwd:
        raise HTTPException(status_code=400, detail="Password is required.")

    try:
        from mongo_client import authenticate_employee
        success, user_data, msg = authenticate_employee(uname, pwd)
    except Exception as e:
        print(f"[Auth Error] MongoDB authentication error: {e}", flush=True)
        raise HTTPException(status_code=503, detail="Authentication service unavailable. Verify MongoDB in .env.")

    if not success or not user_data:
        raise HTTPException(status_code=401, detail=msg or "Authentication failed.")

    # Role check if explicitly requested
    req_role = (payload.role or "").strip().lower()
    if req_role and req_role != user_data["role"].lower():
        raise HTTPException(
            status_code=400,
            detail=f"Role mismatch: User '{uname}' has role '{user_data['role']}', cannot login as '{payload.role}'."
        )

    print(f"[Auth Success] User '{uname}' authenticated as {user_data['role']} ({user_data['name']}) from MongoDB.", flush=True)
    return user_data


@app.post("/api/auth/signup", status_code=201)
def auth_signup(payload: SignupPayload):
    """Register a new employee login in MongoDB (Optimes_p&id.Employee_deteils / Employee_details)."""
    try:
        from mongo_client import register_employee
        ok, user_data, msg, status_code = register_employee(
            employee_id=payload.employee_id,
            employee_name=payload.employee_name,
            designation=payload.designation,
            department=payload.department,
            email_id=payload.email_id,
            password=payload.password,
            phone_no=payload.phone_no,
        )
    except Exception as e:
        print(f"[Auth SignUp Error] MongoDB registration error: {e}", flush=True)
        raise HTTPException(status_code=500, detail=f"Registration error ({type(e).__name__}): {str(e)}")

    if not ok or not user_data:
        raise HTTPException(status_code=status_code, detail=msg or "Could not create account.")

    print(f"[Auth SignUp] Registered {user_data['designation']} '{user_data['employee_name']}' ({user_data['email_id']}) in MongoDB.", flush=True)
    return {"status": "success", "message": msg, "user": user_data}


@app.get("/api/auth/employees")
def auth_list_employees():
    """Return non-sensitive registered employees for dashboard filters."""
    try:
        from mongo_client import list_registered_employees
        employees = list_registered_employees()
        return {"status": "success", "employees": employees}
    except Exception as e:
        print(f"[Auth Employees Notice] {e}", flush=True)
        return {"status": "error", "employees": []}


def sync_bom_snapshot_to_mongo(
    doc_id: str,
    *,
    role: str,
    actor_name: str,
    action_label: str,
    originator_name: Optional[str] = None,
    reviewer_name: Optional[str] = None,
    manager_name: Optional[str] = None,
    revision_no: Optional[str] = None,
    extra_metadata: Optional[Dict[str, Any]] = None,
) -> tuple:
    """Build and upsert the latest Bill of Materials snapshot into Optimes_p&id.Bill_of_material."""
    try:
        from scripts.store_bom_mongodb import build_and_store_bom_mongo

        meta_custom = dict(extra_metadata or {})
        meta_custom.update({
            "updated_by": actor_name,
            "updated_by_role": role,
            "workflow_action": action_label,
            "bom_updated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        res = build_and_store_bom_mongo(
            doc_id,
            originator_name=originator_name,
            reviewer_name=reviewer_name,
            manager_name=manager_name,
            revision_no=revision_no,
            custom_metadata=meta_custom,
        )
        if res:
            print(f"[BOM Sync] Updated Bill_of_material for '{doc_id}' by {role} '{actor_name}' ({action_label}).", flush=True)
            return True, "Latest edited BOM successfully updated in MongoDB."
        return False, "Inspection report not found; BOM snapshot skipped."
    except Exception as e:
        print(f"[BOM Sync Notice] MongoDB store error for '{doc_id}' ({role}): {e}", flush=True)
        return False, f"MongoDB notice: {str(e)}"


@app.post("/api/document/{doc_id}/submit_to_reviewer")
def submit_to_reviewer(doc_id: str, payload: Optional[WorkflowActionPayload] = None):
    """Originator saves edited BOM and submits document to Reviewer.
    PURPOSE 1: Updates Bill_of_material in Optimes_p&id whenever Save & Submit is clicked.
    PURPOSE 2: Transitions stage to 'submitted_to_reviewer' so that Reviewer can now access the PDF.
    """
    clean_id = urllib.parse.unquote(doc_id).strip()
    user_name = payload.user_name if payload and payload.user_name else "Originator"
    comments = payload.comments.strip() if payload and payload.comments and payload.comments.strip() else "Document submitted for review."
    priority = payload.priority if payload and payload.priority else None

    # PURPOSE 1: Upload/update latest edited BOM in MongoDB
    mongo_uploaded, mongo_msg = sync_bom_snapshot_to_mongo(
        clean_id,
        role="Originator",
        actor_name=user_name,
        action_label="submit_to_reviewer",
        originator_name=user_name,
        reviewer_name=payload.reviewer_name if payload else None,
        revision_no=payload.revision if payload else None,
        extra_metadata={"submitted_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
    )

    # PURPOSE 2: Update workflow stage to 'submitted_to_reviewer'
    status_file = os.path.join(DOWNLOADS_DIR, f"{clean_id}_workflow_status.json")
    data = {
        "doc_id": clean_id,
        "stage": "submitted_to_reviewer",
        "submitted_by": user_name,
        "submitted_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "comments": comments,
        "priority": priority,
        "bom_uploaded_to_mongo": mongo_uploaded
    }
    with open(status_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    # Sync to MongoDB documents & audit_logs
    try:
        rev_val = (payload.revision if payload and payload.revision else None)
        revw_val = (payload.reviewer_name if payload and payload.reviewer_name else "Jane Dylan")
        if not rev_val:
            meta_path = os.path.join(DOWNLOADS_DIR, f"{clean_id}_metadata.json")
            if os.path.exists(meta_path):
                with open(meta_path, "r", encoding="utf-8") as mf:
                    m_data = json.load(mf)
                    rev_val = m_data.get("revision_no")
                    if not payload or not payload.reviewer_name:
                        revw_val = m_data.get("reviewer_name") or revw_val

        if workflow_mongo_sync:
            workflow_mongo_sync.record_submission_to_reviewer(
                doc_id=clean_id,
                originator_name=user_name,
                reviewer_name=revw_val,
                revision=rev_val or "00",
                comments=comments,
                priority=priority
            )
    except Exception as e:
        print(f"[Submit Mongo Sync Notice] {e}", flush=True)

    return {
        "status": "success",
        "workflow": data,
        "mongo_uploaded": mongo_uploaded,
        "message": f"Document '{clean_id}' successfully submitted to Reviewer. {mongo_msg}"
    }


@app.post("/api/document/{doc_id}/withdraw_from_reviewer")
def withdraw_from_reviewer(doc_id: str, payload: Optional[WorkflowActionPayload] = None):
    """Originator withdraws document from Reviewer.
    PURPOSE: When the originator withdraws the document, the Reviewer will NO LONGER see
    or have access to the document. The workflow stage transitions to 'withdrawn' / 'draft'.
    Also records an audit log event in MongoDB 'audit_logs' and updates MongoDB 'documents'.
    """
    clean_id = urllib.parse.unquote(doc_id).strip()
    user_name = payload.user_name if payload and payload.user_name else "Dhanush"
    user_email = payload.email if payload and payload.email else "Dhanush@company.com"
    reviewer_name = payload.reviewer_name if payload and payload.reviewer_name else "Jane Dylan"
    reason = payload.reason if payload and payload.reason else "Wrong reviewer selected or need revisions"
    comments = payload.comments if payload and payload.comments else "Withdrawn from Reviewer by Originator."
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. Update local workflow status file so Reviewer is blocked
    status_file = os.path.join(DOWNLOADS_DIR, f"{clean_id}_workflow_status.json")
    data = {
        "doc_id": clean_id,
        "stage": "withdrawn",
        "status": "withdrawn",
        "withdrawn_by": user_name,
        "withdrawn_at": now_str,
        "reason": reason,
        "comments": comments
    }
    with open(status_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    # 2. Sync to MongoDB (Optimes_p&id via MONGODB in .env)
    try:
        rev_val = (payload.revision if payload and payload.revision else None)
        if not rev_val:
            meta_path = os.path.join(DOWNLOADS_DIR, f"{clean_id}_metadata.json")
            if os.path.exists(meta_path):
                with open(meta_path, "r", encoding="utf-8") as mf:
                    m_data = json.load(mf)
                    rev_val = m_data.get("revision_no")

        if workflow_mongo_sync:
            workflow_mongo_sync.record_withdrawal_from_reviewer(
                doc_id=clean_id,
                originator_name=user_name,
                reviewer_name=reviewer_name,
                revision=rev_val or "00",
                reason=reason,
                comments=comments
            )
    except Exception as e:
        print(f"[Withdraw Mongo Sync Notice] {e}", flush=True)

    return {
        "status": "success",
        "workflow": data,
        "message": f"Document '{clean_id}' successfully withdrawn from Reviewer."
    }


@app.post("/api/document/{doc_id}/mark_review_started")
def mark_review_started(doc_id: str, payload: Optional[WorkflowActionPayload] = None):
    """Mark a submitted document as opened/under review by Reviewer (Unopened -> Reviewed but Not Submitted)."""
    clean_id = urllib.parse.unquote(doc_id).strip()
    user_name = payload.user_name if payload and payload.user_name else "Vishal"
    comments = payload.comments if payload and payload.comments else "Opened in P&ID Analyser for engineering review"

    status_file = os.path.join(DOWNLOADS_DIR, f"{clean_id}_workflow_status.json")
    cur_data = {"doc_id": clean_id, "stage": "draft"}
    if os.path.exists(status_file):
        try:
            with open(status_file, "r", encoding="utf-8") as f:
                cur_data = json.load(f)
        except Exception:
            pass

    if cur_data.get("stage") == "submitted_to_reviewer":
        cur_data["stage"] = "review_started"
        cur_data["review_started_by"] = user_name
        cur_data["review_started_at"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(status_file, "w", encoding="utf-8") as f:
            json.dump(cur_data, f, indent=2)

    try:
        rev_val = payload.revision if payload and payload.revision else None
        if not rev_val:
            meta_path = os.path.join(DOWNLOADS_DIR, f"{clean_id}_metadata.json")
            if os.path.exists(meta_path):
                with open(meta_path, "r", encoding="utf-8") as mf:
                    rev_val = json.load(mf).get("revision_no")
        if workflow_mongo_sync:
            workflow_mongo_sync.record_review_started(
                doc_id=clean_id,
                reviewer_name=user_name,
                revision=rev_val or "00",
                comments=comments
            )
    except Exception as e:
        print(f"[Review Started Mongo Sync Notice] {e}", flush=True)

    return {"status": "success", "workflow": cur_data}


@app.post("/api/document/{doc_id}/send_back_to_originator")
def send_back_to_originator(doc_id: str, payload: Optional[WorkflowActionPayload] = None):
    """Reviewer sends a document back to the Originator for corrections."""
    clean_id = urllib.parse.unquote(doc_id).strip()
    user_name = payload.user_name if payload and payload.user_name else "Vishal"
    reason = payload.reason if payload and payload.reason else "Sent back to Originator for revisions"
    comments = payload.comments.strip() if payload and payload.comments and payload.comments.strip() else "Sent back to Originator by Reviewer."
    priority = payload.priority if payload and payload.priority else None
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    status_file = os.path.join(DOWNLOADS_DIR, f"{clean_id}_workflow_status.json")
    data = {
        "doc_id": clean_id,
        "stage": "sent_back",
        "status": "sent_back",
        "sent_back_by": user_name,
        "sent_back_at": now_str,
        "reason": reason,
        "comments": comments,
        "priority": priority
    }
    with open(status_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    approval_file = os.path.join(DOWNLOADS_DIR, f"{clean_id}_approval.json")
    if os.path.exists(approval_file):
        try:
            os.remove(approval_file)
        except Exception:
            pass

    try:
        rev_val = payload.revision if payload and payload.revision else None
        user_email = payload.email if payload and payload.email else None
        orig_name = None
        meta_path = os.path.join(DOWNLOADS_DIR, f"{clean_id}_metadata.json")
        if os.path.exists(meta_path):
            with open(meta_path, "r", encoding="utf-8") as mf:
                m_data = json.load(mf)
                if not rev_val:
                    rev_val = m_data.get("revision_no")
                orig_name = m_data.get("originator_name") or m_data.get("orginator_name")
        if workflow_mongo_sync:
            workflow_mongo_sync.record_send_back_to_originator(
                doc_id=clean_id,
                reviewer_name=user_name,
                originator_name=orig_name,
                revision=rev_val or "00",
                reason=reason,
                comments=comments,
                reviewer_email=user_email,
                priority=priority
            )
    except Exception as e:
        print(f"[Send Back Mongo Sync Notice] {e}", flush=True)

    bom_updated, bom_msg = sync_bom_snapshot_to_mongo(
        clean_id,
        role="Reviewer",
        actor_name=user_name,
        action_label="send_back_to_originator",
        reviewer_name=user_name,
        revision_no=payload.revision if payload else None,
        extra_metadata={"sent_back_at": now_str},
    )

    return {
        "status": "success",
        "workflow": data,
        "bom_updated": bom_updated,
        "message": f"Document '{clean_id}' sent back to Originator. {bom_msg}"
    }


@app.post("/api/document/{doc_id}/send_back_to_reviewer")
def send_back_to_reviewer(doc_id: str, payload: Optional[WorkflowActionPayload] = None):
    """Manager sends a document back to the Reviewer for further review."""
    clean_id = urllib.parse.unquote(doc_id).strip()
    user_name = payload.user_name if payload and payload.user_name else "Suganya"
    reason = payload.reason if payload and payload.reason else "Sent back to Reviewer for further review"
    comments = payload.comments.strip() if payload and payload.comments and payload.comments.strip() else "Sent back to Reviewer by Manager."
    priority = payload.priority if payload and payload.priority else None
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    status_file = os.path.join(DOWNLOADS_DIR, f"{clean_id}_workflow_status.json")
    data = {
        "doc_id": clean_id,
        "stage": "sent_back_to_reviewer",
        "status": "sent_back_to_reviewer",
        "sent_back_by": user_name,
        "sent_back_at": now_str,
        "reason": reason,
        "comments": comments,
        "priority": priority
    }
    with open(status_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    approval_file = os.path.join(DOWNLOADS_DIR, f"{clean_id}_approval.json")
    if os.path.exists(approval_file):
        try:
            os.remove(approval_file)
        except Exception:
            pass

    try:
        rev_val = payload.revision if payload and payload.revision else None
        revw_name = payload.reviewer_name if payload and payload.reviewer_name else None
        user_email = payload.email if payload and payload.email else None
        meta_path = os.path.join(DOWNLOADS_DIR, f"{clean_id}_metadata.json")
        if os.path.exists(meta_path):
            with open(meta_path, "r", encoding="utf-8") as mf:
                m_data = json.load(mf)
                if not rev_val:
                    rev_val = m_data.get("revision_no")
                if not revw_name:
                    revw_name = m_data.get("reviewer_name")
        if workflow_mongo_sync:
            workflow_mongo_sync.record_send_back_to_reviewer(
                doc_id=clean_id,
                manager_name=user_name,
                reviewer_name=revw_name,
                revision=rev_val or "00",
                reason=reason,
                comments=comments,
                manager_email=user_email,
                priority=priority
            )
    except Exception as e:
        print(f"[Send Back to Reviewer Mongo Sync Notice] {e}", flush=True)

    bom_updated, bom_msg = sync_bom_snapshot_to_mongo(
        clean_id,
        role="Manager",
        actor_name=user_name,
        action_label="send_back_to_reviewer",
        manager_name=user_name,
        reviewer_name=payload.reviewer_name if payload else None,
        revision_no=payload.revision if payload else None,
        extra_metadata={"sent_back_at": now_str},
    )

    return {
        "status": "success",
        "workflow": data,
        "bom_updated": bom_updated,
        "message": f"Document '{clean_id}' sent back to Reviewer. {bom_msg}"
    }


@app.get("/api/dashboard/manager-data")
def get_manager_dashboard_data():
    """Returns real data for the Manager Dashboard from MongoDB documents collection:
    - Recent Manager-accessible P&ID PDFs (recent_files)
    - All Manager-accessible P&ID PDFs (all_files)
    - Pending Approval (pending_approval: sent by Reviewer, not yet approved by Manager)
    - Approved (approved: approved by Manager)
    """
    all_docs = []
    if workflow_mongo_sync:
        all_docs = workflow_mongo_sync.fetch_dashboard_documents_from_mongo(role="Manager")

    recent_docs = all_docs[:6]
    pending_approval = [doc for doc in all_docs if doc.get("manager_bucket") == "pending_approval"]
    approved = [doc for doc in all_docs if doc.get("manager_bucket") == "approved"]

    return {
        "status": "success",
        "recent_files": recent_docs,
        "all_files": all_docs,
        "pending_approval": pending_approval,
        "approved": approved,
        "counts": {
            "all": len(all_docs),
            "recent": len(recent_docs),
            "pending_approval": len(pending_approval),
            "approved": len(approved)
        }
    }


@app.get("/api/dashboard/reviewer-data")
def get_reviewer_dashboard_data():
    """Returns real data for the Reviewer Dashboard from MongoDB documents collection:
    - Recently Uploaded by Originator (recent_files)
    - All Reviewer-accessible P&ID PDFs (all_files)
    - Unopened Documents (unopened_documents)
    - Reviewed but Not Submitted (reviewed_not_submitted)
    - Reviewed and Submitted (reviewed_and_submitted)
    """
    all_docs = []
    if workflow_mongo_sync:
        all_docs = workflow_mongo_sync.fetch_dashboard_documents_from_mongo(role="Reviewer")

    recent_docs = all_docs[:6]
    unopened = [doc for doc in all_docs if doc.get("reviewer_bucket") == "unopened"]
    reviewed_not_submitted = [doc for doc in all_docs if doc.get("reviewer_bucket") == "reviewed_not_submitted"]
    reviewed_and_submitted = [doc for doc in all_docs if doc.get("reviewer_bucket") == "reviewed_and_submitted"]

    return {
        "status": "success",
        "recent_files": recent_docs,
        "all_files": all_docs,
        "unopened_documents": unopened,
        "reviewed_not_submitted": reviewed_not_submitted,
        "reviewed_and_submitted": reviewed_and_submitted,
        "counts": {
            "all": len(all_docs),
            "recent": len(recent_docs),
            "unopened": len(unopened),
            "reviewed_not_submitted": len(reviewed_not_submitted),
            "reviewed_and_submitted": len(reviewed_and_submitted)
        }
    }


@app.get("/api/dashboard/originator-data")
def get_originator_dashboard_data(role: Optional[str] = Query("Originator")):
    """Returns real data for the Originator Dashboard (or forwards Reviewer/Manager structure)."""
    role_lower = role.strip().lower() if role else ""
    if role_lower == "reviewer":
        return get_reviewer_dashboard_data()
    if role_lower == "manager":
        return get_manager_dashboard_data()

    all_docs = []
    if workflow_mongo_sync:
        all_docs = workflow_mongo_sync.fetch_dashboard_documents_from_mongo(role="Originator")

    # MongoDB is optional for local review. If it is unavailable or has no
    # dashboard rows, build cards from reports and page renders on disk.
    if not all_docs:
        for local_doc in get_available_documents():
            doc_id = local_doc.get("id", "")
            if not doc_id or not local_doc.get("processed"):
                continue
            metadata = {}
            metadata_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_metadata.json")
            if os.path.isfile(metadata_path):
                try:
                    with open(metadata_path, "r", encoding="utf-8") as mf:
                        metadata = json.load(mf)
                except Exception:
                    metadata = {}
            else:
                # Uploaded source names may include a revision suffix while
                # metadata/workflow use the shorter document number.
                for candidate in glob.glob(os.path.join(DOWNLOADS_DIR, "*_metadata.json")):
                    try:
                        with open(candidate, "r", encoding="utf-8") as mf:
                            candidate_data = json.load(mf)
                        metadata_id = str(candidate_data.get("document_id") or "")
                        if metadata_id and doc_id.startswith(metadata_id):
                            metadata = candidate_data
                            break
                    except Exception:
                        continue
            workflow_id = metadata.get("document_id") or doc_id
            stage = get_doc_workflow_stage(workflow_id)
            status = "Submitted" if stage in {
                "submitted_to_reviewer", "review_started", "submitted_to_manager", "approved"
            } else "Not Submitted"
            local_doc.update({
                "title": local_doc.get("filename") or doc_id,
                "doc_id_code": f"Document ID - {workflow_id}",
                "revision": f"Revision Number - {metadata.get('revision_no', 'N/A')}",
                "raw_rev": metadata.get("revision_no", ""),
                "originator_name": metadata.get("originator_name", ""),
                "reviewer_name": metadata.get("reviewer_name", ""),
                "manager_name": metadata.get("manager_name", ""),
                "workflow_doc_id": workflow_id,
                "stage": stage,
                "status": status,
                "status_label": f"Status - {status}",
                "pages": local_doc.get("total_pages", 1),
            })
            all_docs.append(local_doc)

    recent_docs = all_docs[:6]
    not_submitted = [doc for doc in all_docs if doc.get("status") == "Not Submitted"]
    submitted = [doc for doc in all_docs if doc.get("status") == "Submitted"]

    return {
        "status": "success",
        "recent_files": recent_docs,
        "all_files": all_docs,
        "not_submitted": not_submitted,
        "submitted": submitted,
        "counts": {
            "all": len(all_docs),
            "recent": len(recent_docs),
            "not_submitted": len(not_submitted),
            "submitted": len(submitted)
        }
    }


@app.get("/api/audit-logs")
def get_audit_logs(
    role: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    pdf: Optional[str] = Query(None)
):
    """Retrieve audit timeline logs strictly from MongoDB audit_logs.
    Supports filtering by Role, User ID, Priority level, and PDF name. No preset dummy records.
    """
    try:
        if workflow_mongo_sync:
            logs = workflow_mongo_sync.fetch_audit_logs_from_mongo(
                role=role,
                user_id=user_id,
                priority=priority,
                pdf=pdf
            )
        else:
            logs = []
        return {"status": "success", "count": len(logs), "logs": logs}
    except Exception as e:
        print(f"[Audit Log Fetch Error] {e}", flush=True)
        return {"status": "error", "message": str(e), "count": 0, "logs": []}


@app.post("/api/document/{doc_id}/submit_to_manager")
def submit_to_manager(doc_id: str, payload: Optional[WorkflowActionPayload] = None):
    """Reviewer submits document to Manager.
    PURPOSE 2: Transitions stage to 'submitted_to_manager' so that Manager can now access the PDF.
    """
    clean_id = urllib.parse.unquote(doc_id).strip()
    user_name = payload.user_name if payload and payload.user_name else "Reviewer"
    comments = payload.comments.strip() if payload and payload.comments and payload.comments.strip() else "Reviewed and forwarded to Manager for final approval."
    priority = payload.priority if payload and payload.priority else None

    # Update MongoDB BOM with latest edits and reviewer metadata
    bom_updated, bom_msg = sync_bom_snapshot_to_mongo(
        clean_id,
        role="Reviewer",
        actor_name=user_name,
        action_label="submit_to_manager",
        reviewer_name=user_name,
        manager_name=payload.manager_name if payload else None,
        revision_no=payload.revision if payload else None,
        extra_metadata={"reviewed_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
    )

    status_file = os.path.join(DOWNLOADS_DIR, f"{clean_id}_workflow_status.json")
    data = {
        "doc_id": clean_id,
        "stage": "submitted_to_manager",
        "submitted_by": user_name,
        "submitted_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "comments": comments,
        "priority": priority
    }
    with open(status_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    # Sync to MongoDB documents & audit_logs
    try:
        rev_val = (payload.revision if payload and payload.revision else None)
        mgr_val = (payload.manager_name if payload and payload.manager_name else "Jessica Dorothy")
        if not rev_val:
            meta_path = os.path.join(DOWNLOADS_DIR, f"{clean_id}_metadata.json")
            if os.path.exists(meta_path):
                with open(meta_path, "r", encoding="utf-8") as mf:
                    m_data = json.load(mf)
                    rev_val = m_data.get("revision_no")
                    if not payload or not payload.manager_name:
                        mgr_val = m_data.get("manager_name") or mgr_val

        if workflow_mongo_sync:
            workflow_mongo_sync.record_submission_to_manager(
                doc_id=clean_id,
                reviewer_name=user_name,
                manager_name=mgr_val,
                revision=rev_val or "00",
                comments=comments,
                priority=priority
            )
    except Exception as e:
        print(f"[Submit to Manager Mongo Sync Notice] {e}", flush=True)

    return {
        "status": "success",
        "workflow": data,
        "bom_updated": bom_updated,
        "message": f"Document '{clean_id}' successfully submitted to Manager. {bom_msg}"
    }


@app.get("/api/document/{doc_id}/workflow_status")
def get_document_workflow_status(doc_id: str):
    """Get current workflow stage for a document."""
    status_file = os.path.join(DOWNLOADS_DIR, f"{doc_id}_workflow_status.json")
    if os.path.exists(status_file):
        try:
            with open(status_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"doc_id": doc_id, "stage": "draft"}


@app.post("/api/document/{doc_id}/approve")
def approve_document(doc_id: str, payload: Optional[ApprovalPayload] = None):
    """Approve a P&ID document (Manager only)."""
    clean_id = urllib.parse.unquote(doc_id).strip()
    approval_file = os.path.join(DOWNLOADS_DIR, f"{clean_id}_approval.json")
    status_file = os.path.join(DOWNLOADS_DIR, f"{clean_id}_workflow_status.json")
    manager_name = payload.manager_name if payload and payload.manager_name else "Jessica Dorothy"
    comments_raw = (payload.comments or payload.notes) if payload else None
    comments = comments_raw.strip() if comments_raw and comments_raw.strip() else "Approved for construction and issue."
    priority = payload.priority if payload and payload.priority else None
    if not priority and os.path.exists(status_file):
        try:
            with open(status_file, "r", encoding="utf-8") as sf:
                prev_wf = json.load(sf)
                priority = prev_wf.get("priority") or priority
        except Exception:
            pass
    approval_data = {
        "doc_id": clean_id,
        "approved": True,
        "approved_by": manager_name,
        "approved_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "comments": comments,
        "priority": priority
    }
    with open(approval_file, "w", encoding="utf-8") as f:
        json.dump(approval_data, f, indent=2)

    workflow_data = {
        "doc_id": clean_id,
        "stage": "approved",
        "approved_by": manager_name,
        "approved_at": approval_data["approved_at"],
        "comments": comments,
        "priority": priority
    }
    with open(status_file, "w", encoding="utf-8") as f:
        json.dump(workflow_data, f, indent=2)

    # Sync to MongoDB documents & audit_logs
    try:
        rev_val = None
        meta_path = os.path.join(DOWNLOADS_DIR, f"{clean_id}_metadata.json")
        if os.path.exists(meta_path):
            with open(meta_path, "r", encoding="utf-8") as mf:
                m_data = json.load(mf)
                rev_val = m_data.get("revision_no")

        if workflow_mongo_sync:
            workflow_mongo_sync.record_manager_approval(
                doc_id=clean_id,
                manager_name=manager_name,
                revision=rev_val or "00",
                comments=comments,
                priority=priority
            )
    except Exception as e:
        print(f"[Approve Mongo Sync Notice] {e}", flush=True)

    bom_updated, bom_msg = sync_bom_snapshot_to_mongo(
        clean_id,
        role="Manager",
        actor_name=manager_name,
        action_label="approve",
        manager_name=manager_name,
        extra_metadata={"approved_at": approval_data["approved_at"]},
    )

    return {"status": "success", "approval": approval_data, "workflow": workflow_data, "bom_updated": bom_updated, "message": bom_msg}


@app.get("/api/document/{doc_id}/approval")
def get_document_approval(doc_id: str):
    """Get approval state for a document."""
    approval_file = os.path.join(DOWNLOADS_DIR, f"{doc_id}_approval.json")
    if os.path.exists(approval_file):
        try:
            with open(approval_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"doc_id": doc_id, "approved": False}


@app.post("/api/upload")
async def upload_and_process(
    file: UploadFile = File(...),
    pages: str = Form("all"),
    use_yolo: bool = Form(True),
    use_vlm: bool = Form(False),
    dpi: float = Form(300.0),
    tile_size: int = Form(2500),
    max_dimension: int = Form(12000),
    force: bool = Form(False),
    originator_name: Optional[str] = Form(None),
    reviewer_name: Optional[str] = Form(None),
    manager_name: Optional[str] = Form(None),
    discipline: Optional[str] = Form(None),
    document_id: Optional[str] = Form(None),
    revision_no: Optional[str] = Form(None),
    datasheet_file: Optional[UploadFile] = File(None),
    checklist_file: Optional[UploadFile] = File(None)
):
    """Upload a new engineering drawing, execute multi-page pipeline, and return inspection report."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename required.")
        
    orig_name = file.filename
    base_id = os.path.splitext(orig_name)[0].replace(" ", "_")
    ext = os.path.splitext(orig_name)[1].lower()
    
    if ext not in [".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"]:
        raise HTTPException(status_code=400, detail=f"Unsupported format '{ext}'. Must be PDF or image.")
        
    save_path = os.path.join(SAMPLES_DIR, f"{base_id}{ext}")
    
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
        should_write = True
        if os.path.exists(save_path):
            try:
                if os.path.getsize(save_path) == len(content):
                    with open(save_path, "rb") as cur_f:
                        if cur_f.read() == content:
                            should_write = False
            except Exception:
                should_write = True
        if should_write:
            with open(save_path, "wb") as f:
                f.write(content)
        if orig_name != f"{base_id}{ext}":
            try:
                orig_path = os.path.join(SAMPLES_DIR, orig_name)
                should_write_orig = True
                if os.path.exists(orig_path):
                    if os.path.getsize(orig_path) == len(content):
                        with open(orig_path, "rb") as cur_orig:
                            if cur_orig.read() == content:
                                should_write_orig = False
                if should_write_orig:
                    with open(orig_path, "wb") as f_orig:
                        f_orig.write(content)
            except Exception:
                pass

        # Save metadata and supporting files
        meta_data = {
            "originator_name": originator_name or "John Doe (Originator)",
            "reviewer_name": reviewer_name or "Jane Doe (Reviewer)",
            "manager_name": manager_name or "Jaden Doe (Manager)",
            "discipline": discipline or "Mechanical",
            "document_id": document_id or base_id,
            "revision_no": revision_no or "REV-01",
            "uploaded_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        if datasheet_file and datasheet_file.filename:
            ds_ext = os.path.splitext(datasheet_file.filename)[1]
            ds_name = f"{base_id}_datasheet{ds_ext}"
            ds_path = os.path.join(DOWNLOADS_DIR, ds_name)
            ds_bytes = await datasheet_file.read()
            with open(ds_path, "wb") as dsf:
                dsf.write(ds_bytes)
            meta_data["datasheet_filename"] = datasheet_file.filename
            meta_data["datasheet_path"] = ds_name
        if checklist_file and checklist_file.filename:
            cl_ext = os.path.splitext(checklist_file.filename)[1]
            cl_name = f"{base_id}_checklist{cl_ext}"
            cl_path = os.path.join(DOWNLOADS_DIR, cl_name)
            cl_bytes = await checklist_file.read()
            with open(cl_path, "wb") as clf:
                clf.write(cl_bytes)
            meta_data["checklist_filename"] = checklist_file.filename
            meta_data["checklist_path"] = cl_name
        with open(os.path.join(DOWNLOADS_DIR, f"{base_id}_metadata.json"), "w", encoding="utf-8") as mf:
            json.dump(meta_data, mf, indent=2)
            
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
        print(f"[API] Uploaded file saved to {save_path}. Running pipeline (pages='{pages}', use_yolo={use_yolo}, use_vlm={use_vlm}, dpi={dpi}, tile_size={tile_size}, max_dim={max_dimension})...")
        await asyncio.to_thread(
            process_multipage_pdf,
            pdf_path=save_path,
            page_selection=pages,
            output_dir=DOWNLOADS_DIR,
            use_yolo=use_yolo,
            use_vlm=use_vlm,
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

        # Document is imported/processed by Originator: mark initial workflow stage as 'draft'
        # PURPOSE 1: BOM upload to MongoDB is deferred until Originator edits and clicks 'Submit Document To Reviewer'
        try:
            target_id = document_id or base_id
            status_file = os.path.join(DOWNLOADS_DIR, f"{target_id}_workflow_status.json")
            with open(status_file, "w", encoding="utf-8") as sf:
                json.dump({
                    "doc_id": target_id,
                    "stage": "draft",
                    "originator_name": originator_name or "Originator",
                    "reviewer_name": reviewer_name or "",
                    "manager_name": manager_name or "",
                    "revision_no": revision_no,
                    "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }, sf, indent=2)

            if workflow_mongo_sync:
                workflow_mongo_sync.record_import_event(
                    doc_id=target_id,
                    revision=revision_no or "00",
                    originator_name=originator_name or "Dhanush",
                    reviewer_name=reviewer_name or "",
                    manager_name=manager_name or "",
                    document_name=base_id,
                    comments="I have uploaded this document",
                    pages=1
                )
        except Exception as up_sync_err:
            print(f"[Upload Workflow Sync Notice] {up_sync_err}", flush=True)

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
        should_write = True
        if os.path.exists(save_path):
            try:
                if os.path.getsize(save_path) == len(content):
                    with open(save_path, "rb") as cur_f:
                        if cur_f.read() == content:
                            should_write = False
            except Exception:
                should_write = True
        if should_write:
            with open(save_path, "wb") as f:
                f.write(content)
        if orig_name != f"{base_id}{ext}":
            try:
                orig_path = os.path.join(SAMPLES_DIR, orig_name)
                should_write_orig = True
                if os.path.exists(orig_path):
                    if os.path.getsize(orig_path) == len(content):
                        with open(orig_path, "rb") as cur_orig:
                            if cur_orig.read() == content:
                                should_write_orig = False
                if should_write_orig:
                    with open(orig_path, "wb") as f_orig:
                        f_orig.write(content)
            except Exception:
                pass
            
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


# Serve frontend static assets with no-cache guarantees
@app.get("/")
@app.get("/index.html")
def serve_index():
    idx_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(idx_path):
        return FileResponse(
            idx_path,
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )
    raise HTTPException(status_code=404, detail="index.html not found")


@app.get("/assets/{file_path:path}")
def serve_assets(file_path: str):
    f_path = os.path.join(FRONTEND_DIR, "assets", file_path)
    if os.path.exists(f_path):
        mtype = "application/javascript" if f_path.endswith(".js") else ("text/css" if f_path.endswith(".css") else None)
        return FileResponse(
            f_path,
            media_type=mtype,
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )
    raise HTTPException(status_code=404, detail=f"Asset {file_path} not found")


@app.get("/favicon.ico", include_in_schema=False)
async def favicon_endpoint():
    return Response(status_code=204)


if os.path.exists(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    srv_host = os.getenv("HOST", "0.0.0.0")
    srv_port = int(os.getenv("PORT", "7500"))
    print("\n" + "="*60, flush=True)
    print("🚀 Optimus P&ID Server is live!", flush=True)
    print(f"👉 Open in browser: http://127.0.0.1:{srv_port}", flush=True)
    print("="*60 + "\n", flush=True)
    uvicorn.run(app, host=srv_host, port=srv_port)
