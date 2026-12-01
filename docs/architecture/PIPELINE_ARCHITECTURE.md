# End-to-End Pipeline Architecture & Sector Flow

> **Project:** Engineering Drawing CAD/P&ID Decomposition, AI Vision & Auto-Ballooning FAI Suite  
> **Tech Stack:** Python 3.11 · PyMuPDF · OpenCV · PaddleOCR · Ultralytics YOLOv8 · FastAPI · Vanilla HTML5/Canvas 2D

### Visual Diagrams:
* **High-Res PNG Diagram:** [architecture_diagram.png](file:///c:/Users/heman/Desktop/autocad%20-%20Copy/architecture_diagram.png)
* **Vector SVG Diagram:** [architecture_diagram.svg](file:///c:/Users/heman/Desktop/autocad%20-%20Copy/architecture_diagram.svg)
* **Interactive Web Blueprint:** [architecture_diagram.html](file:///c:/Users/heman/Desktop/autocad%20-%20Copy/architecture_diagram.html)

---

## 1. Pipeline Flowchart

```mermaid
flowchart TD
    A["Raw Input (PDF / CAD / Scanned Blueprint)"] --> B["Sector 1: Ingestion & Multi-Branch Decomposition (main.py)"]

    subgraph S1 ["Sector 1: 4-Branch Semantic Separation"]
        B --> B1["Branch 1: Text & Symbol Layer"]
        B --> B2["Branch 2: Linear Geometry & Grid Lines"]
        B --> B3["Branch 3: Arrowhead & Pointer Layer"]
        B --> B4["Branch 4: Part Body & Contours Layer"]
        B --> B5["Master Grayscale & Clean Binary"]
    end

    subgraph S2 ["Sector 2: Parallel AI Vision Extraction"]
        B1 --> C1["Stream A: Multi-Pass PaddleOCR\n• 0° Horizontal Callouts\n• 90° CCW Vertical Callouts\n(ocr_engine.py)"]
        A --> C2["Stream B: P&ID YOLO Deep Learning\n• Ingests Master Original Document Image\n• Tiled High-Resolution Inference\n• Equipment & Symbol Detection\n(yolo_detector.py / models/last.pt & best.pt)"]
    end

    C1 --> D["Sector 3: Zero-Duplicate Spatial NMS & Callout Fusion (deduplication.py)"]
    C2 --> D

    D --> E["Sector 4: Engineering & Semantic Parsing (engineering_parser.py)"]

    subgraph S5 ["Sector 5: Visual Rendering Engines"]
        E --> F1["Auto-Ballooning Engine (ballooning_engine.py)\n• Non-colliding ①, ②, ③ badges\n• Anti-occlusion leader lines"]
        E --> F2["OCR Badge Overlay (ballooning_engine.py)\n• Color-coded category tags"]
        C2 --> F3["YOLO Detection Renderer (yolo_detector.py)\n• P&ID bounding boxes\n• Class badges & confidence %"]
    end

    subgraph S6 ["Sector 6: Export & Packaging Hub"]
        F1 --> G1["output_auto_ballooned.png"]
        F2 --> G2["output_ocr_annotated.png"]
        F3 --> G3["output_yolo_annotated.png"]
        E --> G4["AS9102 Form 3 CSV Table"]
        E --> G5["Complete JSON Inspection Dataset"]
        B1 & B2 & B3 & B4 & F1 & F2 & F3 --> G6["10-Page Multi-Branch PDF Layer Pack"]
    end

    subgraph S7 ["Sector 7: REST API & Interactive UI"]
        G1 & G2 & G3 & G4 & G5 & G6 --> H["FastAPI Backend (server.py)"]
        H --> I["Web Frontend (frontend/index.html & app.js)\n• Pan/Zoom High-DPI Canvas\n• Dynamic Layer Switcher\n• Digital Caliper Metrology Logging"]
    end
```

---

## 2. Sector-by-Sector Technical Breakdown

### Sector 1: Ingestion & Multi-Branch Decomposition (`main.py`)
* **Primary Role:** Non-destructive separation of blueprint ink into 4 distinct semantic visual branches.
* **Input:** Raw Vector PDF or Scanned Raster Blueprint (`.pdf`, `.png`, `.jpg`).
* **Mechanism:**
  1. **Dynamic Resolution Upscaling:** Automatically scales the drawing so the primary edge reaches ~3600 px, guaranteeing high character density for OCR.
  2. **Topological Ink boost:** Cleans noise and enhances faint CAD vector lines.
  3. **Connected Components & Morphological Filtering (`extract_branches`):**
     * **Branch 1 (Text & Symbols):** Isolates characters, numbers, and symbols based on font bounding-box aspect ratios and ink density.
     * **Branch 2 (Linear Geometry):** Isolates border frames, title blocks, table grids, dimension lines, and witness extension lines using linear structuring kernels.
     * **Branch 3 (Arrowheads & Pointers):** Extracts line-terminating triangular and chevron arrowheads.
     * **Branch 4 (Part Body & Contours):** Extracts the core physical part body and hatching patterns by subtracting text, arrows, and dimension grids from raw drawing ink.
* **Outputs:** 
  * `branches["text"]`
  * `branches["lines"]`
  * `branches["arrows"]`
  * `branches["contours"]`
  * Master Grayscale (`gray_img`) & Binarized Image (`bw_img`)

---

### Sector 2: Parallel AI Vision Extraction (`ocr_engine.py`, `yolo_detector.py`)
* **Primary Role:** Simultaneous optical character recognition and deep-learning symbol/equipment detection.

#### Stream A: Multi-Pass PaddleOCR (`ocr_engine.py`)
* Operates strictly on **Branch 1 (Text & Symbols)** to prevent background CAD lines from producing false positive character reads.
* **Pass 1 (0° Upright):** Scans horizontally for standard dimensions, tolerances, thread callouts, and notes.
* **Pass 2 (90° CCW Rotated):** Rotates canvas 90° counter-clockwise to accurately ingest vertical dimensions, height callouts, and rotated leader lines.
* **Coordinate Inversion:** All rotated bounding boxes and polygon contours are mathematically transformed back to the master 0° coordinate space.

#### Stream B: Pre-Trained P&ID YOLO Model (`yolo_detector.py`, `models/best.pt`, `models/last.pt`)
* **Original Document Ingestion:** Directly ingests the **Master Original Document Image** (`original_img` / `gray_img`) rather than isolated branch images, preserving full structural context, spatial relationships, and equipment outlines.
* **Multi-Tile High-Resolution Inference:** On large sheets ($>1280\text{ px}$), it slices the original image into $1024\times 1024$ patches with 128 px overlap.
* **Ensemble Weights:** Uses both configured weights (`last.pt` and `best.pt`) with spatial Non-Maximum Suppression (`iou_thresh=0.40`) to reduce overlapping detections. This heuristic cannot guarantee zero duplicates or zero missed detections.
* **Multi-Tile High-Resolution Inference:** On large sheets ($>1280\text{ px}$), it slices the image into $1024\times 1024$ patches with 128 px overlap.
* **Supported P&ID Classes:**
  1. `tank` $\rightarrow$ `EQUIPMENT`
  2. `pump` $\rightarrow$ `EQUIPMENT`
  3. `heat_exchanger` $\rightarrow$ `EQUIPMENT`
  4. `valve` $\rightarrow$ `VALVE`
  5. `reactor` $\rightarrow$ `EQUIPMENT`
  6. `instrument` $\rightarrow$ `INSTRUMENT`
  7. `motor` $\rightarrow$ `EQUIPMENT`

---

### Sector 3: Zero-Duplicate Spatial NMS & Fusion (`deduplication.py`)
* **Primary Role:** Unifies multi-stream detections and eliminates overlapping or fragmented bounding boxes.
* **Input:** Combined detections from PaddleOCR Pass 1, PaddleOCR Pass 2, and P&ID YOLO.
* **Mechanisms:**
  1. **Spatial Non-Maximum Suppression (NMS):** Evaluates Intersection-over-Union ($\text{IoU} \ge 0.25$) and containment inclusion ($\text{Overlap} \ge 0.40$).
  2. **Multi-Token Composite Merger:** Glues together adjacent OCR fragments into a single unified characteristic (e.g., merging `"4X"`, `"Ø10.5"`, and `"±0.1"` into `"4X Ø10.5 ±0.1"`).
  3. **Quality Score Arbitration:** Prioritizes valid engineering categories and high-confidence neural detections over isolated punctuation noise.

---

### Sector 4: Engineering & Semantic Parsing (`engineering_parser.py`)
* **Primary Role:** Converts normalized text and symbols into structured inspection metadata complying with ASME Y14.5 and ISO 1101 standards.
* **Extraction Targets:**
  * **Dimension Types:** `LINEAR`, `DIAMETER` (Ø), `RADIUS` (R), `THREAD`, `ANGLE` (°), `CHAMFER` (C), `EQUIPMENT`, `VALVE`, `INSTRUMENT`, `NOTE`.
  * **Nominal Values:** Numerical baseline value.
  * **Tolerance Limits:** Upper tolerance ($+$), Lower tolerance ($-$), Calculated minimum limit, Calculated maximum limit.
  * **Fit Classes & Threads:** ISO 286 tolerance fits (e.g. `H7`, `g6`), Metric threads (`M6x1.0`), Unified inch (`1/4-20 UNC`), Pipe threads (`NPT`).
  * **Quantities:** Multiplier count (`4X`, `6 HOLES`, `4 PLACES`).

---

### Sector 5: Visual Rendering Engines (`ballooning_engine.py`, `yolo_detector.py`)
* **Primary Role:** Renders high-contrast, publication-grade visual layers for review and quality inspection.
* **Outputs:**
  1. **Auto-Ballooned Drawing (`output_auto_ballooned.png`):**
     * Automatically stamps numbered inspection balloons (①, ②, ③...).
     * Employs vector clearance repulsion: calculates candidate placement coordinates outside dense ink zones and connects them via leader lines to avoid occluding part geometry.
  2. **OCR Annotated Layer (`output_ocr_annotated.png`):**
     * Draws color-coded bounding badges around recognized dimensions and text callouts according to their semantic category.
  3. **P&ID YOLO Detection Layer (`output_yolo_annotated.png`):**
     * Draws colored bounding boxes with high-contrast pill tags showing symbol names and detection confidence percentages (e.g., `VALVE 96%`, `PUMP 92%`).

---

### Sector 6: Export & Packaging Hub (`main.py`)
* **Primary Role:** Generates production-ready file artifacts in both workspace root and `./downloads/`.
* **Artifact Package:**
  * `output_auto_ballooned.png` & `{base_name}_auto_ballooned.png`
  * `output_ocr_annotated.png` & `{base_name}_ocr_annotated.png`
  * `output_yolo_annotated.png` & `{base_name}_yolo_annotated.png`
  * `{base_name}_inspection_report.json` (complete structured characteristic dataset).
  * `{base_name}_inspection_report.csv` (AS9102 Form 3 quality inspection table).
  * `{base_name}_multi_branch_layers.pdf` (10-Page Master PDF document containing all 4 semantic branches, Grayscale master, B&W master, OCR layer, Ballooned layer, and YOLO layer).

---

### Sector 7: REST API & Interactive UI (`server.py`, `frontend/`)
* **Primary Role:** Full-stack web client and API layer for real-time inspection, layer toggling, and metrology synchronization.
* **Backend (`server.py`):**
  * `GET /api/documents` — Lists drawings and their processed layer statuses.
  * `GET /api/document/{doc_id}` — Returns the full inspection report JSON.
  * `GET /api/layer/{doc_id}/{layer_name}` — Streams individual high-resolution PNG layers (`auto_ballooned`, `yolo_annotated`, `ocr_annotated`, `grayscale`, `branch_1_text`, etc.).
  * `GET /api/download/{doc_id}/{file_type}` — Downloads CSV, JSON, PNGs, or the 10-page layer pack PDF.
  * `POST /api/upload` & `POST /api/process/{doc_id}` — Triggers full pipeline execution.
  * `POST /api/measurements/{doc_id}` — Saves manual shop-floor caliper measurements and validates pass/fail status.
* **Frontend (`frontend/index.html`, `app.js`, `styles.css`):**
  * High-DPI pan/zoom canvas viewport.
  * Instant pill switcher for all image layers including the dedicated **YOLO Detection** view.
  * Interactive balloon clicking: selecting a balloon highlights its table row, and entering actual measurements updates live pass/fail status.
