# CAD 4-Branch Layer Extraction Engine — Technical Documentation

> **Status:** Production-Ready  
> **Core Technologies:** Python 3.11 · PyMuPDF (`fitz`) · OpenCV · NumPy  

---

## 1. Executive Summary

The **CAD 4-Branch Layer Extraction Engine** is a high-performance computer vision pipeline designed for automated blueprint analysis and semantic layer separation. 

The engine processes raw vector CAD PDFs and raster blueprint scans (`.pdf`, `.png`, `.jpg`, `.tiff`), performs adaptive enhancement, and decomposes the drawing into four distinct, non-destructive semantic layers:
- **Branch 1: Text & Symbol Layer** (Anti-aliased numbers, letters, Ø, ±, R, °, notes, GD&T callouts)
- **Branch 2: Linear Geometry & Grid Lines Layer** (Borders, table grids, dimension & witness lines)
- **Branch 3: Arrowhead & Pointer Layer** (Dimension arrowheads, leader pointers, datum markers)
- **Branch 4: Part Body & Contours Layer** (Unbroken physical part silhouette, steps, grooves, hatching)

```
   [ Blueprint Input ] (Vector PDF / Raster Scan / Image)
           │
           ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Universal Ingestion & Pre-Processing (PyMuPDF + OpenCV)                │
│ ├─ PyMuPDF High-DPI Vector Rasterization with Line Width Boosting      │
│ ├─ Adaptive Bilateral Denoising & Dual-Scale Unsharp Masking           │
│ ├─ Scanner Spine Gutter & Outer Margin Cleaner                         │
│ └─ Hybrid Sauvola & Otsu Multi-Scale Binarization                      │
└────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌────────────────────────────────────────────────────────────────────────┐
│ 4-Branch Semantic Layer Separation Pipeline                            │
│ ├─ Branch 1: Text & Symbol Layer (Topological & Anti-Aliased)          │
│ ├─ Branch 2: Linear Geometry & Grids (Directional Morphological Cores) │
│ ├─ Branch 3: Arrowhead & Pointer Layer (Line-Endpoint Anchored)        │
│ └─ Branch 4: Part Body & Hatching Contours (Purified Residual Mask)    │
└────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌────────────────────────────────────────────────────────────────────────┐
│ Output Generation & Master Packaging                                   │
│ ├─ Lossless PNGs for each branch layer                                 │
│ ├─ Master Grayscale & Black/White Reference Drawings                   │
│ └─ 6-Page Multi-Branch Master PDF Document Pack (PyMuPDF)              │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Universal Ingestion Pipeline (`process_pdf`)

### 2.1 Unified Master Canvas Tiled Rendering Engine (`render_pdf_page_tiled`)
Vector CAD PDFs contain resolution-independent vector geometry (`page.get_drawings()`). To achieve full **300 DPI print-grade fidelity** (~70 MP on standard A0/A1 drawings) without RAM exhaustion or clipping seams:
- **Tiling During Rendering**: PyMuPDF renders small vector patches (~12 MB RAM per tile) using vector clip rectangles (`page.get_pixmap(clip=rect, matrix=...)`).
- **Seamless Unified Canvas Assembly**: Each tile is assembled side-by-side into a pre-allocated single master canvas array (`master[y0:y1, x0:x1] = tile`).
- **Zero Seam Artifacts**: Mathematical vector-to-pixel coordinate projection ensures exact border alignment with a verified **0.0 seam pixel difference**, guaranteeing unbroken lines, uncut piping, and no split words.
- **Safety Limit on Oversized Sheets**: For massive non-standard drawings (e.g. 200-inch wide rolls), an adaptive ceiling (default 12,000 px) automatically prevents out-of-memory allocations while standard architectural sheets render at true 300 DPI.
- **CLI Options**: Supports `--dpi <value>` (default `300.0`) and `--tile-size <px>` (default `2500`).

### 2.2 Raster Blueprint Scan Extraction
For scanned drawings embedded inside a PDF:
- The primary scan is extracted directly from the PDF container stream without lossy recompression.
- Super-resolution upscaling (Lanczos4) scales low-DPI scans up to 3600px.

---

## 3. Image Enhancement & Binarization

1. **Scanner Margin Cleaner (`clean_scanner_margins`):** Identifies and zeroes out dark scanner bed shadows, edge bleed, and book spine gutters along the top, bottom, left, and right margins.
2. **Bilateral Filtering:** Eliminates JPEG compression artifacts without blurring stroke boundaries.
3. **Dual-Scale Unsharp Masking:** Enhances minute text, decimal points, and thin witness lines.
4. **Dynamic Contrast Stretch with Ink Protection:** Normalizes background paper to pure white (255) while preserving faint strokes.
5. **Hybrid Sauvola + Otsu Binarization:** Combines global Otsu thresholding with local variance-guided Sauvola binarization to capture ultra-fine text details even on non-uniform or gradient backgrounds.

---

## 4. The Four Extraction Branches (`extract_branches`)

### Branch 1: Text & Symbol Layer
- Uses connected components analysis with geometric filtering (height, width, aspect ratio, area density).
- Extracts text characters, decimal points, punctuation, diameter symbols (Ø), radius (R), degrees (°), and feature control boxes.
- Output retains untouched anti-aliased grayscale values on a pure white background.

### Branch 2: Linear Geometry & Grid Lines Layer
- Utilizes directional morphological kernels (horizontal, vertical, diagonal 45°, diagonal 135°) calibrated to drawing dimensions.
- Identifies outer sheet border frames and table blocks (title block, revision notes).
- Detects dimension extension and witness lines touching arrowhead zones.

### Branch 3: Arrowhead & Pointer Layer
- Isolates arrowhead features by subtracting linear cores and inspecting endpoints.
- Evaluates compactness, triangular/chevron solidity, and proximity to dimension lines.
- Recovers full arrowhead geometry with local zone reconstruction.

### Branch 4: Part Body & Contours Layer
- Computed via purified ink subtraction: `Drawing Ink - (Borders + Grids + Dimension Lines + Arrowheads + Text)`.
- Yields the physical part outline, internal bores, section cuts, and cross-hatching without annotation clutter.

---

## 5. Output Deliverables

Each execution exports:
1. `output_branch_1_text.png`
2. `output_branch_2_lines.png`
3. `output_branch_3_arrows.png`
4. `output_branch_4_contours.png`
5. `output_grayscale.png`
6. `output_black_and_white.png`
7. `output_multi_branch_layers.pdf` (6-page PDF layer pack compiled via PyMuPDF)
