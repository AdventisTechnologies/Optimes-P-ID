# CadOCR & Auto-Ballooning FAI Suite — Complete Technical Documentation

> **Version:** 2.1.0  
> **Status:** Production-Ready / Fully Integrated  
> **Stack:** Python 3.11 · PyMuPDF · OpenCV · PaddleOCR · Ultralytics YOLO11 · FastAPI · Vanilla HTML5/CSS3/ES6 Canvas 2D  

---

## 1. Executive Summary

The **CadOCR & Auto-Ballooning FAI Suite** is an end-to-end computer vision, deep learning, and engineering metrology platform designed for automated blueprint analysis, geometric dimensioning & tolerancing (GD&T) extraction, and **AS9102 First Article Inspection (FAI)** auto-ballooning.

The system ingests raw vector CAD PDFs, high-resolution raster blueprint scans, and standard image formats (`.pdf`, `.png`, `.jpg`, `.tiff`), performs 4-branch semantic layer decomposition, executes simultaneous multi-pass OCR and YOLO deep learning annotation detection, applies spatial non-maximum suppression (NMS) and composite callout merging, parses engineering semantics and tolerance limits, places non-occluding inspection balloons, and exports AS9102-compliant reports alongside an interactive web-based inspection workbench.

```
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   END-TO-END PIPELINE ARCHITECTURE                               │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘

   [ Blueprint Input ] (PDF / PNG / JPG / TIFF)
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ STAGE 1: Universal Ingestion & 4-Branch Semantic Layer Separation                                │
│ ├─ Adaptive Sauvola Binarization & Scanner Margin Cleaner                                        │
│ ├─ Branch 1: Text, Callouts & GD&T Symbols (Anti-Aliased)                                        │
│ ├─ Branch 2: Linear Geometry & Grid Lines (Morphological Filters)                                │
│ ├─ Branch 3: Arrowheads & Dimension Pointers (Hit-or-Miss)                                       │
│ └─ Branch 4: Part Body Contours & Hatching (Connected Components)                                │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ STAGE 2: Multi-Stream AI Ingestion on Branch 1                                                   │
│ ├─ Stream A: High-Res Multi-Pass PaddleOCR (0° Upright + 90° CCW Passes)                         │
│ └─ Stream B: CAD YOLO11 Deep Learning Annotation & GD&T Detector                                 │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ STAGE 3: Zero-Duplicate Spatial NMS & Composite Callout Merger                                   │
│ ├─ Spatial IoU & Proximity-based Parent-Child Token Fusion                                       │
│ └─ Multi-box Callout Aggregation (e.g., '4X M6x1.0 - 6H ↧ 12')                                   │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ STAGE 4: Engineering Semantics & Tolerance Limits Parser                                         │
│ ├─ ASME Y14.5 / ISO 1101 GD&T Feature Control Frames ([ ⌖ | ⌀ 0.05 Ⓜ | A | B | C ])              │
│ ├─ Dimension Categories: Linear, Diameter (⌀), Radius (R), Thread (M), Angle (°), Chamfer        │
│ └─ Tolerance Limits Calculation: Nominal, Upper Tol, Lower Tol, Min Limit, Max Limit             │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ STAGE 5: Non-Occluding Auto-Ballooning & Multi-Format Reporting                                  │
│ ├─ Collision-Free Deterministic Balloon Placement (①, ②, ③...) with Leader Lines                 │
│ ├─ Visual Layers: Auto-Ballooned Drawing & Color-Coded OCR Annotated Image                       │
│ └─ Exports: AS9102 Form 3 CSV, JSON Report, High-Res PNGs, 9-Page Layer PDF Pack                 │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ STAGE 6 & 7: REST API Backend (FastAPI) & Interactive Glassmorphism Web Frontend                 │
│ ├─ High-DPI Pan/Zoom Canvas with 8-Layer Switcher & Mini-Map                                     │
│ ├─ AS9102 FAI Inspection Table with Live Measurement Inputs & Real-Time PASS/FAIL Validation     │
│ ├─ Bill of Materials (BOM) & Spatial Component-Tag Association Engine                             │
│ ├─ QA Diagnostics (Unmatched Orphan Tags & Untagged Symbols Log)                                  │
│ └─ Drag-and-Drop Blueprint Uploader with 5-Step Pipeline Animation                               │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Directory Structure & Key Files

```
c:/Ace-Projects/optimus-P&ID/optimus-P&ID-currentversion/
│
├── .venv/                         # Python 3.11 virtual environment
├── downloads/                     # Export directory for all master layers and inspection reports
│   ├── {id}_auto_ballooned.png    # High-resolution drawing with inspection balloons
│   ├── {id}_ocr_annotated.png     # Color-coded category inspection layer
│   ├── {id}_branch_1_text.png     # Branch 1: Extracted text & symbols
│   ├── {id}_branch_2_lines.png    # Branch 2: Extracted lines & grids
│   ├── {id}_branch_3_arrows.png   # Branch 3: Extracted arrowheads
│   ├── {id}_branch_4_contours.png # Branch 4: Extracted part body & hatching
│   ├── {id}_grayscale.png         # Enhanced master grayscale image
│   ├── {id}_black_and_white.png   # Binarized master black & white image
│   ├── {id}_multi_branch_layers.pdf # 9-Page complete PDF layer package
│   ├── {id}_inspection_report.json  # Full parsed GD&T characteristic dataset
│   └── {id}_inspection_report.csv   # AS9102 Form 3 inspection characteristic table
│
├── frontend/                      # Production Web Application
│   ├── index.html                 # Semantic HTML5 layout with glassmorphism design
│   ├── styles.css                 # Dark-mode design system, CSS tokens, ASME FCF boxes
│   └── app.js                     # High-DPI canvas engine, pan/zoom, FAI table sync
│
├── branch-binary-tailed/          # Standalone CAD 4-Branch Layer Extraction Engine (Tiled Rendering)
├── branch_binary_tailed.py        # Python bridge module exposing branch-binary-tailed functions
├── ballooning_engine.py           # Auto-ballooning renderer, collision avoidance, FAI exports
├── deduplication.py               # Spatial NMS, zero-duplicate engine, composite callout merger
├── engineering_parser.py          # Engineering semantics, tolerances, GD&T, fits, thread parser
├── ocr_engine.py                  # Multi-pass PaddleOCR (0° + 90°) with DBNet
├── yolo_detector.py               # CAD YOLO11 GD&T deep learning model wrapper
├── main.py                        # Multi-page orchestration, integrated branch pipeline & CLI entrypoint
├── server.py                      # FastAPI REST backend & static web server
├── verify_integrated_pipeline.py  # Automated integration tests & validation suite
└── DOCUMENTATION.md               # Complete technical documentation (this file)
```

---

## 3. Core Modules & Technical Specifications

### 3.1 4-Branch Semantic Layer Extraction & Tiled Rendering (`branch-binary-tailed` / `main.py`)
Stage 1 is powered by the integrated `branch-binary-tailed` engine (accessed via `branch_binary_tailed.py`):

1. **Unified Master Canvas Tiled Rendering (`render_pdf_page_tiled`)**:
   - Supports massive CAD canvas resolutions up to 12,000px at native 300 DPI without RAM exhaustion.
   - Tiles drawings into memory-efficient patches (default 2500px), rendering vector clips with zero seam artifacts.
   - Direct extraction from original PDF color channels: preserves colored CAD lines (yellow, cyan, green) without washout.
   - Generates Master Grayscale with chromatic contrast and direct canvas-ready Black & White.
2. **Artifact Cleaners**:
   - `clean_scanner_margins()`: Removes dark scanner bands and book spine gutters along margins without clipping drawing geometry.
   - `clean_boundary_artifacts()`: Cleans perimeter margin artifacts.
3. **The 4 Semantic Branches (`extract_branches`)**:
   - **Branch 1 (Text & Symbols)**: Isolates alphanumeric text, tolerances, GD&T symbols, and notes using stroke-width filtering and topological masks with anti-aliasing.
   - **Branch 2 (Linear Geometry & Grids)**: Isolates long continuous lines, dimension lines, and grid borders using directional morphological kernels and arrowhead-anchored witness line association.
   - **Branch 3 (Arrowheads & Pointers)**: Identifies arrowhead triangles and leader tips using oriented bounding box analysis, convexity ratio, minimum enclosing triangle, and asymmetric centroid shift.
   - **Branch 4 (Part Body & Contours)**: Purified residual mask extracting thick object outlines, cross-sections, and hatching patterns.

---

### 3.2 AI OCR & YOLO GD&T Ingestion (`ocr_engine.py`, `yolo_detector.py`)

1. **Multi-Pass PaddleOCR Engine (`ocr_engine.py`)**:
   - Operates strictly on **Branch 1 (Text & Symbols)** to eliminate false positive background line detections.
   - **Pass 1 (0° Upright)**: Detects standard horizontal dimensions and notes.
   - **Pass 2 (90° CCW Rotated)**: Rotates image by 90° counter-clockwise to detect vertical dimensions, leader notes, and side callouts with high accuracy.
   - Merges detections by transforming bounding coordinates back to the original image coordinate frame.

2. **P&ID & CAD YOLO Model (`yolo_detector.py`)**:
   - Consumes pre-trained P&ID YOLO weights (`models/best.pt`) fine-tuned for engineering diagrams and P&ID schematics.
   - Detects process equipment and components: Tanks, Pumps, Heat Exchangers, Valves, Reactors, Instruments, and Motors, in addition to GD&T feature frames.
   - Extracts bounding boxes and classification confidence scores with multi-tile high-resolution support.

---

### 3.3 Zero-Duplicate Spatial NMS & Composite Merger (`deduplication.py`)

Raw OCR often splits a single engineering callout into disjointed tokens (e.g. `"4X"`, `"M6x1.0"`, `"- 6H"`, `"↧ 12"`). Additionally, YOLO and PaddleOCR may detect overlapping bounding boxes.

1. **Spatial Non-Maximum Suppression (NMS)**:
   - Evaluates Intersection over Union (IoU) and containment ratio:
     - `IoU(A, B) = Area(A ∩ B) / Area(A ∪ B)`
     - `Overlap(A, B) = Area(A ∩ B) / min(Area(A), Area(B))`
   - Merges duplicates when `IoU >= 0.25` or `Overlap >= 0.40`.
2. **Proximity-Based Parent-Child Merger**:
   - Calculates horizontal and vertical gaps between adjacent text boxes.
   - Joins spatially aligned tokens into coherent composite callout strings while preserving reading order.

---

### 3.4 Engineering Semantics & Tolerance Parser (`engineering_parser.py`)

Transforms raw string detections into structured, ASME Y14.5 / ISO 1101 compliant metrology data:

| Category | Raw OCR Input | Parsed Cleaned Text | Nominal | Upper Tol | Lower Tol | Min Limit | Max Limit | Units |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **LINEAR** | `4.50.1` | `4.5 ±0.1` | `4.5` | `+0.1` | `-0.1` | `4.4` | `4.6` | `mm` |
| **DIAMETER** | `D26.950.03` | `⌀ 26.95 ±0.03` | `26.95` | `+0.03` | `-0.03` | `26.92` | `26.98` | `mm` |
| **RADIUS** | `R12.5+0.2/-0.1` | `R 12.5 +0.2/-0.1` | `12.5` | `+0.2` | `-0.1` | `12.4` | `12.7` | `mm` |
| **GDT** | `SYM 0.05 A` | `[ ⌯ \| 0.05 \| A ]` | `0.05` | `null` | `null` | `0.0` | `0.05` | `mm` |
| **THREAD** | `M10x1.5-6H` | `M10x1.5-6H` | `10.0` | `null` | `null` | `10.0` | `10.0` | `mm` |
| **ANGLE** | `45° ± 0.5°` | `45° ± 0.5°` | `45.0` | `+0.5` | `-0.5` | `44.5` | `45.5` | `deg` |
| **CHAMFER** | `2 X 45°` | `2 x 45°` | `2.0` | `null` | `null` | `2.0` | `2.0` | `mm` |

- **Limit Calculations**:
  - `Min Limit = Nominal + Lower Tolerance`
  - `Max Limit = Nominal + Upper Tolerance`

---

### 3.5 Auto-Ballooning Engine (`ballooning_engine.py`)

1. **Non-Occluding Collision Avoidance**:
   - Searches 8 radial compass directions (N, NE, E, SE, S, SW, W, NW) at incremental radii around each characteristic bounding box.
   - Evaluates pixel density in the binary drawing mask to ensure balloons are placed in clean whitespace without covering drawing lines or text.
2. **Leader Line Routing**:
   - Connects the balloon center `(x_b, y_b)` to the bounding box anchor `(x_c, y_c)` using a dashed leader line.
3. **Visual Rendering**:
   - Renders filled circular badges with sequential balloon numbers (①, ②, ③...).
   - Exports the `*_auto_ballooned.png` master drawing and `*_ocr_annotated.png` color-coded inspection layer.

---

### 3.6 REST API Backend (`server.py`)

Built with **FastAPI** and **Uvicorn**, providing endpoints for full-stack integration:

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check & service status |
| `GET` | `/api/documents` | List all available drawings, metadata, and processing state |
| `GET` | `/api/document/{doc_id}` | Full JSON inspection report, characteristics, and layer URLs |
| `GET` | `/api/layer/{doc_id}/{layer}` | Stream high-res PNG image layer (`grayscale`, `branch_1_text`, `auto_ballooned`, etc.) |
| `GET` | `/api/download/{doc_id}/{type}` | Download file (`csv`, `json`, `ballooned_png`, `ocr_png`, `pdf`) |
| `POST` | `/api/upload` | Upload blueprint, execute 5-stage pipeline, return FAI report |
| `POST` | `/api/process/{doc_id}` | Trigger pipeline processing on existing workspace file |
| `POST` | `/api/measurements/{doc_id}` | Persist measured inspection values & auto-evaluate Pass/Fail |

---

### 3.7 Interactive Web Frontend (`frontend/`)

1. **Design System & Aesthetics (`styles.css`)**:
   - Dark glassmorphism with HSL color tokens (`#080c14` canvas, `rgba(14, 21, 37, 0.82)` panels with backdrop-blur 18px).
   - Google Fonts: `Outfit` (Headings), `Inter` (UI elements), `JetBrains Mono` (Dimensions, GD&T, and tolerances).
