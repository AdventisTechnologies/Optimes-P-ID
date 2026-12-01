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

import json
import glob
import cv2
import numpy as np
import pymupdf
from typing import List, Dict, Any, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor

# High-Performance Thread Pools for Stage 1 Pre-rendering and Stage 4 Zero-Stall Disk I/O
IO_WORKER_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="OptimesAsyncIO")
PRE_RENDER_POOL = ThreadPoolExecutor(max_workers=2, thread_name_prefix="OptimesPreRender")


def async_save_image(filepath: str, img: np.ndarray):
    """Offloads PNG disk writing to background thread pool without stalling the main pipeline thread."""
    if img is not None and filepath:
        img_copy = img.copy() if hasattr(img, "copy") else img
        return IO_WORKER_POOL.submit(cv2.imwrite, filepath, img_copy)
    return None


# ==============================================================================
# STAGE 1: Universal Ingestion, Tiled Rendering & 4-Branch Extraction Engine
# Integrated from CAD 4-Branch Layer Extraction Engine (branch-binary-tailed)
# ==============================================================================
from branch_binary_tailed import (
    clean_scanner_margins,
    clean_boundary_artifacts,
    extract_branches,
    clean_binary_drawing,
    enhance_raster_drawing,
    render_pdf_page_tiled,
    get_tiff_page_count,
    read_tiff_frame,
    process_pdf,
    export_branch_outputs,
)


from ocr_engine import OCREngine
from yolo_detector import YOLOAnnotationDetector
from deduplication import DeduplicationEngine
from engineering_parser import EngineeringParser
from ballooning_engine import BallooningEngine


class PipelineResult(tuple):
    """
    Tuple subclass ensuring backward-compatible 7-item tuple unpacking:
    (ocr_annotated_img, ballooned_img, enriched_characteristics, ocr_path, balloon_path, json_path, csv_path)
    while exposing .yolo_annotated_img, .yolo_path, .vlm_annotated_img, and .vlm_path attributes.
    """
    def __new__(cls, ocr_annotated_img, ballooned_img, enriched_characteristics, ocr_path, balloon_path, json_path, csv_path, yolo_annotated_img=None, yolo_path=None, vlm_annotated_img=None, vlm_path=None):
        return super().__new__(cls, (ocr_annotated_img, ballooned_img, enriched_characteristics, ocr_path, balloon_path, json_path, csv_path))

    def __init__(self, ocr_annotated_img, ballooned_img, enriched_characteristics, ocr_path, balloon_path, json_path, csv_path, yolo_annotated_img=None, yolo_path=None, vlm_annotated_img=None, vlm_path=None):
        self.ocr_annotated_img = ocr_annotated_img
        self.ballooned_img = ballooned_img
        self.characteristics = enriched_characteristics
        self.enriched_characteristics = enriched_characteristics
        self.ocr_path = ocr_path
        self.balloon_path = balloon_path
        self.json_path = json_path
        self.csv_path = csv_path
        self.yolo_annotated_img = yolo_annotated_img
        self.yolo_path = yolo_path
        self.vlm_annotated_img = vlm_annotated_img
        self.vlm_path = vlm_path


def parse_page_selection(page_spec: Optional[str], total_pages: int) -> List[int]:
    """
    Parses a user-defined page selection string into a sorted list of 0-based page indices.
    Supports:
      - None, "", "all", "ALL", "*" -> all pages [0, 1, ..., total_pages - 1]
      - Single page: "3" -> [2]
      - Comma separated: "1, 3, 5" -> [0, 2, 4]
      - Ranges: "1-4" -> [0, 1, 2, 3]
      - Mixed: "1, 3-5, 8" -> [0, 2, 3, 4, 7]
    """
    if total_pages <= 0:
        return []
    if not page_spec or str(page_spec).strip().lower() in ["all", "*", "none", ""]:
        return list(range(total_pages))

    selected_indices = set()
    parts = str(page_spec).replace(";", ",").split(",")
    for part in parts:
        p = part.strip()
        if not p:
            continue
        if "-" in p:
            range_tokens = p.split("-")
            if len(range_tokens) == 2:
                try:
                    start_p = int(range_tokens[0].strip())
                    end_p = int(range_tokens[1].strip())
                    if start_p > end_p:
                        start_p, end_p = end_p, start_p
                    for page_num in range(start_p, end_p + 1):
                        idx = page_num - 1
                        if 0 <= idx < total_pages:
                            selected_indices.add(idx)
                except ValueError:
                    continue
        else:
            try:
                page_num = int(p)
                idx = page_num - 1
                if 0 <= idx < total_pages:
                    selected_indices.add(idx)
            except ValueError:
                continue

    if not selected_indices:
        return [0]
    return sorted(list(selected_indices))


