import os
import sys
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


def extract_branches(gray_img: np.ndarray, binary_img: np.ndarray,
                     vector_arrows_mask: np.ndarray = None) -> dict:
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

    # Text Branch: Deep black high-opacity text on pure white canvas (optimized for OCR engines & inspection)
    branch_text = np.full_like(gray_img, 255)
    if np.any(text_mask > 0):
        # Boost text opacity and black density without altering mask threshold boundaries
        text_pixels = gray_img[text_mask > 0].astype(np.float32)
        text_ink = 255.0 - text_pixels
        boosted_ink = np.clip(text_ink * 2.2, 0, 255.0)
        branch_text[text_mask > 0] = (255.0 - boosted_ink).astype(np.uint8)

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
    # -------------------------------------------------------------------------
    # 3. Branch 3: Multi-Orientation Triangular Arrowhead & Pointer Extraction
    # -------------------------------------------------------------------------
    arrows_mask = np.zeros_like(ink_bin)

    # 1. Direct injection of vector CAD arrowheads (if present)
    if vector_arrows_mask is not None and np.any(vector_arrows_mask > 0):
        arrows_mask |= (vector_arrows_mask & ink_bin)

    # 2. Geometric multi-orientation triangular classifier
    # Detach line cores to isolate terminal arrowhead features from long shafts
    detached_ink = cv2.bitwise_and(non_text_ink, cv2.bitwise_not(all_linear_cores))
    line_endpoints = cv2.dilate(all_linear_cores, np.ones((9, 9), np.uint8))

    n_det, labels_det, stats_det, _ = cv2.connectedComponentsWithStats(detached_ink, connectivity=8)

    for i in range(1, n_det):
        x, y, cw, ch, area = stats_det[i]
        if area < 15 or area > 1000 or cw > 75 or ch > 75:
            continue

        sub_comp = (labels_det[y:y+ch, x:x+cw] == i).astype(np.uint8)
        sub_endpoints = line_endpoints[y:y+ch, x:x+cw]

        # Must connect to a dimension line, leader line, or pipe endpoint
        if not np.any(sub_comp & (sub_endpoints > 0)):
            continue

        cnts, _ = cv2.findContours(sub_comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not cnts:
            continue
        cnt = cnts[0]
        c_area = cv2.contourArea(cnt)
        if c_area < 15:
            continue

        # A. Convex Hull Solidity (Solid filled body; eliminates hollow text & serifs)
        hull = cv2.convexHull(cnt)
        ha = cv2.contourArea(hull)
        if ha <= 0 or (c_area / ha) < 0.74:
            continue

        # B. Oriented Bounding Box (Supports all orientations: 0°, 90°, 180°, 270°, diagonal)
        rect = cv2.minAreaRect(cnt)
        (cx, cy), (rw, rh), angle = rect
        length = max(rw, rh)
        width = max(min(rw, rh), 1.0)
        aspect = length / width
        if aspect < 1.15 or aspect > 5.5:
            continue

        extent = c_area / (rw * rh)
        if extent < 0.32 or extent > 0.74:
            continue

        # C. Triangularity: Ratio against Minimum Enclosing Triangle (Exact triangle = ~0.85-0.95)
        ret, tri = cv2.minEnclosingTriangle(cnt)
        if ret <= 0 or (c_area / ret) < 0.65:
            continue

        # D. Asymmetric Centroid Shift (Wedge Taper towards apex, rejects symmetric letters)
        M = cv2.moments(cnt)
        if M['m00'] <= 0:
            continue
        mcx, mcy = M['m10'] / M['m00'], M['m01'] / M['m00']
        shift = np.hypot(mcx - cx, mcy - cy) / length
        if shift < 0.05:
            continue

        # Validated true arrowhead
        arrows_mask[y:y+ch, x:x+cw][sub_comp > 0] = 255

    # Eliminate any stray sub-pixel artifacts (< 12 px)
    num_a, labels_a, stats_a, _ = cv2.connectedComponentsWithStats(arrows_mask, connectivity=8)
    for i in range(1, num_a):
        if stats_a[i, cv2.CC_STAT_AREA] < 12:
            arrows_mask[labels_a == i] = 0

    # Exclude any detected arrowheads from text layer to guarantee clean layer separation
    text_mask = cv2.bitwise_and(text_mask, cv2.bitwise_not(arrows_mask))
    # Arrowhead Branch: Deep black arrowheads on pure white canvas
    branch_arrows = np.full_like(gray_img, 255)
    if np.any(arrows_mask > 0):
        branch_arrows[arrows_mask > 0] = 0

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

    # B. Linear Geometry across drawing (Borders, Tables, Straight Pipes, Grids)
    grid_lines_mask |= (h_lines | v_lines | d1_lines | d2_lines)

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
    if np.any(lines_mask > 0):
        line_ink = (255.0 - gray_img[lines_mask > 0].astype(np.float32))
        boosted_line = np.clip(line_ink * 2.2, 0, 255.0)
        branch_lines[lines_mask > 0] = (255.0 - boosted_line).astype(np.uint8)

    # -------------------------------------------------------------------------
    # 5. Branch 4: Part Body & Hatching Contour Extraction (Purified)
    # -------------------------------------------------------------------------
    # Contours = Raw Drawing Ink - (Borders + Tables + Dimension Lines + Arrowheads + Text)
    contours_mask = cv2.bitwise_and(ink_bin, cv2.bitwise_not(lines_mask | arrows_mask | text_mask))

    branch_contours = np.full_like(gray_img, 255)
    if np.any(contours_mask > 0):
        cont_ink = (255.0 - gray_img[contours_mask > 0].astype(np.float32))
        boosted_cont = np.clip(cont_ink * 2.2, 0, 255.0)
        branch_contours[contours_mask > 0] = (255.0 - boosted_cont).astype(np.uint8)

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


def clean_binary_drawing(binary: np.ndarray) -> np.ndarray:
    """
    Precision noise scrubbing and pinhole void healing for binary engineering drawings:
    - Eliminates isolated pepper noise specks (area <= 3 px) via high-speed vectorized LUT.
    - Fills microscopic pinhole voids inside solid strokes via cross morphological closing.
    - Cleans outer perimeter margin artifacts.
    """
    ink_bin = (binary == 0).astype(np.uint8) * 255

    # 1. Fast vectorized speck removal via connected components LUT
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(ink_bin, connectivity=8)
    lut = np.full(num_labels, 255, dtype=np.uint8)
    lut[0] = 0
    small_specks = np.where(stats[:, cv2.CC_STAT_AREA] <= 3)[0]
    lut[small_specks] = 0
    clean_ink = lut[labels]

    # 2. Heal microscopic pinholes inside solid strokes
    kernel_cross = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    healed_ink = cv2.morphologyEx(clean_ink, cv2.MORPH_CLOSE, kernel_cross)

    cleaned_binary = (255 - healed_ink).astype(np.uint8)
    return clean_boundary_artifacts(cleaned_binary)


def enhance_raster_drawing(raw_img: np.ndarray):
    """
    State-of-the-Art Adaptive Enhancement & Binarization for Scanned Engineering Blueprints:
    Delivers publication-grade binary drawings matching CAD vector clarity:
    - Pure 255 white background with zero pepper noise.
    - Continuous, solid, unbroken strokes for fine lines and text.
    - Open interior loops on alphanumeric characters ('e', '6', '8', '0', 'B', etc.).
    - Filled, solid arrowheads, valves, and geometry markers.
    """
    if len(raw_img.shape) == 3:
        # Multi-channel color-to-ink conversion: captures colored blueprint inks (blue, red, green)
        raw_ink = 255.0 - np.min(raw_img, axis=2).astype(np.float32)
        gray_raw = (255.0 - raw_ink).astype(np.uint8)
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

    h, w = high_res.shape

    # 2. Scanner margin border removal
    cleaned = clean_scanner_margins(high_res)

    # 3. Background illumination normalization using large morphological closing
    bg_size = max(31, int(min(h, w) * 0.035) | 1)
    bg = cv2.morphologyEx(cleaned, cv2.MORPH_DILATE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (bg_size, bg_size)))
    bg = cv2.medianBlur(bg, 15)

    norm = np.clip((cleaned.astype(np.float32) / (bg.astype(np.float32) + 1e-5)) * 255.0, 0, 255.0).astype(np.uint8)

    # 4. Bilateral filter: edge-preserving smoothing without stroke degradation
    denoised = cv2.bilateralFilter(norm, d=5, sigmaColor=22, sigmaSpace=22)

    # 5. Dynamic contrast stretch with ink protection
    ink_pixels = denoised[denoised < 210]
    black_pt = float(np.percentile(ink_pixels, 2)) if len(ink_pixels) > 0 else 0.0
    white_pt = float(np.percentile(denoised, 96))
    if white_pt <= black_pt + 10:
        white_pt = 255.0
        black_pt = 0.0

    stretched = np.clip((denoised.astype(np.float32) - black_pt) / (white_pt - black_pt) * 255.0, 0, 255.0).astype(np.uint8)

    # 6. Grayscale ink depth boost
    ink = 255.0 - stretched.astype(np.float32)
    boosted_ink = 255.0 * np.power(np.clip(ink / 240.0, 0, 1.0), 0.78)
    final_gray = (255.0 - np.clip(boosted_ink, 0, 255.0)).astype(np.uint8)

    # 7. Adaptive Sauvola / Christian Wolf Hybrid Binarization
    win_size = max(21, int(min(h, w) * 0.018) | 1)
    if win_size % 2 == 0:
        win_size += 1

    mean = cv2.boxFilter(stretched.astype(np.float32), -1, (win_size, win_size))
    sq_mean = cv2.boxFilter(stretched.astype(np.float32) ** 2, -1, (win_size, win_size))
    variance = np.maximum(sq_mean - mean ** 2, 0)
    std = np.sqrt(variance)

    otsu_val, _ = cv2.threshold(stretched, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    thresh_base = max(int(otsu_val), 175)
    _, bw_base = cv2.threshold(stretched, thresh_base, 255, cv2.THRESH_BINARY)

    k = 0.14
    sauvola_t = mean * (1.0 + k * (std / 128.0 - 1.0))
    bw_sauvola = np.where(stretched < sauvola_t, 0, 255).astype(np.uint8)

    active_detail_regions = std > 6.5
    raw_binary = np.full_like(bw_base, 255)
    raw_binary[(bw_base == 0)] = 0
    raw_binary[active_detail_regions & (bw_sauvola == 0)] = 0

    # 8. Morphological stroke healing and precision noise scrubbing
    kernel_cross = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
    healed_binary = cv2.morphologyEx(raw_binary, cv2.MORPH_CLOSE, kernel_cross, iterations=1)
    final_binary = clean_binary_drawing(healed_binary)

    # 9. Multi-Branch Semantic Extraction
    branches = extract_branches(final_gray, final_binary)

    return final_gray, final_binary, branches


def render_pdf_page_tiled(page: pymupdf.Page, target_dpi: float = 300.0,
                           tile_size: int = 2500, max_dimension: int = 12000) -> tuple[np.ndarray, float]:
    """
    Unified Master Canvas Tiled Rendering Engine:
    Renders ultra-high-resolution CAD PDF drawings at 300+ DPI safely without RAM exhaustion.
    PyMuPDF native vector clipping page.get_pixmap(clip=rect, matrix=...) renders isolated
    sub-patches (~12MB per tile), which are stitched seamlessly side-by-side into a single
    continuous master image canvas.

    Zero Seam Guarantee:
    Pixel boundaries converted to vector points via exact affine inverse guarantee 0.0 seam
    difference at cut boundaries, eliminating split words and broken lines before branch extraction.
    """
    rect = page.rect
    long_edge = max(rect.width, rect.height)
    if long_edge <= 0:
        long_edge = 792.0

    scale = target_dpi / 72.0
    # Safety cap for abnormal extreme drawings (e.g. 200-inch rolls like 1.pdf)
    if long_edge * scale > max_dimension:
        scale = max_dimension / long_edge
        print(f"  [Notice] Sheet size ({rect.width:.1f} x {rect.height:.1f} pt) exceeds limit; "
              f"adapting scale to {scale:.3f} ({scale * 72.0:.1f} DPI) to cap at {max_dimension}px.")
    else:
        print(f"  [Rendering] Native 300 DPI Tiled Canvas ({rect.width:.1f} x {rect.height:.1f} pt @ {target_dpi:.0f} DPI, scale={scale:.4f})")

    scale = float(np.clip(scale, 0.25, 6.0))
    matrix = pymupdf.Matrix(scale, scale)

    # Ensure vector CAD lines have solid, unbroken stroke body
    min_lw = max(0.65, 0.75 / max(scale, 1.0))
    pymupdf.TOOLS.set_graphics_min_line_width(min_lw)

    full_w = int(round(rect.width * scale))
    full_h = int(round(rect.height * scale))

    cols = int(np.ceil(full_w / tile_size))
    rows = int(np.ceil(full_h / tile_size))

    print(f"  [Tiling] Grid: {rows} rows x {cols} cols (Tile target: {tile_size}px) -> Master Canvas: {full_w} x {full_h} px")

    master_image = np.zeros((full_h, full_w, 3), dtype=np.uint8)
    master_gray = np.full((full_h, full_w), 255, dtype=np.uint8)
    master_binary = np.full((full_h, full_w), 255, dtype=np.uint8)

    for r in range(rows):
        y0 = r * tile_size
        y1 = min(full_h, (r + 1) * tile_size)
        for c in range(cols):
            x0 = c * tile_size
            x1 = min(full_w, (c + 1) * tile_size)

            clip_rect = pymupdf.Rect(x0 / scale, y0 / scale, x1 / scale, y1 / scale)
            pix = page.get_pixmap(matrix=matrix, clip=clip_rect, alpha=False)
            tile_arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)

            if pix.n == 3:
                tile_bgr = cv2.cvtColor(tile_arr, cv2.COLOR_RGB2BGR)
            elif pix.n == 4:
                tile_bgr = cv2.cvtColor(tile_arr, cv2.COLOR_RGBA2BGR)
            else:
                tile_bgr = cv2.cvtColor(tile_arr, cv2.COLOR_GRAY2BGR)

            h_slice = min(tile_bgr.shape[0], y1 - y0)
            w_slice = min(tile_bgr.shape[1], x1 - x0)
            tile_crop = tile_bgr[:h_slice, :w_slice]
            master_image[y0:y0 + h_slice, x0:x0 + w_slice] = tile_crop

            # Direct extraction from original PDF color channels:
            # 1. Any non-white channel indicates ink (captures colored CAD lines like yellow, cyan, green)
            min_c = np.min(tile_crop, axis=2)

            # 2. Master Gray with chromatic contrast enhancement:
            gray_lum = cv2.cvtColor(tile_crop, cv2.COLOR_BGR2GRAY)
            color_diff = np.max(tile_crop, axis=2) - min_c
            has_color = color_diff > 25
            tile_gray = gray_lum.copy()
            tile_gray[has_color] = np.minimum(gray_lum[has_color], min_c[has_color])
            master_gray[y0:y0 + h_slice, x0:x0 + w_slice] = tile_gray

            # 3. Canvas-ready Direct B&W (Direct from PDF channels without lossy thresholding)
            tile_bw = np.full((h_slice, w_slice), 255, dtype=np.uint8)
            tile_bw[min_c < 235] = 0
            master_binary[y0:y0 + h_slice, x0:x0 + w_slice] = tile_bw

            del pix, tile_arr, tile_bgr

    return master_image, master_gray, master_binary, scale