2. **Interactive Canvas 2D Engine (`app.js`)**:
   - High-DPI canvas renderer with hardware-accelerated pan & zoom.
   - Layer pill bar switching across all 8 layers.
   - Interactive balloon hit-testing with hover tooltips and click-to-focus animation.
   - Mini-map bird's-eye navigator.
3. **AS9102 First Article Inspection (FAI) Table**:
   - Dynamic table synced bidirectionally with the drawing canvas.
   - Category filter pills (`Linear`, `Diameter`, `Radius`, `GD&T`, `Thread`, `Angle`).
   - Live measurement inputs with instant tolerance limit validation (Green `PASS` / Red `FAIL`).
   - Summary statistics footer (Total, Passed, Failed, Pending, Progress %).
4. **Bill of Materials (BOM) & QA Diagnostics Tabs**:
   - P&ID Component-Tag Spatial Association with ISA 5.1 taxonomy classification.
   - Aggregated Bill of Materials inventory with CSV & JSON export.
   - QA Diagnostics identifying unmatched orphan OCR tags and untagged symbols.
5. **Blueprint Uploader & Export Suite**:
   - Drag-and-drop file upload modal with 5-stage progress animation.
   - Export dropdown for CSV, JSON, PNG, and 9-Page PDF Pack.

---

