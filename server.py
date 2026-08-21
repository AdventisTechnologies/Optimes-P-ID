"""
CadOCR & Auto-Ballooning FAI Web Application Backend Server
FastAPI server providing REST APIs for Multi-Branch CAD Processing, OCR, YOLO GD&T,
Auto-Ballooning Inspection, AS9102 Reporting, and Static Frontend Serving.
"""

import os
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

# Pipeline modules from owncode-completed
from main import (
    process_pdf,
    run_ocr_and_ballooning_pipeline,
    download_outputs
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOADS_DIR = os.path.join(BASE_DIR, "downloads")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
os.makedirs(DOWNLOADS_DIR, exist_ok=True)
os.makedirs(FRONTEND_DIR, exist_ok=True)

app = FastAPI(
    title="Engineering Drawing FAI & Auto-Ballooning API",
    description="High-precision OCR, YOLO GD&T Detection, Multi-Branch Layers & AS9102 FAI Inspection Backend",
    version="2.1.0"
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


def get_available_documents() -> List[Dict[str, Any]]:
    """Scan workspace and downloads to list all available drawings and their processing status."""
    docs = {}
    
    # 1. Look for existing raw drawings in owncode-completed/samples, owncode-completed root, and parent pass-P1
    candidate_extensions = [".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"]
    search_dirs = [
        os.path.join(BASE_DIR, "samples"),
        BASE_DIR,
        os.path.abspath(os.path.join(BASE_DIR, ".."))
    ]
    
    for s_dir in search_dirs:
        if not os.path.exists(s_dir):
            continue
        for ext in candidate_extensions:
            for fpath in glob.glob(os.path.join(s_dir, f"*{ext}")):
                fname = os.path.basename(fpath)
                # Ignore output/generated images in root
                if fname.startswith("output_") or fname.startswith("test_"):
                    continue
                base_id = os.path.splitext(fname)[0]
                if base_id not in docs:
                    docs[base_id] = {
                        "id": base_id,
                        "filename": fname,
                        "filepath": fpath,
                        "processed": False,
                        "total_characteristics": 0,
                        "dimensions": {"width": 0, "height": 0},
                        "available_layers": []
                    }

    # 2. Check processed files in downloads/
    json_reports = glob.glob(os.path.join(DOWNLOADS_DIR, "*_inspection_report.json"))
    for j_path in json_reports:
        base_id = os.path.basename(j_path).replace("_inspection_report.json", "")
        
        try:
            with open(j_path, "r", encoding="utf-8") as f:
                report_data = json.load(f)
        except Exception:
            report_data = {}
            
        dim = report_data.get("image_dimensions", {"width": 0, "height": 0})
        total = report_data.get("total_characteristics", 0)
        drawing_file = report_data.get("drawing_file", f"{base_id}.pdf")
        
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
            ("pdf_pack", f"{base_id}_multi_branch_layers.pdf")
        ]
        for key, fname in layer_checks:
            if os.path.exists(os.path.join(DOWNLOADS_DIR, fname)):
                layers.append(key)
                
        docs[base_id] = {
            "id": base_id,
            "filename": drawing_file,
            "filepath": os.path.join(BASE_DIR, drawing_file) if os.path.exists(os.path.join(BASE_DIR, drawing_file)) else "",
            "processed": True,
            "total_characteristics": total,
            "dimensions": dim,
            "available_layers": layers
        }
        
    return list(docs.values())


@app.get("/api/health")
def health_check():
    return {
        "status": "online",
        "service": "CadOCR & Auto-Ballooning FAI Inspection Engine",
        "downloads_dir": DOWNLOADS_DIR
    }


@app.get("/api/documents")
def list_documents():
    """Return all available drawings with metadata and layer availability."""
    doc_list = get_available_documents()
    # Sort with processed first, then natural id
    doc_list.sort(key=lambda x: (not x["processed"], x["id"]))
    return {"documents": doc_list, "count": len(doc_list)}


@app.get("/api/document/{doc_id}")
def get_document_report(doc_id: str):
    """Return full inspection report JSON, characteristics array, and layer URLs."""
    json_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json")
    if not os.path.exists(json_path):
        raise HTTPException(status_code=404, detail=f"Inspection report for '{doc_id}' not found. Run pipeline first.")
    
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    # Check layer availability
    layer_map = {
        "grayscale": f"/api/layer/{doc_id}/grayscale",
        "black_and_white": f"/api/layer/{doc_id}/black_and_white",
        "branch_1_text": f"/api/layer/{doc_id}/branch_1_text",
        "branch_2_lines": f"/api/layer/{doc_id}/branch_2_lines",
        "branch_3_arrows": f"/api/layer/{doc_id}/branch_3_arrows",
        "branch_4_contours": f"/api/layer/{doc_id}/branch_4_contours",
        "ocr_annotated": f"/api/layer/{doc_id}/ocr_annotated",
        "auto_ballooned": f"/api/layer/{doc_id}/auto_ballooned",
    }
    
    available = {}
    for key, path_suffix in [
        ("grayscale", f"{doc_id}_grayscale.png"),
        ("black_and_white", f"{doc_id}_black_and_white.png"),
        ("branch_1_text", f"{doc_id}_branch_1_text.png"),
        ("branch_2_lines", f"{doc_id}_branch_2_lines.png"),
        ("branch_3_arrows", f"{doc_id}_branch_3_arrows.png"),
        ("branch_4_contours", f"{doc_id}_branch_4_contours.png"),
        ("ocr_annotated", f"{doc_id}_ocr_annotated.png"),
        ("auto_ballooned", f"{doc_id}_auto_ballooned.png"),
    ]:
        if os.path.exists(os.path.join(DOWNLOADS_DIR, path_suffix)):
            available[key] = layer_map[key]
            
    data["layer_urls"] = available
    data["doc_id"] = doc_id
    
    # Calculate summary metrics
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
def get_document_layer(doc_id: str, layer_name: str):
    """Serve specific high-resolution image layer."""
    allowed_layers = {
        "grayscale": f"{doc_id}_grayscale.png",
        "black_and_white": f"{doc_id}_black_and_white.png",
        "branch_1_text": f"{doc_id}_branch_1_text.png",
        "branch_2_lines": f"{doc_id}_branch_2_lines.png",
        "branch_3_arrows": f"{doc_id}_branch_3_arrows.png",
        "branch_4_contours": f"{doc_id}_branch_4_contours.png",
        "ocr_annotated": f"{doc_id}_ocr_annotated.png",
        "auto_ballooned": f"{doc_id}_auto_ballooned.png",
    }
    
    if layer_name not in allowed_layers:
        raise HTTPException(status_code=400, detail=f"Unknown layer '{layer_name}'. Allowed: {list(allowed_layers.keys())}")
        
    file_path = os.path.join(DOWNLOADS_DIR, allowed_layers[layer_name])
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Layer file '{allowed_layers[layer_name]}' not found.")
        
    return FileResponse(file_path, media_type="image/png")


@app.get("/api/download/{doc_id}/{file_type}")
def download_file(doc_id: str, file_type: str):
    """Download CSV, JSON, PNG, or PDF."""
    file_map = {
        "csv": (f"{doc_id}_inspection_report.csv", "text/csv"),
        "json": (f"{doc_id}_inspection_report.json", "application/json"),
        "ballooned_png": (f"{doc_id}_auto_ballooned.png", "image/png"),
        "ocr_png": (f"{doc_id}_ocr_annotated.png", "image/png"),
        "pdf": (f"{doc_id}_multi_branch_layers.pdf", "application/pdf"),
    }
    
    if file_type not in file_map:
        raise HTTPException(status_code=400, detail=f"Invalid file type '{file_type}'. Allowed: {list(file_map.keys())}")
        
    fname, mtype = file_map[file_type]
    fpath = os.path.join(DOWNLOADS_DIR, fname)
    if not os.path.exists(fpath):
        raise HTTPException(status_code=404, detail=f"File '{fname}' not found.")
        
    return FileResponse(fpath, media_type=mtype, filename=fname)


@app.post("/api/process/{doc_id}")
def process_existing_drawing(doc_id: str, use_yolo: bool = Query(True, description="Enable or disable YOLO GD&T model detection stream")):
    """Execute the full 4-Branch + optional YOLO + PaddleOCR + Ballooning pipeline on an existing file."""
    # Find matching source file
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
        
    try:
        print(f"[API] Processing drawing: {src_file} (use_yolo={use_yolo})...")
        gray, binary, branches = process_pdf(src_file)
        ocr_img, ballooned_img, characteristics, ocr_p, ball_p, json_p, csv_p = run_ocr_and_ballooning_pipeline(
            gray_img=gray,
            branches=branches,
            pdf_file=src_file,
            output_dir=DOWNLOADS_DIR,
            use_yolo=use_yolo
        )
        download_outputs(
            src_file, gray, binary, branches,
            ocr_annotated_img=ocr_img, ballooned_img=ballooned_img,
            output_dir=DOWNLOADS_DIR
        )
        return get_document_report(doc_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline processing failed: {str(e)}")


@app.post("/api/upload")
async def upload_and_process(
    file: UploadFile = File(...),
    use_yolo: bool = Form(True)
):
    """Upload a new engineering drawing, execute pipeline, and return inspection report."""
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
            
        print(f"[API] Uploaded file saved to {save_path}. Running pipeline (use_yolo={use_yolo})...")
        gray, binary, branches = process_pdf(save_path)
        ocr_img, ballooned_img, characteristics, ocr_p, ball_p, json_p, csv_p = run_ocr_and_ballooning_pipeline(
            gray_img=gray,
            branches=branches,
            pdf_file=save_path,
            output_dir=DOWNLOADS_DIR,
            use_yolo=use_yolo
        )
        download_outputs(
            save_path, gray, binary, branches,
            ocr_annotated_img=ocr_img, ballooned_img=ballooned_img,
            output_dir=DOWNLOADS_DIR
        )
        
        return get_document_report(base_id)
    except Exception as e:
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


# Serve frontend static assets
if os.path.exists(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8008, reload=False)