def process_pdf(pdf_path: str, page_num: int = 0, target_dpi: float = 300.0,
                tile_size: int = 2500, max_dimension: int = 12000):
    """
    Universally process ANY PDF document (Vector CAD, Scanned Drawings, Standard Docs)
    into high-resolution Grayscale, Black & White, and Multi-Branch semantic layers.
    """
    # Auto-resolve path if extension omitted or located in samples/ or parent pass folder
    resolved_path = None
    this_dir = os.path.dirname(os.path.abspath(__file__))
    samples_dir = os.path.join(this_dir, "samples")
    parent_samples_dir = os.path.abspath(os.path.join(this_dir, "..", "samples"))
    cwd_samples_dir = os.path.abspath(os.path.join(os.getcwd(), "samples"))

    candidates = [
        pdf_path,
        pdf_path + ".jpg",
        pdf_path + ".pdf",
        pdf_path + ".png",
        pdf_path + ".jpeg",
        os.path.join(samples_dir, pdf_path),
        os.path.join(samples_dir, pdf_path + ".pdf"),
        os.path.join(parent_samples_dir, pdf_path),
        os.path.join(parent_samples_dir, pdf_path + ".pdf"),
        os.path.join(cwd_samples_dir, pdf_path),
        os.path.join(cwd_samples_dir, pdf_path + ".pdf"),
        os.path.join(this_dir, pdf_path),
        os.path.join(this_dir, pdf_path + ".pdf"),
        os.path.abspath(os.path.join(this_dir, "..", pdf_path)),
        os.path.abspath(os.path.join(this_dir, "..", pdf_path + ".pdf")),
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
    # Path B: Vector CAD PDF or Mixed Content (Unified Tiled Rendering)
    # ----------------------------------------------------------------------
    image, gray, binary_raw, scale = render_pdf_page_tiled(page, target_dpi=target_dpi,
                                                          tile_size=tile_size, max_dimension=max_dimension)

    if has_vectors:
        # Precision noise scrubbing and pinhole void healing directly on vector binary canvas
        binary = clean_binary_drawing(binary_raw)

        # Vector CAD Arrowhead Extraction from native vector drawing paths
        vector_arrows_mask = np.zeros_like(binary)
        drawings = page.get_drawings()
        for d in drawings:
            if d.get('fill') is not None:
                items = d.get('items', [])
                r = d.get('rect')
                # 3 line items forming a closed 2D triangle (both width and height >= 2.5 pt)
                if len(items) == 3 and all(it[0] == 'l' for it in items) and r and (r.width >= 2.5 and r.height >= 2.5):
                    pts = [it[1] for it in items]
                    poly = np.array([[int(round(p.x * scale)), int(round(p.y * scale))] for p in pts], dtype=np.int32)
                    cv2.fillPoly(vector_arrows_mask, [poly], 255)

        branches = extract_branches(gray, binary, vector_arrows_mask)
        return gray, binary, branches
    else:
        return enhance_raster_drawing(image)


def export_branch_outputs(pdf_file: str, gray_img: np.ndarray, bw_img: np.ndarray, branches: dict,
                          output_dir: str = "."):
    """
    Exports high-resolution Grayscale, Black & White, all 4 Multi-Branch images,
    and a comprehensive multi-page layer package PDF using PyMuPDF.
    """
    os.makedirs(output_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(pdf_file))[0]

    b1_path = os.path.join(output_dir, f"{base_name}_branch_1_text.png" if output_dir != "." else "output_branch_1_text.png")
    b2_path = os.path.join(output_dir, f"{base_name}_branch_2_lines.png" if output_dir != "." else "output_branch_2_lines.png")
    b3_path = os.path.join(output_dir, f"{base_name}_branch_3_arrows.png" if output_dir != "." else "output_branch_3_arrows.png")
    b4_path = os.path.join(output_dir, f"{base_name}_branch_4_contours.png" if output_dir != "." else "output_branch_4_contours.png")
    gray_path = os.path.join(output_dir, f"{base_name}_grayscale.png" if output_dir != "." else "output_grayscale.png")
    bw_path = os.path.join(output_dir, f"{base_name}_black_and_white.png" if output_dir != "." else "output_black_and_white.png")
    pdf_path = os.path.join(output_dir, f"{base_name}_multi_branch_layers.pdf" if output_dir != "." else "output_multi_branch_layers.pdf")

    # 1. Save lossless high-resolution PNG master files for all branches
    cv2.imwrite(b1_path, branches["text"])
    cv2.imwrite(b2_path, branches["lines"])
    cv2.imwrite(b3_path, branches["arrows"])
    cv2.imwrite(b4_path, branches["contours"])
    cv2.imwrite(gray_path, gray_img)
    cv2.imwrite(bw_path, bw_img)

    # 2. Export as High-Quality Multi-Page PDF Document Layer Pack using PyMuPDF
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

    enhanced_pdf.save(pdf_path)
    enhanced_pdf.close()

    print("\n" + "=" * 70)
    print(" 4-BRANCH EXTRACTION COMPLETE! Exported Master Layer Files:")
    print(f" 1. Branch 1 (Text & Symbols)     : {os.path.abspath(b1_path)}")
    print(f" 2. Branch 2 (Lines & Grids)      : {os.path.abspath(b2_path)}")
    print(f" 3. Branch 3 (Arrows & Pointers)  : {os.path.abspath(b3_path)}")
    print(f" 4. Branch 4 (Contours & Hatching): {os.path.abspath(b4_path)}")
    print(f" 5. Master Grayscale Image        : {os.path.abspath(gray_path)}")
    print(f" 6. Master Black & White Image    : {os.path.abspath(bw_path)}")
    print(f" 7. Multi-Branch PDF Pack         : {os.path.abspath(pdf_path)}")
    print("=" * 70 + "\n")

    return b1_path, b2_path, b3_path, b4_path, gray_path, bw_path, pdf_path


if __name__ == "__main__":
    # Determine input PDF from arguments or first available in workspace
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if args:
        pdf_file = args[0]
    else:
        pdf_candidates = glob.glob("samples/*.pdf") + glob.glob("*.pdf")
        pdf_file = pdf_candidates[0] if pdf_candidates else "1.pdf"

    # Support optional CLI parameters: --dpi, --tile-size
    target_dpi = 300.0
    tile_size = 2500
    for i, a in enumerate(sys.argv):
        if a == "--dpi" and i + 1 < len(sys.argv):
            try:
                target_dpi = float(sys.argv[i + 1])
            except ValueError:
                pass
        elif a.startswith("--dpi="):
            try:
                target_dpi = float(a.split("=")[1])
            except ValueError:
                pass
        elif a == "--tile-size" and i + 1 < len(sys.argv):
            try:
                tile_size = int(sys.argv[i + 1])
            except ValueError:
                pass
        elif a.startswith("--tile-size="):
            try:
                tile_size = int(a.split("=")[1])
            except ValueError:
                pass

    print(f"Processing Engineering Drawing: {pdf_file} at {target_dpi:.0f} DPI (tiling: {tile_size}px) ...")

    # ----------------------------------------------------------------------
    # Execute 4-Branch Extraction Pipeline via PyMuPDF
    # ----------------------------------------------------------------------
    gray, binary, branches = process_pdf(pdf_file, target_dpi=target_dpi, tile_size=tile_size)

    # Export 4-branch outputs and master files
    export_branch_outputs(pdf_file, gray, binary, branches, output_dir=".")

    # ----------------------------------------------------------------------
    # Interactive Layer Preview Window (Keys: 1-4, G, B, S, Q/ESC)
    # ----------------------------------------------------------------------
    show_gui = "--gui" in sys.argv
    if show_gui:
        display_h = 850
        display_w = int(binary.shape[1] * display_h / binary.shape[0])

        def make_preview(img):
            # For ultra-high-res canvases (> 3500px), a 1-px min-erosion keeps fine CAD strokes visible at 8x downscale
            if max(img.shape[:2]) > 3500:
                k = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
                eroded = cv2.erode(img, k, iterations=1)
                return cv2.resize(eroded, (display_w, display_h), interpolation=cv2.INTER_AREA)
            return cv2.resize(img, (display_w, display_h), interpolation=cv2.INTER_AREA)

        view_cache = {
            "1": make_preview(branches["text"]),
            "2": make_preview(branches["lines"]),
            "3": make_preview(branches["arrows"]),
            "4": make_preview(branches["contours"]),
            "g": make_preview(gray),
            "b": make_preview(binary),
        }

        titles = {
            "1": "Branch 1: Text & Symbols Layer (Anti-Aliased)",
            "2": "Branch 2: Linear Geometry & Grid Lines Layer",
            "3": "Branch 3: Arrowhead & Pointer Layer",
            "4": "Branch 4: Part Body & Hatching Contours Layer",
            "g": "Master Grayscale Drawing",
            "b": "Master Black & White Binarized Drawing",
        }

        window_name = "4-Branch Layer Viewer (Keys: 1-4, G=Gray, B=B&W, S=Save, Q=Quit)"
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window_name, display_w, display_h)
        cv2.imshow(window_name, view_cache["1"])

        print("Interactive 4-Branch Controls:")
        print(" - Press '1'       : View Branch 1 (Text & Symbol Layer - Anti-Aliased)")
        print(" - Press '2'       : View Branch 2 (Linear Geometry & Grid Lines Layer)")
        print(" - Press '3'       : View Branch 3 (Arrowhead & Pointer Layer)")
        print(" - Press '4'       : View Branch 4 (Part Body & Hatching Contours Layer)")
        print(" - Press 'G'       : View Full Master Grayscale Drawing")
        print(" - Press 'B'       : View Full Master Black & White Drawing")
        print(" - Press 'S'       : Save/Export all master layers and multi-page PDF")
        print(" - Press 'Q' / ESC : Close preview and finish.\n")

        current_view = "1"
        while True:
            key = cv2.waitKey(0) & 0xFF
            key_char = chr(key).lower() if 0 <= key <= 255 else ""

            if key_char in ["1", "2", "3", "4", "g", "b"]:
                current_view = key_char
                cv2.imshow(window_name, view_cache[current_view])
                print(f"Viewing: {titles[current_view]}")
            elif key_char == "s":
                export_branch_outputs(pdf_file, gray, binary, branches, output_dir=".")
                print("Outputs re-saved successfully.")
            elif key == 27 or key_char == "q":
                break
            else:
                break

        cv2.destroyAllWindows()
    else:
        print("[SUCCESS] 4-Branch extraction and PyMuPDF rendering complete.")