## 4. Verification & Validation Results

The integrated suite was validated against standard aerospace & mechanical engineering test drawings:

| Drawing Name | Type | Dimensions | Characteristics | GD&T / Tolerances Detected | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`1.pdf`** | Vector CAD PDF | 3600 x 2546 | **82** | ± Tolerances, ⌀ Diameters, ASME GD&T Frames | **Verified** |
| **`8.pdf`** | Complex CAD Blueprint | 3600 x 2546 | **130** | Multi-Pass OCR, YOLO Annotations, Thread specs | **Verified** |
| **`324.jpg`** | High-Res Raster Scan | 4960 x 3508 | **23** | Sauvola Binarization, Linear & Angle Callouts | **Verified** |
| **`3b.jpg`** | Mechanical Part Scan | 4000 x 2828 | **39** | Chamfers, Radii, Gutter Margin Cleaning | **Verified** |
| **`Test2.pdf`** | Vector CAD Drawing | 3600 x 2546 | **43** | Position & Runout GD&T, Fits (H7) | **Verified** |
| **`f2.jpg`** | Mechanical Component | 3500 x 2475 | **14** | Diameters, Hole Patterns, Linear Tolerances | **Verified** |

---

## 5. Quick Start Guide

### 5.1 Starting the Web Application Server
Run from the `optimus-P&ID-currentversion` directory:
```powershell
cd "e:\Dhanush\project-completed\OptiMES P&ID ( Finished Product )"
.\.venv\Scripts\python.exe server.py
```
Open your browser and navigate to:
```
http://127.0.0.1:7500
```

