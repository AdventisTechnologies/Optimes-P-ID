import os
import sys
import torch
import glob
import cv2
import numpy as np
import pymupdf


def clean_scanner_margins(img: np.ndarray) -> np.ndarray:
    """
    Intelligently detects and cleans dark scanner margin bands / book spine gutters
    along page borders without clipping any drawing content.
    """
    cleaned = img.copy()
    h, w = cleaned.shape

    # 1. Left Gutter Margin Check (up to 8% width)
    mw = int(w * 0.08)
    if mw > 0:
        mask = (cleaned[:, :mw] < 200).astype(np.uint8) * 255
        n, _, stats, _ = cv2.connectedComponentsWithStats(mask)
        for i in range(1, n):
            x, y, cw, ch, area = stats[i]
            if ch > h * 0.25:
                cleaned[:, :x + cw + 4] = 255

    # 2. Right Gutter Margin Check (up to 8% width)
    if mw > 0:
        mask = (cleaned[:, w - mw:] < 200).astype(np.uint8) * 255
        n, _, stats, _ = cv2.connectedComponentsWithStats(mask)
        for i in range(1, n):
            x, y, cw, ch, area = stats[i]
            if ch > h * 0.25:
                cleaned[:, w - mw + x - 4:] = 255

    # 3. Top Gutter Margin Check (up to 5% height)
    mh = int(h * 0.05)
    if mh > 0:
        mask = (cleaned[:mh, :] < 200).astype(np.uint8) * 255
        n, _, stats, _ = cv2.connectedComponentsWithStats(mask)
        for i in range(1, n):
            x, y, cw, ch, area = stats[i]
            if cw > w * 0.25:
                cleaned[:y + ch + 4, :] = 255

    # 4. Bottom Gutter Margin Check (up to 5% height)
    if mh > 0:
        mask = (cleaned[h - mh:, :] < 200).astype(np.uint8) * 255
        n, _, stats, _ = cv2.connectedComponentsWithStats(mask)
        for i in range(1, n):
            x, y, cw, ch, area = stats[i]
            if cw > w * 0.25:
                cleaned[h - mh + y - 4:, :] = 255

    return cleaned


def clean_boundary_artifacts(bw_img: np.ndarray) -> np.ndarray:
    """
    Removes thin stray scanner bed lines located strictly within
    the outer 1.5% margin of the document while preserving central content.
    """
    h, w = bw_img.shape
    cleaned = bw_img.copy()

    margin_w = int(w * 0.015)
    margin_h = int(h * 0.015)

    ink_mask = (cleaned == 0).astype(np.uint8) * 255
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(ink_mask, connectivity=8)

    for i in range(1, num_labels):
        x, y, cw, ch, area = stats[i]
        # Only eliminate components strictly confined inside the perimeter margin
        if (x + cw <= margin_w) or (x >= w - margin_w) or (y + ch <= margin_h) or (y >= h - margin_h):
            cleaned[y:y+ch, x:x+cw][labels[y:y+ch, x:x+cw] == i] = 255

    return cleaned