_GLOBAL_OCR_ENGINE = None
_GLOBAL_YOLO_DETECTOR = None
_GLOBAL_VLM_ENGINE = None


def get_ocr_engine() -> "OCREngine":
    global _GLOBAL_OCR_ENGINE
    if _GLOBAL_OCR_ENGINE is None:
        _GLOBAL_OCR_ENGINE = OCREngine()
    return _GLOBAL_OCR_ENGINE


def get_yolo_detector() -> "YOLOAnnotationDetector":
    global _GLOBAL_YOLO_DETECTOR
    if _GLOBAL_YOLO_DETECTOR is None:
        _GLOBAL_YOLO_DETECTOR = YOLOAnnotationDetector(conf_thresh=0.70)
    return _GLOBAL_YOLO_DETECTOR


def get_vlm_engine() -> Optional[Any]:
    global _GLOBAL_VLM_ENGINE
    if _GLOBAL_VLM_ENGINE is None:
        try:
            from vlm_engine import VLMEngine
            _GLOBAL_VLM_ENGINE = VLMEngine()
        except Exception as e:
            print(f"[Pipeline] Notice: VLMEngine initialization deferred: {e}")
            _GLOBAL_VLM_ENGINE = None
    return _GLOBAL_VLM_ENGINE


def run_ocr_and_ballooning_pipeline(gray_img: np.ndarray, branches: dict, pdf_file: str = "drawing.pdf",
                                    output_dir: str = "downloads", use_yolo: bool = True,
                                    use_vlm: bool = False,
                                    page_num: int = 0, start_balloon_num: int = 1,
                                    save_root_outputs: bool = True,
                                    ocr_engine: Optional["OCREngine"] = None,
                                    yolo_detector: Optional["YOLOAnnotationDetector"] = None,
                                    vlm_engine: Optional[Any] = None,
                                    is_cancelled_func: Optional[Any] = None):
    """
    Sequential Downstream Pipeline (executed strictly AFTER Branches 1 to 4):
    1. Consumes Branch 1 (Text & Symbol Layer) and Master Grayscale image.
    2. Executes:
       - Multi-Pass PaddleOCR (0° Upright + 90° CCW for vertical callouts) on Branch 1.
       - P&ID YOLO Model for Equipment & Component Symbols (Tanks, Pumps, Valves, Instruments, etc.).
       - Qwen2.5-VL Vision-Language Model cognitive inspection layer (optional).
    3. Combines detection streams and applies Strict Spatial Deduplication, Parent-Child Fusion, and NMS.
    4. Parses Engineering Semantics, GD&T, Tolerances, Fits, and Symbols.
    5. Renders OCR Annotated Image, Auto-Ballooned Drawing, YOLO Detection Visuals, and VLM Grounding Visuals.
    5. Renders OCR Annotated Image, Auto-Ballooned Drawing, and YOLO Detection Visuals.
    6. Exports AS9102-compliant Inspection Characteristic Reports (JSON & CSV).
    """
    if is_cancelled_func and is_cancelled_func():
        print(f"[Pipeline] Cancel requested before starting pipeline for page {page_num + 1}.")
        raise InterruptedError("Processing aborted by user")

    p_display = page_num + 1
    print("\n" + "=" * 70, flush=True)
    print(f" STARTING OCR & AUTO-BALLOONING PIPELINE (PAGE {p_display}, YOLO: {'ENABLED' if use_yolo else 'DISABLED'}) ...", flush=True)
    print("=" * 70, flush=True)

    # 1. P&ID YOLO Equipment & Object Detection (Tanks, Valves, Pumps, Instruments)
    if is_cancelled_func and is_cancelled_func():
        print(f"[Pipeline] Cancel requested before YOLO on page {p_display}.")
        raise InterruptedError("Processing aborted by user")

    if use_yolo:
        if yolo_detector is None:
            yolo_detector = get_yolo_detector()
        print(f" -> Running P&ID YOLO Equipment & Object Detector on Page {p_display} (Input: Original Document Image)...", flush=True)
        yolo_detections = yolo_detector.detect_annotations(original_img=gray_img)
        # Enforce strict 70% confidence threshold on all YOLO detections
        yolo_detections = [yd for yd in yolo_detections if float(yd.get("confidence", 0.0)) >= 0.70]
        for yd in yolo_detections:
            yd["page_number"] = p_display
            yd["sheet"] = p_display
        print(f"    Raw YOLO P&ID Object Detections (Tanks, Valves, Pumps, Instruments >= 70%): {len(yolo_detections)}", flush=True)
    else:
        print(" -> [INFO] P&ID YOLO Detector BYPASSED (use_yolo=False)", flush=True)
        yolo_detections = []

    if is_cancelled_func and is_cancelled_func():
        print(f"[Pipeline] Cancel requested after YOLO on page {p_display}.")
        raise InterruptedError("Processing aborted by user")

    # 2. Prepare Clean Grayscale Master Image as PRIMARY OCR Input
    # Mask out YOLO-detected object symbols (valves, pumps, instruments) from both the Grayscale canvas
    # and Branch 1 text layer so OCR text recognition is not confused by symbol geometry
    clean_gray_img = gray_img.copy()
    clean_text_layer = branches["text"].copy()
    if yolo_detections:
        for yd in yolo_detections:
            cat = yd.get("category", "")
            if cat in ["VALVE", "BALL_VALVE", "CHECK_VALVE", "CONTROL_VALVE", "RELIEF_VALVE",
                       "GATE_VALVE", "GLOBE_VALVE", "BUTTERFLY_VALVE", "MOTOR_VALVE",
                       "INSTRUMENT", "EQUIPMENT", "PUMP", "TANK", "MOTOR", "COMPONENT"]:
                bx, by, bw, bh = yd["bbox"]
                clean_gray_img[max(0, by):min(clean_gray_img.shape[0], by + bh),
                               max(0, bx):min(clean_gray_img.shape[1], bx + bw)] = 255
                clean_text_layer[max(0, by):min(clean_text_layer.shape[0], by + bh),
                                 max(0, bx):min(clean_text_layer.shape[1], bx + bw)] = 255
        branches["text"] = clean_text_layer

    # 3. Multi-Pass OCR with Grayscale Master as PRIMARY Input
    if ocr_engine is None:
        ocr_engine = get_ocr_engine()

    if is_cancelled_func and is_cancelled_func():
        print(f"[Pipeline] Cancel requested before OCR on page {p_display}.")
        raise InterruptedError("Processing aborted by user")

    print(f" -> Running Dual-Stream Multi-Pass OCR on Grayscale Master + Branch 1 Text Layer (Page {p_display})...", flush=True)
    paddle_detections = ocr_engine.run_multi_pass_ocr(
        gray_img=clean_gray_img,
        text_layer=branches["text"],
        gray_master=clean_gray_img,
        run_90_pass=True,
        pdf_file=pdf_file,
        page_num=page_num
    )
    print(f"    Raw Text & OCR Detections (Grayscale Master + Branch 1 Text + Vector Stream): {len(paddle_detections)}", flush=True)

    if is_cancelled_func and is_cancelled_func():
        print(f"[Pipeline] Cancel requested after OCR on page {p_display}.")
        raise InterruptedError("Processing aborted by user")

    # Combine active streams
    combined_raw_detections = paddle_detections + yolo_detections
    print(f"    Total Combined Raw Detections: {len(combined_raw_detections)}", flush=True)

    # 2. Strict Spatial Deduplication, Parent-Child Fusion & Engineering Parsing
    dedup_engine = DeduplicationEngine(iou_threshold=0.25, overlap_threshold=0.40, proximity_ratio=0.45)
    print(" -> Applying Spatial NMS, Zero-Duplicate Engine & Composite Callout Merger...")
    unique_characteristics = dedup_engine.deduplicate(combined_raw_detections)
    print(f"    Deduplicated Unique Inspection Characteristics: {len(unique_characteristics)}")

    # 3. Render Visual Outputs and Export Reports
    balloon_engine = BallooningEngine()
    print(" -> Generating Non-Occluding Auto-Ballooning and OCR Annotated Visuals...")
    ballooned_img, enriched_characteristics = balloon_engine.render_auto_ballooned_image(
        gray_img, unique_characteristics, start_balloon_num=start_balloon_num, page_num=p_display
    )
    ocr_annotated_img = balloon_engine.render_ocr_annotated_image(gray_img, unique_characteristics)
    print(f"    Auto-Ballooned Inspection Characteristics: {len(enriched_characteristics)}")

    # Render dedicated P&ID YOLO Annotated Image
    print(" -> Generating P&ID YOLO Detection Visual Output...")
    yolo_annotated_img = yolo_detector.render_annotated_image(gray_img, yolo_detections) if yolo_detector is not None else gray_img.copy()

    # Render dedicated P&ID VLM Cognitive Inspection Annotated Image
    vlm_annotated_img = None
    vlm_path = None
    if use_vlm:
        if vlm_engine is None:
            vlm_engine = get_vlm_engine()
        if vlm_engine is not None and vlm_engine.is_available():
            print(f" -> Running Qwen2.5-VL:7B Cognitive Inspection on Page {p_display}...", flush=True)
            vlm_annotated_img, _ = vlm_engine.process_page(gray_img, page_num=p_display)
        else:
            print(f" -> [INFO] VLM Engine requested but unavailable or Ollama offline.", flush=True)

    # Save local root outputs (only if explicitly requested)
    if save_root_outputs:
        out_root = "outputs" if os.path.isdir("outputs") else "."
        async_save_image(os.path.join(out_root, "output_ocr_annotated.png"), ocr_annotated_img)
        async_save_image(os.path.join(out_root, "output_auto_ballooned.png"), ballooned_img)
        if yolo_annotated_img is not None:
            async_save_image(os.path.join(out_root, "output_yolo_annotated.png"), yolo_annotated_img)
        if vlm_annotated_img is not None:
            async_save_image(os.path.join(out_root, "output_vlm_annotated.png"), vlm_annotated_img)

    # Save downloads outputs - Industrial Storage Policy:
    # Retain strictly the essential enterprise inspection image assets to prevent disk bloat
    # Retain strictly the 4 enterprise-required image assets to prevent disk bloat:
    # 1. Branch 1 Text Layer, 2. Master Grayscale Image, 3. OCR Annotated Image, 4. YOLO Detection Image
    os.makedirs(output_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(pdf_file))[0]
    
    b1_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_branch_1_text.png")
    gray_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_grayscale.png")
    ocr_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_ocr_annotated.png")
    yolo_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_yolo_annotated.png")
    vlm_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_vlm_annotated.png") if vlm_annotated_img is not None else None
    balloon_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_auto_ballooned.png")

    async_save_image(b1_path, branches["text"])
    async_save_image(gray_path, gray_img)
    async_save_image(ocr_path, ocr_annotated_img)
    async_save_image(balloon_path, ballooned_img)
    if yolo_annotated_img is not None:
        async_save_image(yolo_path, yolo_annotated_img)
    if vlm_annotated_img is not None:
        async_save_image(vlm_path, vlm_annotated_img)

    # Compute actual total pages if PDF or multi-page TIFF file
    total_doc_pages = 1
    if pdf_file and os.path.exists(pdf_file):
        ext_doc = os.path.splitext(pdf_file)[1].lower()
        if ext_doc == ".pdf":
            try:
                _doc_info = pymupdf.open(pdf_file)
                total_doc_pages = len(_doc_info)
                _doc_info.close()
            except Exception:
                total_doc_pages = 1
        elif ext_doc in [".tif", ".tiff"]:
            total_doc_pages = get_tiff_page_count(pdf_file)

    json_path, csv_path = None, None
    if save_root_outputs:
        json_path, csv_path = balloon_engine.export_reports(
            enriched_characteristics, pdf_file, gray_img.shape[:2],
            output_dir=output_dir, total_pages=total_doc_pages, processed_pages=[p_display]
        )

    print(f" [OK] Page {p_display} Branch 1 Text Image : {os.path.abspath(b1_path)}")
    print(f" [OK] Page {p_display} Grayscale Image      : {os.path.abspath(gray_path)}")
    print(f" [OK] Page {p_display} OCR Annotated Image   : {os.path.abspath(ocr_path)}")
    print(f" [OK] Page {p_display} YOLO Annotated Image  : {os.path.abspath(yolo_path)}")
    if vlm_path:
        print(f" [OK] Page {p_display} VLM Annotated Image   : {os.path.abspath(vlm_path)}")
    print(f" [OK] Page {p_display} Auto-Ballooned Drawing: {os.path.abspath(balloon_path)}")
    print("=" * 70 + "\n")

    return PipelineResult(
        ocr_annotated_img, ballooned_img, enriched_characteristics,
        ocr_path, balloon_path, json_path, csv_path,
        yolo_annotated_img=yolo_annotated_img, yolo_path=yolo_path,
        vlm_annotated_img=vlm_annotated_img, vlm_path=vlm_path
    )