### 5.2 Running the Command-Line Pipeline on a Drawing
To run the automated extraction, OCR, auto-ballooning, and report generation directly from the terminal:
```powershell
cd "e:\Dhanush\project-completed\OptiMES P&ID ( Finished Product )"
.\.venv\Scripts\python.exe main.py 8.pdf
```
*(With interactive GUI viewer preview)*:
```powershell
.\.venv\Scripts\python.exe main.py 8.pdf --gui
```

### 5.3 Running the Automated Test Suite
To verify all pipeline modules and output integrity:
```powershell
.\.venv\Scripts\python.exe verify_integrated_pipeline.py
```

---

## 6. Output Artifact Specifications

Whenever a drawing is processed (e.g. `1.pdf`), the following master assets are generated in `downloads/`:

1. **`1_inspection_report.json`**:
   - Complete machine-readable dataset containing image dimensions, total count, bounding boxes `[x, y, w, h]`, balloon centers `{x, y}`, nominal values, upper/lower tolerances, min/max limits, GD&T feature control frames, units, and confidence scores.
2. **`1_inspection_report.csv`**:
   - Standard **AS9102 Form 3 / ISO 9001** compatible spreadsheet with columns: Balloon Number, Characteristic Type, Drawing Callout, Nominal Value, Upper Tolerance, Lower Tolerance, Min Limit, Max Limit, Units, Quantity, Measured Value, and Status.
3. **`1_auto_ballooned.png`**:
   - High-resolution lossless master drawing annotated with non-occluding, sequentially numbered inspection balloons and leader pointer lines.
4. **`1_ocr_annotated.png`**:
   - High-resolution drawing with color-coded bounding boxes categorized by characteristic type.
5. **`1_multi_branch_layers.pdf`**:
   - Comprehensive 9-page vector-raster PDF layer pack containing:
     - Page 1: Branch 1 (Text & Symbols)
     - Page 2: Branch 2 (Lines & Grids)
     - Page 3: Branch 3 (Arrowheads & Pointers)
     - Page 4: Branch 4 (Contours & Hatching)
     - Page 5: Master Grayscale Drawing
     - Page 6: Master Black & White Binarized Drawing
     - Page 7: OCR Annotated Inspection Layer
     - Page 8: Auto-Ballooned Master Inspection Drawing
     - Page 9: Inspection Summary Sheet