def extract_branches(gray_img: np.ndarray, binary_img: np.ndarray) -> dict:
    """
    Semantics-Aware Multi-Branch Extraction Pipeline for Engineering Drawings:
    Decomposes the drawing into four distinct, non-destructive semantic layers:
      - Branch 1: Text & Symbol Layer (Anti-aliased numbers, letters, Ø, ±, R, °, notes, GD&T)
      - Branch 2: Linear Geometry & Grid Lines Layer (Borders, table grids, dimension & witness lines)
      - Branch 3: Arrowhead & Pointer Layer (Dimension arrowheads, leader pointers, datum markers)
      - Branch 4: Part Body & Contours Layer (Unbroken physical part silhouette, steps, grooves, hatching)
    """
    h, w = gray_img.shape
    ink_bin = (binary_img == 0).astype(np.uint8) * 255

    # -------------------------------------------------------------------------
    # 1. Branch 1: Text & Symbol Layer Extraction (Topological & Anti-Aliased)
    # -------------------------------------------------------------------------
    num_labels_raw, labels_raw, stats_raw, _ = cv2.connectedComponentsWithStats(ink_bin, connectivity=8)
    text_mask = np.zeros_like(ink_bin)

    for i in range(1, num_labels_raw):
        x, y, cw, ch, area = stats_raw[i]
        aspect_ratio = cw / max(ch, 1)

        # Standard text, rotated text, small symbols, decimal points
        if (6 <= ch <= 120 and cw <= 180 and 0.08 <= aspect_ratio <= 8.0 and area >= 8):
            text_mask[y:y+ch, x:x+cw][labels_raw[y:y+ch, x:x+cw] == i] = 255
        elif (6 <= cw <= 120 and ch <= 180 and 0.08 <= aspect_ratio <= 8.0 and area >= 8):
            text_mask[y:y+ch, x:x+cw][labels_raw[y:y+ch, x:x+cw] == i] = 255
        elif (area < 90 and ch <= 26 and cw <= 26):  # punctuation, dots, accents
            text_mask[y:y+ch, x:x+cw][labels_raw[y:y+ch, x:x+cw] == i] = 255

    # Text Branch: Untouched anti-aliased grayscale text on clean white canvas
    branch_text = np.full_like(gray_img, 255)
    branch_text[text_mask > 0] = gray_img[text_mask > 0]

    # Dilated text protection mask (to prevent text erosion in line analysis)
    text_mask_dilated = cv2.dilate(text_mask, np.ones((7, 7), np.uint8))
    non_text_ink = cv2.bitwise_and(ink_bin, cv2.bitwise_not(text_mask_dilated))

    # -------------------------------------------------------------------------
    # 2. Linear Core Extraction & Straight Line Morphology
    # -------------------------------------------------------------------------
    h_klen = max(25, int(w * 0.012))
    v_klen = max(25, int(h * 0.012))
    diag_klen = max(25, int(min(w, h) * 0.012))

    h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (h_klen, 1))
    v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, v_klen))
    diag1_kernel = np.eye(diag_klen, dtype=np.uint8)
    diag2_kernel = np.fliplr(diag1_kernel)

    h_lines = cv2.morphologyEx(non_text_ink, cv2.MORPH_OPEN, h_kernel)
    v_lines = cv2.morphologyEx(non_text_ink, cv2.MORPH_OPEN, v_kernel)
    d1_lines = cv2.morphologyEx(non_text_ink, cv2.MORPH_OPEN, diag1_kernel)
    d2_lines = cv2.morphologyEx(non_text_ink, cv2.MORPH_OPEN, diag2_kernel)

    all_linear_cores = h_lines | v_lines | d1_lines | d2_lines

    # -------------------------------------------------------------------------
    # 3. Branch 3: Line-Endpoint Anchored Arrowhead & Pointer Extraction
    # -------------------------------------------------------------------------
    # Detach line cores to isolate terminal arrowhead features from long shafts
    detached_ink = cv2.bitwise_and(non_text_ink, cv2.bitwise_not(all_linear_cores))
    line_endpoints = cv2.dilate(all_linear_cores, np.ones((9, 9), np.uint8))

    arrows_mask = np.zeros_like(ink_bin)
    n_det, labels_det, stats_det, _ = cv2.connectedComponentsWithStats(detached_ink, connectivity=8)

    for i in range(1, n_det):
        x, y, cw, ch, area = stats_det[i]
        sub_labels = labels_det[y:y+ch, x:x+cw]
        sub_comp = (sub_labels == i)
        sub_endpoints = line_endpoints[y:y+ch, x:x+cw]

        touches_line = np.any(sub_comp & (sub_endpoints > 0))
        solidity = area / max(cw * ch, 1)

        # Arrowhead criteria: compact area, triangular/chevron solidity, anchored to line endpoint
        if touches_line and (cw <= 75 and ch <= 75 and max(cw, ch) >= 4) and (10 <= area <= 1400) and (solidity >= 0.20):
            arrows_mask[y:y+ch, x:x+cw][sub_comp] = 255

    # Reconstruct full arrowhead footprint from raw non-text ink (recover base pixels sliced by line core)
    arrow_zone_tight = cv2.dilate(arrows_mask, np.ones((3, 3), np.uint8))
    arrows_mask = cv2.bitwise_and(non_text_ink, arrow_zone_tight)

    # Arrowhead Branch: Clean grayscale arrowheads on pure white canvas
    branch_arrows = np.full_like(gray_img, 255)
    branch_arrows[arrows_mask > 0] = gray_img[arrows_mask > 0]

    # -------------------------------------------------------------------------
    # 4. Branch 2: Linear Geometry & Grid Lines Extraction (Semantics-Aware)
    # -------------------------------------------------------------------------
    grid_lines_mask = np.zeros_like(ink_bin)

    # A. Sheet Border Frames (Outer margins)
    sheet_border_mask = np.zeros_like(ink_bin)
    sheet_border_mask[:int(h * 0.04), :] = 255
    sheet_border_mask[int(h * 0.96):, :] = 255
    sheet_border_mask[:, :int(w * 0.04)] = 255
    sheet_border_mask[:, int(w * 0.96):] = 255
    grid_lines_mask |= (non_text_ink & sheet_border_mask)

    # B. Table Blocks & Notes Zones (Revision block, Notes, Title block)
    table_zone = np.zeros_like(ink_bin)
    table_zone[:, int(w * 0.58):] = 255
    table_zone[int(h * 0.68):, int(w * 0.40):] = 255

    grid_lines_mask |= cv2.morphologyEx(non_text_ink & table_zone, cv2.MORPH_OPEN, h_kernel)
    grid_lines_mask |= cv2.morphologyEx(non_text_ink & table_zone, cv2.MORPH_OPEN, v_kernel)

    # C. Arrowhead-Anchored Dimension Lines & Witness Extension Lines
    arrow_zone = cv2.dilate(arrows_mask, np.ones((9, 9), np.uint8))
    dim_lines_mask = np.zeros_like(ink_bin)

    # Extract Horizontal dimension lines touching arrows
    n_h, l_h, s_h, _ = cv2.connectedComponentsWithStats(h_lines, connectivity=8)
    for i in range(1, n_h):
        x, y, cw, ch, area = s_h[i]
        sub_comp = (l_h[y:y+ch, x:x+cw] == i)
        if np.any(sub_comp & (arrow_zone[y:y+ch, x:x+cw] > 0)):
            dim_lines_mask[y:y+ch, x:x+cw][sub_comp] = 255

    # Extract Vertical dimension lines touching arrows
    n_v, l_v, s_v, _ = cv2.connectedComponentsWithStats(v_lines, connectivity=8)
    for i in range(1, n_v):
        x, y, cw, ch, area = s_v[i]
        sub_comp = (l_v[y:y+ch, x:x+cw] == i)
        if np.any(sub_comp & (arrow_zone[y:y+ch, x:x+cw] > 0)):
            dim_lines_mask[y:y+ch, x:x+cw][sub_comp] = 255

    # Extract Diagonal dimension/leader lines touching arrows
    n_d1, l_d1, s_d1, _ = cv2.connectedComponentsWithStats(d1_lines, connectivity=8)
    for i in range(1, n_d1):
        x, y, cw, ch, area = s_d1[i]
        sub_comp = (l_d1[y:y+ch, x:x+cw] == i)
        if np.any(sub_comp & (arrow_zone[y:y+ch, x:x+cw] > 0)):
            dim_lines_mask[y:y+ch, x:x+cw][sub_comp] = 255

    n_d2, l_d2, s_d2, _ = cv2.connectedComponentsWithStats(d2_lines, connectivity=8)
    for i in range(1, n_d2):
        x, y, cw, ch, area = s_d2[i]
        sub_comp = (l_d2[y:y+ch, x:x+cw] == i)
        if np.any(sub_comp & (arrow_zone[y:y+ch, x:x+cw] > 0)):
            dim_lines_mask[y:y+ch, x:x+cw][sub_comp] = 255

    # Extract Witness / Extension lines touching dimension lines near arrowheads
    dim_zone = cv2.dilate(dim_lines_mask, np.ones((7, 7), np.uint8))
    for i in range(1, n_h):
        x, y, cw, ch, area = s_h[i]
        sub_comp = (l_h[y:y+ch, x:x+cw] == i)
        if np.any(sub_comp & (dim_zone[y:y+ch, x:x+cw] > 0)) and not np.any(sub_comp & (dim_lines_mask[y:y+ch, x:x+cw] > 0)):
            if np.any(sub_comp & (arrow_zone[y:y+ch, x:x+cw] > 0)):
                dim_lines_mask[y:y+ch, x:x+cw][sub_comp] = 255

    for i in range(1, n_v):
        x, y, cw, ch, area = s_v[i]
        sub_comp = (l_v[y:y+ch, x:x+cw] == i)
        if np.any(sub_comp & (dim_zone[y:y+ch, x:x+cw] > 0)) and not np.any(sub_comp & (dim_lines_mask[y:y+ch, x:x+cw] > 0)):
            if np.any(sub_comp & (arrow_zone[y:y+ch, x:x+cw] > 0)):
                dim_lines_mask[y:y+ch, x:x+cw][sub_comp] = 255

    lines_mask = grid_lines_mask | dim_lines_mask
    branch_lines = np.full_like(gray_img, 255)
    branch_lines[lines_mask > 0] = gray_img[lines_mask > 0]

    # -------------------------------------------------------------------------
    # 5. Branch 4: Part Body & Hatching Contour Extraction (Purified)
    # -------------------------------------------------------------------------
    # Contours = Raw Drawing Ink - (Borders + Tables + Dimension Lines + Arrowheads + Text)
    contours_mask = cv2.bitwise_and(ink_bin, cv2.bitwise_not(lines_mask | arrows_mask | text_mask))

    branch_contours = np.full_like(gray_img, 255)
    branch_contours[contours_mask > 0] = gray_img[contours_mask > 0]

    return {
        "text": branch_text,
        "lines": branch_lines,
        "arrows": branch_arrows,
        "contours": branch_contours,
        "text_mask": text_mask,
        "lines_mask": lines_mask,
        "arrows_mask": arrows_mask,
        "contours_mask": contours_mask,
    }