def download_outputs(pdf_file: str, gray_img: np.ndarray, bw_img: np.ndarray, branches: dict,
                     ocr_annotated_img: np.ndarray = None, ballooned_img: np.ndarray = None,
                     yolo_annotated_img: np.ndarray = None,
                     vlm_annotated_img: np.ndarray = None,
                     output_dir: str = "downloads",
                     page_num: int = 0,
                     export_full_layers_pdf: bool = False):
    """
    Industrial Storage Policy:
    Saves ONLY essential enterprise inspection assets in downloads/:
    Saves ONLY the essential enterprise inspection assets in downloads/:
      1. Branch 1 Text Layer (branches['text'])
      2. Master Grayscale Image (gray_img)
      3. OCR Annotated Image (ocr_annotated_img)
      4. YOLO Annotated Detection Image (yolo_annotated_img)
      5. VLM Cognitive Inspection Annotated Image (vlm_annotated_img, when enabled)
    
    Eliminates redundant intermediate layers (branch 2 lines, branch 3 arrows,
    branch 4 contours, black-and-white) and prevents generating the massive ~280MB
    multi_branch_layers.pdf unless explicitly enabled via export_full_layers_pdf=True.
    """
    os.makedirs(output_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(pdf_file))[0]
    p_display = page_num + 1

    b1_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_branch_1_text.png")
    gray_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_grayscale.png")
    ocr_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_ocr_annotated.png")
    yolo_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_yolo_annotated.png")
    vlm_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_vlm_annotated.png")
    balloon_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_auto_ballooned.png")

    # Non-blocking async write fallback if files are not yet queued/created
    if not os.path.exists(b1_path) and branches and "text" in branches:
        async_save_image(b1_path, branches["text"])
    if not os.path.exists(gray_path) and gray_img is not None:
        async_save_image(gray_path, gray_img)
    if not os.path.exists(ocr_path) and ocr_annotated_img is not None:
        async_save_image(ocr_path, ocr_annotated_img)
    if not os.path.exists(yolo_path) and yolo_annotated_img is not None:
        async_save_image(yolo_path, yolo_annotated_img)
    if vlm_annotated_img is not None and not os.path.exists(vlm_path):
        async_save_image(vlm_path, vlm_annotated_img)
    if not os.path.exists(balloon_path) and ballooned_img is not None:
        async_save_image(balloon_path, ballooned_img)

    pdf_path = None
    if export_full_layers_pdf:
        # Only export massive multi-layer PDF if explicitly enabled
        pdf_path = os.path.join(output_dir, f"{base_name}_page_{p_display}_multi_branch_layers.pdf")
        enhanced_pdf = pymupdf.open()
        for img_arr in [branches["text"], gray_img, ocr_annotated_img, yolo_annotated_img]:
            if img_arr is not None:
                p = enhanced_pdf.new_page(width=img_arr.shape[1], height=img_arr.shape[0])
                _, enc = cv2.imencode(".png", img_arr)
                p.insert_image(p.rect, stream=enc.tobytes())
        enhanced_pdf.save(pdf_path)
        enhanced_pdf.close()

    return b1_path, None, None, None, gray_path, None, pdf_path


def process_multipage_pdf(
    pdf_path: str,
    page_selection: str = "all",
    output_dir: str = "downloads",
    use_yolo: bool = True,
    use_vlm: bool = False,
    target_dpi: float = 300.0,
    tile_size: int = 2500,
    max_dimension: int = 12000,
    progress_callback: Optional[Any] = None,
    is_cancelled_func: Optional[Any] = None
):
    """
    Universally executes the entire 4-Branch + OCR + YOLO + Auto-Ballooning pipeline
    across all or selected pages of a PDF document (e.g. 11-page blueprints).
    Aggregates results into multi-page layer packs and unified AS9102 inspection reports.
    """
    os.makedirs(output_dir, exist_ok=True)

    # Auto-resolve path if extension omitted or located in samples/ or parent folder
    resolved_path = None
    samples_dir = os.path.join(os.path.dirname(__file__), "samples")
    candidates = [
        pdf_path,
        pdf_path + ".jpg",
        pdf_path + ".pdf",
        pdf_path + ".png",
        pdf_path + ".jpeg",
        os.path.join(samples_dir, pdf_path),
        os.path.join(samples_dir, pdf_path + ".jpg"),
        os.path.join(samples_dir, pdf_path + ".pdf"),
        os.path.join(samples_dir, pdf_path + ".png"),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", pdf_path)),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", pdf_path + ".jpg")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", pdf_path + ".pdf")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", pdf_path + ".png")),
    ]
    for c in candidates:
        if os.path.exists(c):
            resolved_path = c
            break

    if not resolved_path:
        raise FileNotFoundError(f"Cannot find drawing file: {pdf_path}")

    ext = os.path.splitext(resolved_path)[1].lower()
    base_name = os.path.splitext(os.path.basename(resolved_path))[0]

    if ext in [".tif", ".tiff"]:
        total_pages = get_tiff_page_count(resolved_path)
        pages_to_process = parse_page_selection(page_selection, total_pages)
    elif ext in [".jpg", ".jpeg", ".png", ".bmp"]:
        total_pages = 1
        pages_to_process = [0]
    else:
        doc = pymupdf.open(resolved_path)
        total_pages = len(doc)
        doc.close()
        pages_to_process = parse_page_selection(page_selection, total_pages)

    if not pages_to_process:
        pages_to_process = [0]

    human_pages = [p + 1 for p in pages_to_process]
    print("\n" + "=" * 75)
    print(f" MULTI-PAGE BLUEPRINT PROCESSING: {os.path.basename(resolved_path)}")
    print(f" Total Document Pages : {total_pages}")
    print(f" Selected Pages ({len(pages_to_process)}) : {human_pages}")
    print(f" YOLO GD&T Stream    : {'ENABLED' if use_yolo else 'DISABLED'}")
    print(f" VLM Cognitive Layer : {'ENABLED' if use_vlm else 'DISABLED'}")
    print("=" * 75)

    all_characteristics = []
    balloon_counter = 1
    page_results = {}
    combined_pdf_path = None
    last_res = None
    last_gray = None
    last_binary = None
    last_branches = None

    # Load existing report before processing loop so subset runs never lose previously processed sheets
    base_json_path = os.path.join(output_dir, f"{base_name}_inspection_report.json")
    existing_chars = []
    existing_pages = []
    existing_page_dims = {}
    if os.path.exists(base_json_path):
        try:
            with open(base_json_path, "r", encoding="utf-8") as f_prev:
                prev_data = json.load(f_prev)
                existing_chars = prev_data.get("characteristics", [])
                existing_pages = prev_data.get("processed_pages", [])
                existing_page_dims = prev_data.get("page_dimensions", {})
        except Exception as e:
            print(f" [Notice] Could not load existing report for merging: {e}")

    # Pre-warm shared model instances so they load once for all sheets
    cached_ocr = get_ocr_engine()
    cached_yolo = get_yolo_detector() if use_yolo else None
    cached_vlm = get_vlm_engine() if use_vlm else None

    # Stage 1 Pipelined Pre-rendering: Start rendering the first sheet on CPU worker pool
    render_future = PRE_RENDER_POOL.submit(
        process_pdf,
        resolved_path,
        page_num=pages_to_process[0],
        target_dpi=target_dpi,
        tile_size=tile_size,
        max_dimension=max_dimension
    )

    for step_i, p_idx in enumerate(pages_to_process, start=1):
        if is_cancelled_func and is_cancelled_func():
            print(f"[Pipeline] Cancellation detected before processing sheet {p_idx + 1}. Halting immediately.")
            raise InterruptedError("Processing aborted by user")

        p_display = p_idx + 1
        print("\n" + "-" * 75, flush=True)
        print(f" [{step_i}/{len(pages_to_process)}] Processing Blueprint Sheet {p_display} of {total_pages} ...", flush=True)
        print("-" * 75, flush=True)

        if progress_callback:
            try:
                progress_callback(step_i, len(pages_to_process), p_display, total_pages, f"Processing Sheet {p_display} of {total_pages} (Step {step_i}/{len(pages_to_process)})...")
            except Exception:
                pass

        # Retrieve pre-rendered canvas from CPU worker
        gray, binary, branches = render_future.result()

        # Immediately pipeline pre-rendering of Page N + 1 in background while GPU is running on Page N
        if step_i < len(pages_to_process):
            next_p_idx = pages_to_process[step_i]
            render_future = PRE_RENDER_POOL.submit(
                process_pdf,
                resolved_path,
                page_num=next_p_idx,
                target_dpi=target_dpi,
                tile_size=tile_size,
                max_dimension=max_dimension
            )

        if is_cancelled_func and is_cancelled_func():
            print(f"[Pipeline] Cancellation detected after branch segmentation on sheet {p_display}. Halting immediately.")
            raise InterruptedError("Processing aborted by user")

        last_gray = gray
        last_binary = binary
        last_branches = branches

        is_first = (step_i == 1)
        if is_first:
            out_root = "outputs" if os.path.isdir("outputs") else "."
            async_save_image(os.path.join(out_root, "output_branch_1_text.png"), branches["text"])
            async_save_image(os.path.join(out_root, "output_branch_2_lines.png"), branches["lines"])
            async_save_image(os.path.join(out_root, "output_branch_3_arrows.png"), branches["arrows"])
            async_save_image(os.path.join(out_root, "output_branch_4_contours.png"), branches["contours"])
            async_save_image(os.path.join(out_root, "output_grayscale.png"), gray)
            async_save_image(os.path.join(out_root, "output_black_and_white.png"), binary)

        res = run_ocr_and_ballooning_pipeline(
            gray_img=gray,
            branches=branches,
            pdf_file=resolved_path,
            output_dir=output_dir,
            use_yolo=use_yolo,
            use_vlm=use_vlm,
            page_num=p_idx,
            start_balloon_num=balloon_counter,
            save_root_outputs=False,
            ocr_engine=cached_ocr,
            yolo_detector=cached_yolo,
            vlm_engine=cached_vlm,
            is_cancelled_func=is_cancelled_func
        )
        last_res = res
        ocr_img, ballooned_img, characteristics, ocr_p, ball_p, _, _ = res

        download_outputs(
            resolved_path, gray, binary, branches,
            ocr_annotated_img=ocr_img, ballooned_img=ballooned_img,
            yolo_annotated_img=getattr(res, "yolo_annotated_img", None),
            vlm_annotated_img=getattr(res, "vlm_annotated_img", None),
            output_dir=output_dir,
            page_num=p_idx
        )

        all_characteristics.extend(characteristics)
        balloon_counter += len(characteristics)
        page_results[p_display] = {
            "dimensions": {"width": gray.shape[1], "height": gray.shape[0]},
            "characteristics_count": len(characteristics)
        }

    # Aggregate reports across all processed pages, seamlessly merging with existing sheets
    first_p = human_pages[0]
    first_dims = (page_results[first_p]["dimensions"]["height"], page_results[first_p]["dimensions"]["width"])

    merged_set = set(human_pages)
    for pp in existing_pages:
        merged_set.add(pp)
    final_processed_pages = sorted(list(merged_set))

    # Keep characteristics from existing sheets that were not re-processed in this batch
    final_chars = [c for c in existing_chars if c.get("page_number", 1) not in human_pages]
    final_chars.extend(all_characteristics)
    final_chars.sort(key=lambda x: (x.get("page_number", 1), x.get("balloon_number", 0)))

    # Build per-page dimensions dictionary
    page_dimensions_map = dict(existing_page_dims)
    for k, v in page_results.items():
        page_dimensions_map[str(k)] = v["dimensions"]

    balloon_engine = BallooningEngine()
    json_path, csv_path = balloon_engine.export_reports(
        characteristics=final_chars,
        drawing_name=resolved_path,
        image_dims=first_dims,
        output_dir=output_dir,
        total_pages=total_pages,
        processed_pages=final_processed_pages,
        page_dimensions=page_dimensions_map
    )

    print("\n" + "=" * 75)
    print(" ALL SELECTED PAGES PROCESSED SUCCESSFULLY!")
    print(f" Total Characteristics Ballooned : {len(all_characteristics)}")
    if combined_pdf_path:
        print(f" Multi-Page Ballooned PDF        : {os.path.abspath(combined_pdf_path)}")
    print(f" Aggregated FAI JSON Report      : {os.path.abspath(json_path)}")
    print(f" Aggregated FAI CSV Table        : {os.path.abspath(csv_path)}")
    print("=" * 75 + "\n")

    if progress_callback:
        try:
            progress_callback(len(pages_to_process), len(pages_to_process), total_pages, total_pages, "All sheets processed successfully!")
        except Exception:
            pass

    return {
        "all_characteristics": all_characteristics,
        "page_results": page_results,
        "json_path": json_path,
        "csv_path": csv_path,
        "combined_pdf_path": combined_pdf_path,
        "total_pages": total_pages,
        "processed_pages": human_pages,
        "last_res": last_res,
        "last_gray": last_gray,
        "last_binary": last_binary,
        "last_branches": last_branches
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="CadOCR & Multi-Page Auto-Ballooning FAI Pipeline")
    parser.add_argument("drawing", nargs="?", default=None, help="Path to engineering blueprint (.pdf, .png, .jpg)")
    parser.add_argument("--pages", "-p", default="all", help="Pages to process (e.g. 'all', '1,2,5', '1-3')")
    parser.add_argument("--no-yolo", action="store_true", help="Disable CAD YOLO GD&T model detection stream")
    parser.add_argument("--vlm", action="store_true", help="Enable Qwen2.5-VL Vision-Language Model cognitive instrument inspection layer")
    parser.add_argument("--output-dir", "-o", default="downloads", help="Output directory for generated inspection assets")
    parser.add_argument("--dpi", type=float, default=300.0, help="Target rendering DPI for vector CAD drawings (default: 300.0)")
    parser.add_argument("--tile-size", type=int, default=2500, help="Tile size in pixels for massive canvas rendering (default: 2500)")
    parser.add_argument("--max-dimension", type=int, default=12000, help="Adaptive ceiling for maximum canvas dimension (default: 12000)")
    parser.add_argument("--gui", action="store_true", help="Launch interactive layer preview viewer after execution")

    args = parser.parse_args()

    drawing_file = args.drawing
    if not drawing_file:
        pdf_candidates = [
            f for f in os.listdir(".")
            if f.lower().endswith(".pdf") and not f.startswith("output")
        ]
        drawing_file = pdf_candidates[0] if pdf_candidates else "drawing.pdf"

    if not os.path.exists(drawing_file) and not os.path.exists(os.path.join("samples", drawing_file)):
        print(f" [ERROR] Blueprint file not found: {drawing_file}")
        sys.exit(1)

    result_dict = process_multipage_pdf(
        pdf_path=drawing_file,
        page_selection=args.pages,
        output_dir=args.output_dir,
        use_yolo=not args.no_yolo,
        use_vlm=args.vlm,
        target_dpi=args.dpi,
        tile_size=args.tile_size,
        max_dimension=args.max_dimension
    )

    if args.gui:
        show_gui = True
        last_res = result_dict.get("last_res")
        last_gray = result_dict.get("last_gray")
        last_binary = result_dict.get("last_binary")
        last_branches = result_dict.get("last_branches")

        if last_res and last_branches is not None:
            ocr_img, ballooned_img = last_res.ocr_annotated_img, last_res.ballooned_img
            display_h = 850
            display_w = int(last_binary.shape[1] * display_h / last_binary.shape[0])

            view_cache = {
                "1": cv2.resize(last_branches["text"], (display_w, display_h), interpolation=cv2.INTER_AREA),
                "2": cv2.resize(last_branches["lines"], (display_w, display_h), interpolation=cv2.INTER_AREA),
                "3": cv2.resize(last_branches["arrows"], (display_w, display_h), interpolation=cv2.INTER_AREA),
                "4": cv2.resize(last_branches["contours"], (display_w, display_h), interpolation=cv2.INTER_AREA),
                "g": cv2.resize(last_gray, (display_w, display_h), interpolation=cv2.INTER_AREA),
                "b": cv2.resize(last_binary, (display_w, display_h), interpolation=cv2.INTER_AREA),
                "o": cv2.resize(ocr_img, (display_w, display_h), interpolation=cv2.INTER_AREA),
                "a": cv2.resize(ballooned_img, (display_w, display_h), interpolation=cv2.INTER_AREA),
            }

            titles = {
                "1": "Branch 1: Text & Symbols Layer (Anti-Aliased)",
                "2": "Branch 2: Linear Geometry & Grid Lines Layer",
                "3": "Branch 3: Arrowhead & Pointer Layer",
                "4": "Branch 4: Part Body & Hatching Contours Layer",
                "g": "Master Grayscale Drawing",
                "b": "Master Black & White Binarized Drawing",
                "o": "OCR Annotated Inspection Layer (Categories & Badges)",
                "a": "Auto-Ballooned Inspection Drawing (Sequential Balloons ①, ②...)",
            }

            if getattr(last_res, "vlm_annotated_img", None) is not None:
                view_cache["v"] = cv2.resize(last_res.vlm_annotated_img, (display_w, display_h), interpolation=cv2.INTER_AREA)
                titles["v"] = "Qwen2.5-VL Cognitive Inspection Layer (Valves, Instruments, Motors, Pipes)"

            window_name = "Multi-Branch & Auto-Ballooning Viewer (Keys: 1-4, G=Gray, B=B&W, O=OCR, A=Balloon, V=VLM)"
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(window_name, display_w, display_h)
            cv2.imshow(window_name, view_cache["a"])

            print("Interactive Multi-Branch & Inspection Controls:")
            print(" - Press '1'       : View Branch 1 (Text & Symbol Layer)")
            print(" - Press '2'       : View Branch 2 (Linear Geometry & Grid Lines)")
            print(" - Press '3'       : View Branch 3 (Arrowhead & Pointer Layer)")
            print(" - Press '4'       : View Branch 4 (Part Body & Hatching Contours)")
            print(" - Press 'G'       : View Full Master Grayscale Drawing")
            print(" - Press 'B'       : View Full Master Black & White Drawing")
            print(" - Press 'O'       : View OCR Annotated Layer")
            print(" - Press 'A'       : View Auto-Ballooned Inspection Drawing")
            if "v" in view_cache:
                print(" - Press 'V'       : View Qwen2.5-VL Cognitive Inspection Layer")
            print(" - Press 'Q' / ESC : Close preview and finish.\n")

            while True:
                key = cv2.waitKey(0) & 0xFF
                key_char = chr(key).lower() if 0 <= key <= 255 else ""
                if key_char in view_cache:
                    cv2.imshow(window_name, view_cache[key_char])
                    print(f"Viewing: {titles[key_char]}")
                elif key == 27 or key_char == "q":
                    break
            cv2.destroyAllWindows()
    else:
        print("[SUCCESS] All branches, OCR layers, Auto-Ballooned drawings, and FAI reports exported successfully to downloads/.")