def enhance_raster_drawing(raw_img: np.ndarray):
    """
    Advanced enhancement pipeline for scanned & raster engineering drawings.
    """
    if len(raw_img.shape) == 3:
        gray_raw = cv2.cvtColor(raw_img, cv2.COLOR_BGR2GRAY)
    else:
        gray_raw = raw_img.copy()

    h, w = gray_raw.shape

    # 1. Super-resolution upscale for high-DPI master output
    max_dim = max(h, w)
    if max_dim < 3000:
        scale_factor = min(6.0, 3600.0 / max_dim)
        high_res = cv2.resize(gray_raw, (0, 0), fx=scale_factor, fy=scale_factor, interpolation=cv2.INTER_LANCZOS4)
    else:
        high_res = gray_raw.copy()

    # 2. Scanner margin border removal
    cleaned = clean_scanner_margins(high_res)

    # 3. Bilateral filter to remove JPEG blockiness without blurring sharp stroke edges
    denoised = cv2.bilateralFilter(cleaned, d=5, sigmaColor=22, sigmaSpace=22)

    # 4. Dual-scale unsharp masking for minute text, decimals, and thin dimension lines
    blur_fine = cv2.GaussianBlur(denoised, (0, 0), sigmaX=0.6)
    sharp = cv2.addWeighted(denoised, 1.45, blur_fine, -0.45, 0)

    # 5. Dynamic contrast stretch with ink protection
    ink_pixels = sharp[sharp < 210]
    black_pt = float(np.percentile(ink_pixels, 2)) if len(ink_pixels) > 0 else 0.0
    white_pt = float(np.percentile(sharp, 96))
    if white_pt <= black_pt + 10:
        white_pt = 255.0
        black_pt = 0.0

    stretched = np.clip((sharp.astype(np.float32) - black_pt) / (white_pt - black_pt) * 255.0, 0, 255.0).astype(np.uint8)

    # 6. Grayscale ink depth boost (rich solid lines on pure paper)
    ink = 255.0 - stretched.astype(np.float32)
    boosted_ink = 255.0 * np.power(np.clip(ink / 240.0, 0, 1.0), 0.78)
    final_gray = (255.0 - np.clip(boosted_ink, 0, 255.0)).astype(np.uint8)

    # 7. Multi-scale Hybrid Binarization for Minute Text Visibility
    otsu_val, _ = cv2.threshold(stretched, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    thresh_base = max(int(otsu_val), 180)
    _, bw_base = cv2.threshold(stretched, thresh_base, 255, cv2.THRESH_BINARY)

    win_size = 27
    mean = cv2.boxFilter(stretched.astype(np.float32), -1, (win_size, win_size))
    sq_mean = cv2.boxFilter(stretched.astype(np.float32) ** 2, -1, (win_size, win_size))
    variance = np.maximum(sq_mean - mean ** 2, 0)
    std = np.sqrt(variance)

    k = 0.12
    sauvola_t = mean * (1.0 + k * (std / 128.0 - 1.0))
    bw_sauvola = np.where(stretched < sauvola_t, 0, 255).astype(np.uint8)

    grad = cv2.morphologyEx(stretched, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    stroke_mask = (grad > 32) & (stretched < 225)

    active_detail_regions = std > 6.5
    final_binary = np.full_like(bw_base, 255)
    final_binary[(bw_base == 0)] = 0
    final_binary[active_detail_regions & (bw_sauvola == 0)] = 0
    final_binary[stroke_mask] = 0

    # 8. Boundary artifact cleaning
    final_binary = clean_boundary_artifacts(final_binary)

    # 9. Multi-Branch Semantic Extraction
    branches = extract_branches(final_gray, final_binary)

    return final_gray, final_binary, branches


def process_pdf(pdf_path: str, page_num: int = 0):
    """
    Universally process ANY PDF document (Vector CAD, Scanned Drawings, Standard Docs)
    into high-resolution Grayscale, Black & White, and Multi-Branch semantic layers.
    """
    # Auto-resolve path if extension omitted or located in samples/ or parent pass folder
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
    pdf_path = resolved_path

    # If input is a direct image file (.jpg, .jpeg, .png, .bmp, .tiff)
    ext = os.path.splitext(pdf_path)[1].lower()
    if ext in [".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"]:
        raster_img = cv2.imread(pdf_path, cv2.IMREAD_COLOR)
        if raster_img is None:
            raise ValueError(f"Failed to read image file: {pdf_path}")
        return enhance_raster_drawing(raster_img)

    doc = pymupdf.open(pdf_path)
    if len(doc) == 0:
        raise ValueError(f"PDF document is empty: {pdf_path}")

    page = doc.load_page(page_num)
    rect = page.rect

    drawings = page.get_drawings()
    images = page.get_images()
    has_vectors = len(drawings) > 0

    # ----------------------------------------------------------------------
    # Path A: Scanned Raster Document Container
    # ----------------------------------------------------------------------
    if not has_vectors and len(images) > 0:
        best_img = None
        max_pixels = 0
        for img_info in images:
            xref = img_info[0]
            base_img = doc.extract_image(xref)
            pixels = base_img["width"] * base_img["height"]
            if pixels > max_pixels:
                max_pixels = pixels
                raw_bytes = np.frombuffer(base_img["image"], dtype=np.uint8)
                best_img = cv2.imdecode(raw_bytes, cv2.IMREAD_COLOR)

        if best_img is not None:
            return enhance_raster_drawing(best_img)

    # ----------------------------------------------------------------------
    # Path B: Vector CAD PDF or Mixed Content
    # ----------------------------------------------------------------------
    long_edge = max(rect.width, rect.height)
    if long_edge <= 0:
        long_edge = 792.0

    target_dimension = 3600.0
    scale = float(np.clip(target_dimension / long_edge, 0.25, 5.0))
    matrix = pymupdf.Matrix(scale, scale)

    if has_vectors:
        pymupdf.TOOLS.set_graphics_min_line_width(max(1.0, 1.5 * scale))
    else:
        pymupdf.TOOLS.set_graphics_min_line_width(0.0)

    pix = page.get_pixmap(matrix=matrix, alpha=False)
    image = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
    if pix.n == 3:
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
    elif pix.n == 4:
        image = cv2.cvtColor(image, cv2.COLOR_RGBA2BGR)

    if has_vectors:
        # Vector CAD: multi-layer ink boost for light CAD layers
        raw_ink = 255.0 - np.min(image, axis=2).astype(np.float32)
        boosted_ink = 255.0 * np.power(raw_ink / 255.0, 0.45)
        gray = (255.0 - np.clip(boosted_ink, 0, 255.0)).astype(np.uint8)
        _, binary = cv2.threshold(gray, 210, 255, cv2.THRESH_BINARY)
        branches = extract_branches(gray, binary)
        return gray, binary, branches
    else:
        return enhance_raster_drawing(image)


from ocr_engine import OCREngine
from yolo_detector import YOLOAnnotationDetector
from deduplication import DeduplicationEngine
from engineering_parser import EngineeringParser
from ballooning_engine import BallooningEngine


def run_ocr_and_ballooning_pipeline(gray_img: np.ndarray, branches: dict, pdf_file: str = "drawing.pdf", output_dir: str = "downloads", use_yolo: bool = True):
    """
    Sequential Downstream Pipeline (executed strictly AFTER Branches 1 to 4):
    1. Consumes Branch 1 (Text & Symbol Layer) and Master Grayscale image.
    2. Executes:
       - Multi-Pass PaddleOCR (0° Upright + 90° CCW for vertical callouts) on Branch 1.
       - CAD YOLO Model for Engineering Annotations & GD&T Symbols on Branch 1 (optional, based on use_yolo parameter).
    3. Combines detection streams and applies Strict Spatial Deduplication, Parent-Child Fusion, and NMS.
    4. Parses Engineering Semantics, GD&T, Tolerances, Fits, and Symbols.
    5. Renders OCR Annotated Image (color-coded badges) and Auto-Ballooned Drawing (①, ②, ③...).
    6. Exports AS9102-compliant Inspection Characteristic Reports (JSON & CSV).
    """
    print("\n" + "=" * 70)
    print(f" STARTING OCR & AUTO-BALLOONING INSPECTION PIPELINE (YOLO: {'ENABLED' if use_yolo else 'DISABLED'}) ...")
    print("=" * 70)

    # 1. Branch 1 Ingestion: PaddleOCR + CAD YOLO Annotation Model (Optional)
    ocr_engine = OCREngine()
    
    print(" -> Running Multi-Pass PaddleOCR on Branch 1 (Text & Symbol Layer)...")
    paddle_detections = ocr_engine.run_multi_pass_ocr(branches["text"], run_90_pass=True)
    print(f"    Raw PaddleOCR Detections (0° + 90° passes): {len(paddle_detections)}")

    if use_yolo:
        yolo_detector = YOLOAnnotationDetector()
        print(" -> Running CAD YOLO Engineering Annotation Detector on Branch 1...")
        yolo_detections = yolo_detector.detect_annotations(branches["text"])
        print(f"    Raw YOLO Engineering Detections: {len(yolo_detections)}")
    else:
        print(" -> [INFO] CAD YOLO Engineering Annotation Detector BYPASSED (use_yolo=False)")
        yolo_detections = []

    # Combine active streams
    combined_raw_detections = paddle_detections + yolo_detections
    print(f"    Total Combined Raw Detections: {len(combined_raw_detections)}")

    # 2. Strict Spatial Deduplication, Parent-Child Fusion & Engineering Parsing
    dedup_engine = DeduplicationEngine(iou_threshold=0.25, overlap_threshold=0.40, proximity_ratio=0.45)
    print(" -> Applying Spatial NMS, Zero-Duplicate Engine & Composite Callout Merger...")
    unique_characteristics = dedup_engine.deduplicate(combined_raw_detections)
    print(f"    Deduplicated Unique Inspection Characteristics: {len(unique_characteristics)}")

    # 3. Render Visual Outputs and Export Reports
    balloon_engine = BallooningEngine()
    print(" -> Generating Non-Occluding Auto-Ballooning and OCR Annotated Visuals...")
    ballooned_img, enriched_characteristics = balloon_engine.render_auto_ballooned_image(gray_img, unique_characteristics)
    ocr_annotated_img = balloon_engine.render_ocr_annotated_image(gray_img, unique_characteristics)
    print(f"    Auto-Ballooned Inspection Characteristics: {len(enriched_characteristics)}")

    # Save local root outputs
    cv2.imwrite("output_ocr_annotated.png", ocr_annotated_img)
    cv2.imwrite("output_auto_ballooned.png", ballooned_img)

    # Save downloads outputs
    os.makedirs(output_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(pdf_file))[0]
    ocr_path = os.path.join(output_dir, f"{base_name}_ocr_annotated.png")
    balloon_path = os.path.join(output_dir, f"{base_name}_auto_ballooned.png")
    cv2.imwrite(ocr_path, ocr_annotated_img)
    cv2.imwrite(balloon_path, ballooned_img)

    json_path, csv_path = balloon_engine.export_reports(enriched_characteristics, pdf_file, gray_img.shape[:2], output_dir=output_dir)

    print(f" [OK] OCR Annotated Image     : {os.path.abspath(ocr_path)}")
    print(f" [OK] Auto-Ballooned Drawing   : {os.path.abspath(balloon_path)}")
    print(f" [OK] JSON Inspection Report   : {os.path.abspath(json_path)}")
    print(f" [OK] CSV Inspection Table     : {os.path.abspath(csv_path)}")
    print("=" * 70 + "\n")

    return ocr_annotated_img, ballooned_img, enriched_characteristics, ocr_path, balloon_path, json_path, csv_path


def download_outputs(pdf_file: str, gray_img: np.ndarray, bw_img: np.ndarray, branches: dict,
                     ocr_annotated_img: np.ndarray = None, ballooned_img: np.ndarray = None,
                     output_dir: str = "downloads"):
    """
    Downloads and exports high-resolution Grayscale, Black & White, all 4 Multi-Branch images,
    OCR Annotated Image, Auto-Ballooned Inspection Drawing, and a comprehensive multi-page layer package PDF.
    """
    os.makedirs(output_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(pdf_file))[0]

    b1_path = os.path.join(output_dir, f"{base_name}_branch_1_text.png")
    b2_path = os.path.join(output_dir, f"{base_name}_branch_2_lines.png")
    b3_path = os.path.join(output_dir, f"{base_name}_branch_3_arrows.png")
    b4_path = os.path.join(output_dir, f"{base_name}_branch_4_contours.png")
    gray_path = os.path.join(output_dir, f"{base_name}_grayscale.png")
    bw_path = os.path.join(output_dir, f"{base_name}_black_and_white.png")
    ocr_path = os.path.join(output_dir, f"{base_name}_ocr_annotated.png")
    balloon_path = os.path.join(output_dir, f"{base_name}_auto_ballooned.png")
    pdf_path = os.path.join(output_dir, f"{base_name}_multi_branch_layers.pdf")

    # 1. Save lossless high-resolution PNG master files for all branches
    cv2.imwrite(b1_path, branches["text"])
    cv2.imwrite(b2_path, branches["lines"])
    cv2.imwrite(b3_path, branches["arrows"])
    cv2.imwrite(b4_path, branches["contours"])
    cv2.imwrite(gray_path, gray_img)
    cv2.imwrite(bw_path, bw_img)

    if ocr_annotated_img is not None:
        cv2.imwrite(ocr_path, ocr_annotated_img)
    if ballooned_img is not None:
        cv2.imwrite(balloon_path, ballooned_img)

    # 2. Export as High-Quality Multi-Page PDF Document Layer Pack
    enhanced_pdf = pymupdf.open()

    # Page 1: Branch 1 - Text & Symbol Layer
    p1 = enhanced_pdf.new_page(width=branches["text"].shape[1], height=branches["text"].shape[0])
    _, b1_enc = cv2.imencode(".png", branches["text"])
    p1.insert_image(p1.rect, stream=b1_enc.tobytes())

    # Page 2: Branch 2 - Linear Geometry & Grid Lines Layer
    p2 = enhanced_pdf.new_page(width=branches["lines"].shape[1], height=branches["lines"].shape[0])
    _, b2_enc = cv2.imencode(".png", branches["lines"])
    p2.insert_image(p2.rect, stream=b2_enc.tobytes())

    # Page 3: Branch 3 - Arrowhead & Pointer Layer
    p3 = enhanced_pdf.new_page(width=branches["arrows"].shape[1], height=branches["arrows"].shape[0])
    _, b3_enc = cv2.imencode(".png", branches["arrows"])
    p3.insert_image(p3.rect, stream=b3_enc.tobytes())

    # Page 4: Branch 4 - Part Body & Hatching Contours Layer
    p4 = enhanced_pdf.new_page(width=branches["contours"].shape[1], height=branches["contours"].shape[0])
    _, b4_enc = cv2.imencode(".png", branches["contours"])
    p4.insert_image(p4.rect, stream=b4_enc.tobytes())

    # Page 5: Grayscale Master Image
    p5 = enhanced_pdf.new_page(width=gray_img.shape[1], height=gray_img.shape[0])
    _, g_enc = cv2.imencode(".png", gray_img)
    p5.insert_image(p5.rect, stream=g_enc.tobytes())

    # Page 6: Black & White Master Image
    p6 = enhanced_pdf.new_page(width=bw_img.shape[1], height=bw_img.shape[0])
    _, bw_enc = cv2.imencode(".png", bw_img)
    p6.insert_image(p6.rect, stream=bw_enc.tobytes())

    # Page 7: OCR Annotated Inspection Layer (if present)
    if ocr_annotated_img is not None:
        p7 = enhanced_pdf.new_page(width=ocr_annotated_img.shape[1], height=ocr_annotated_img.shape[0])
        _, ocr_enc = cv2.imencode(".png", ocr_annotated_img)
        p7.insert_image(p7.rect, stream=ocr_enc.tobytes())

    # Page 8: Auto-Ballooned Inspection Layer (if present)
    if ballooned_img is not None:
        p8 = enhanced_pdf.new_page(width=ballooned_img.shape[1], height=ballooned_img.shape[0])
        _, ball_enc = cv2.imencode(".png", ballooned_img)
        p8.insert_image(p8.rect, stream=ball_enc.tobytes())

    enhanced_pdf.save(pdf_path)
    enhanced_pdf.close()

    print("\n" + "=" * 70)
    print(" DOWNLOAD COMPLETE! Exported Multi-Branch & Inspection Master Files:")
    print(f" 1. Branch 1 (Text & Symbols)     : {os.path.abspath(b1_path)}")
    print(f" 2. Branch 2 (Lines & Grids)      : {os.path.abspath(b2_path)}")
    print(f" 3. Branch 3 (Arrows & Pointers)  : {os.path.abspath(b3_path)}")
    print(f" 4. Branch 4 (Contours & Hatching): {os.path.abspath(b4_path)}")
    print(f" 5. Master Grayscale Image        : {os.path.abspath(gray_path)}")
    print(f" 6. Master Black & White Image    : {os.path.abspath(bw_path)}")
    if ocr_annotated_img is not None:
        print(f" 7. OCR Annotated Image           : {os.path.abspath(ocr_path)}")
    if ballooned_img is not None:
        print(f" 8. Auto-Ballooned Drawing        : {os.path.abspath(balloon_path)}")
    print(f" 9. Multi-Branch & FAI PDF Pack   : {os.path.abspath(pdf_path)}")
    print("=" * 70 + "\n")

    return b1_path, b2_path, b3_path, b4_path, gray_path, bw_path, pdf_path


if __name__ == "__main__":
    # Determine input PDF from arguments or first available in workspace
    if len(sys.argv) > 1:
        pdf_file = sys.argv[1]
    else:
        pdf_candidates = glob.glob("samples/*.pdf") + glob.glob("*.pdf")
        pdf_file = pdf_candidates[0] if pdf_candidates else "8.pdf"

    print(f"Processing Engineering Drawing PDF: {pdf_file} ...")
    
    # ----------------------------------------------------------------------
    # STAGE 1: Execute 4-Branch Extraction Pipeline (Untouched)
    # ----------------------------------------------------------------------
    gray, binary, branches = process_pdf(pdf_file)

    # Save default local root branch outputs
    cv2.imwrite("output_branch_1_text.png", branches["text"])
    cv2.imwrite("output_branch_2_lines.png", branches["lines"])
    cv2.imwrite("output_branch_3_arrows.png", branches["arrows"])
    cv2.imwrite("output_branch_4_contours.png", branches["contours"])
    cv2.imwrite("output_grayscale.png", gray)
    cv2.imwrite("output_black_and_white.png", binary)

    # ----------------------------------------------------------------------
    # STAGE 2: Execute Downstream OCR, Deduplication & Auto-Ballooning
    # ----------------------------------------------------------------------
    use_yolo_cli = "--no-yolo" not in sys.argv
    ocr_img, ballooned_img, characteristics, ocr_p, ball_p, json_p, csv_p = run_ocr_and_ballooning_pipeline(
        gray_img=gray,
        branches=branches,
        pdf_file=pdf_file,
        output_dir="downloads",
        use_yolo=use_yolo_cli
    )

    # Automatically trigger full download package into ./downloads/
    download_outputs(pdf_file, gray, binary, branches,
                     ocr_annotated_img=ocr_img, ballooned_img=ballooned_img,
                     output_dir="downloads")

    # ----------------------------------------------------------------------
    # Interactive Layer Preview Window (Skipped in headless/CLI automation)
    # ----------------------------------------------------------------------
    show_gui = "--gui" in sys.argv or (len(sys.argv) == 1 and sys.stdin.isatty() and not os.environ.get("HEADLESS"))
    
    if show_gui:
        display_h = 850
        display_w = int(binary.shape[1] * display_h / binary.shape[0])

        view_cache = {
            "1": cv2.resize(branches["text"], (display_w, display_h), interpolation=cv2.INTER_AREA),
            "2": cv2.resize(branches["lines"], (display_w, display_h), interpolation=cv2.INTER_AREA),
            "3": cv2.resize(branches["arrows"], (display_w, display_h), interpolation=cv2.INTER_AREA),
            "4": cv2.resize(branches["contours"], (display_w, display_h), interpolation=cv2.INTER_AREA),
            "g": cv2.resize(gray, (display_w, display_h), interpolation=cv2.INTER_AREA),
            "b": cv2.resize(binary, (display_w, display_h), interpolation=cv2.INTER_AREA),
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

        window_name = "Multi-Branch & Auto-Ballooning Viewer (Keys: 1-4, G=Gray, B=B&W, O=OCR, A=Balloon, S/D=Save)"
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window_name, display_w, display_h)
        cv2.imshow(window_name, view_cache["a"])

        print("Interactive Multi-Branch & Inspection Controls:")
        print(" - Press '1'       : View Branch 1 (Text & Symbol Layer - Anti-Aliased)")
        print(" - Press '2'       : View Branch 2 (Linear Geometry & Grid Lines Layer)")
        print(" - Press '3'       : View Branch 3 (Arrowhead & Pointer Layer)")
        print(" - Press '4'       : View Branch 4 (Part Body & Hatching Contours Layer)")
        print(" - Press 'G'       : View Full Master Grayscale Drawing")
        print(" - Press 'B'       : View Full Master Black & White Drawing")
        print(" - Press 'O'       : View OCR Annotated Layer (Color-Coded Badges)")
        print(" - Press 'A'       : View Auto-Ballooned Inspection Drawing")
        print(" - Press 'S' / 'D' : Download / Save all master layers, images & reports to 'downloads/'")
        print(" - Press 'Q' / ESC : Close preview and finish.\n")

        current_view = "a"
        while True:
            key = cv2.waitKey(0) & 0xFF
            key_char = chr(key).lower() if 0 <= key <= 255 else ""

            if key_char in ["1", "2", "3", "4", "g", "b", "o", "a"]:
                current_view = key_char
                cv2.imshow(window_name, view_cache[current_view])
                print(f"Viewing: {titles[current_view]}")
            elif key_char in ["s", "d"]:
                download_outputs(pdf_file, gray, binary, branches,
                                 ocr_annotated_img=ocr_img, ballooned_img=ballooned_img,
                                 output_dir="downloads")
                notif_img = view_cache[current_view].copy()
                if len(notif_img.shape) == 2:
                    notif_img = cv2.cvtColor(notif_img, cv2.COLOR_GRAY2BGR)
                overlay = notif_img.copy()
                cv2.rectangle(overlay, (20, 20), (min(680, display_w - 20), 80), (30, 160, 30), -1)
                cv2.addWeighted(overlay, 0.85, notif_img, 0.15, 0, notif_img)
                cv2.putText(
                    notif_img,
                    "Saved all branches, OCR, & balloons to downloads/!",
                    (35, 58),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.70,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )
                cv2.imshow(window_name, notif_img)
                cv2.waitKey(800)
                cv2.imshow(window_name, view_cache[current_view])
            elif key == 27 or key_char == "q":  # ESC or Q
                break
            else:
                break

        cv2.destroyAllWindows()
    else:
        print("[SUCCESS] All branches, OCR layers, Auto-Ballooned drawings, and FAI reports exported successfully to downloads/.")