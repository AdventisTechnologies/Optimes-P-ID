# Optimus P&ID - CadOCR & Auto-Ballooning FAI Suite

> Automated CAD & Engineering Drawing Analysis, 4-Branch Semantic Layer Extraction, YOLOv11 Component & GD&T Recognition, Collision-Free Auto-Ballooning, and AS9102 First Article Inspection Reporting with an Interactive Web Application.

---

## ⚡ Frequently Asked Commands (Quick Reference)

| Category | Command | Description |
| :--- | :--- | :--- |
| **⭐ [RUN PROJECT]** | `.\.venv\Scripts\python.exe server.py` *(or `py -3.12 server.py`)* | **Starts the FastAPI Backend & Web App UI on `http://127.0.0.1:7500`** |
| **⭐ [RUN PIPELINE]** | `.\.venv\Scripts\python.exe main.py samples/8.pdf` | **Runs full 4-Branch OCR & Auto-Ballooning on a blueprint** |
| **⭐ [GUI PREVIEW]** | `.\.venv\Scripts\python.exe main.py samples/8.pdf --gui` | **Runs pipeline and opens the interactive desktop layer viewer** |
| **⭐ [PAGE SELECT]** | `.\.venv\Scripts\python.exe main.py samples/Mam's_PID.pdf --pages 1` | **Processes specific sheet(s) of a multi-page drawing (`1`, `1-3`, `all`)** |
| **⭐ [FAST / NO-YOLO]** | `.\.venv\Scripts\python.exe main.py samples/8.pdf --no-yolo` | **Runs high-speed OCR & Ballooning without YOLO detector** |
| **⭐ [GENERATE BOM]** | `.\.venv\Scripts\python.exe scripts/generate_bom_categorized.py` | **Generates categorized Bill of Materials CSV & JSON for all drawings** |
| **⭐ [RUN TESTS]** | `.\.venv\Scripts\python.exe tests/test_database_api.py` | **Validates SQLite database isolation and REST API endpoints** |
| **⭐ [VERIFY PIPELINE]** | `.\.venv\Scripts\python.exe tests/verify_integrated_pipeline.py` | **Runs end-to-end integration verification test across sample CAD drawings** |
| **⭐ [DB RESYNC]** | `curl -X POST http://127.0.0.1:7500/api/db/sync` | **Scans and synchronizes all generated downloads into SQLite database** |

---

## 🚀 Running the Project (Step-by-Step)

### Prerequisites
- **Python**: Python 3.12 (64-bit recommended, compatible with PyTorch CUDA & PaddleOCR)
- **Virtual Environment**: `.venv` located in the `Optimes-P-ID/` folder

```powershell
# If setting up for the first time:
py -3.12 -m venv .venv --system-site-packages
.\.venv\Scripts\pip.exe install -r requirements.txt
```

---

### 1. Launch the Web Application & Backend Server ⭐

Navigate to the project root directory and start the server:

```powershell
# 1. Navigate to project directory
cd Optimes-P-ID

# 2. Launch the backend server
.\.venv\Scripts\python.exe server.py
# (Alternative without venv activate: py -3.12 server.py)
```

Once launched, open your web browser at:
👉 **[http://127.0.0.1:7500](http://127.0.0.1:7500)**

---

### 🔐 Hierarchical Role-Based Access System

The web platform features an enterprise role-based login system (A.D.V.S - Automated Drawing Validation System):

| Role | Username | Password | Dedicated Landing View | Permissions & Capabilities |
| :--- | :--- | :--- | :--- | :--- |
| **Originator** | `Originator` | `123` | **Originator Portal** (Document Ingestion Page) | • Fills metadata form (Discipline, Doc ID, Revision, Originator, Reviewer, Manager)<br>• Uploads Technical Datasheet & Checklist PDF (using `Asserts.svg`)<br>• Imports P&ID PDF to trigger multi-page OCR, YOLO, & auto-ballooning pipeline |
| **Reviewer** | `Reviewer` | `123` | **Main P&ID Inspection Platform** | • Full inspection & BOM viewing across all sheets<br>• Layer toggles (OCR, YOLO, Auto-Ballooning, Lines, Text)<br>• CSV/JSON export & component search<br>• **Import feature is strictly hidden & disabled** |
| **Manager** | `Manager` | `123` | **Main P&ID Inspection Platform** | • Full inspection & BOM viewing across all sheets<br>• **Approve Drawing** action & sign-off workflow<br>• **Import feature is strictly hidden & disabled** |

*Direct URL Parameters for Testing:*
- Login Screen: `http://127.0.0.1:7500/?role=login`
- Originator Page: `http://127.0.0.1:7500/?role=originator`
- Reviewer View: `http://127.0.0.1:7500/?role=reviewer`
- Manager View: `http://127.0.0.1:7500/?role=manager`

#### Server Features:
- **Interactive UI**: Pan, zoom, inspect bounding boxes, click balloons, and view GD&T metrology data.
- **REST APIs**: Full OpenAPI docs available at `http://127.0.0.1:7500/docs`.
- **Real-Time Processing**: Upload and balloon drawings directly through the web interface.

---

### 2. Run the Command-Line Pipeline on Blueprint Drawings ⭐

The command-line pipeline executes vector CAD rendering, 4-Branch semantic separation, PaddleOCR, YOLO component detection, spatial deduplication, collision-free balloon placement, and AS9102 inspection report generation.

#### A. Standard Processing (Headless)
```powershell
.\.venv\Scripts\python.exe main.py samples/8.pdf
```
*Outputs generated in `downloads/`:*
- `8_page_1_auto_ballooned.png`: High-resolution drawing with numbered balloons ①, ②, ③...
- `8_page_1_ocr_annotated.png`: Color-coded inspection characteristic bounding boxes.
- `8_page_1_branch_1_text.png`: Isolated text & tag semantic layer.
- `8_inspection_report.json`: Structured GD&T & characteristic dataset.
- `8_inspection_report.csv`: AS9102 Form 3 inspection characteristic sheet.

#### B. Processing with Desktop Interactive Layer Viewer (`--gui`) ⭐
```powershell
.\.venv\Scripts\python.exe main.py samples/8.pdf --gui
```
When the window opens, use the following interactive hotkeys:
- **`1`** : View Branch 1 (Text & Symbol Layer)
- **`2`** : View Branch 2 (Linear Geometry & Grid Lines)
- **`3`** : View Branch 3 (Arrowhead & Pointer Layer)
- **`4`** : View Branch 4 (Part Body & Hatching Contours)
- **`G`** : View Master Grayscale Drawing
- **`B`** : View Master Binarized Black & White Drawing
- **`O`** : View OCR Annotated Layer
- **`A`** : View Auto-Ballooned Inspection Drawing
- **`Q`** / **`ESC`** : Exit Viewer

#### C. Multi-Page Document Page Selection (`--pages`) ⭐
```powershell
# Process only page 1
.\.venv\Scripts\python.exe main.py samples/Mam's_PID.pdf --pages 1

# Process a range of pages (e.g. pages 1 to 3)
.\.venv\Scripts\python.exe main.py samples/4.pdf --pages 1-3

# Process specific individual pages
.\.venv\Scripts\python.exe main.py samples/4.pdf --pages 1,2,5
```

#### D. Fast OCR-Only Mode (`--no-yolo`)
Disables deep learning YOLO model inference for rapid text-only extraction:
```powershell
.\.venv\Scripts\python.exe main.py samples/8.pdf --no-yolo
```

#### E. Custom DPI & Output Folder
```powershell
.\.venv\Scripts\python.exe main.py samples/8.pdf --dpi 300 --output-dir downloads
```

---

### 3. Frequently Used Utility & Export Commands ⭐

#### A. Generate Categorized Bill of Materials (BOM)
Extracts and classifies all equipment, valves, instruments, piping lines, and drawing notes into industry-standard tables:
```powershell
.\.venv\Scripts\python.exe scripts/generate_bom_categorized.py
```
*Outputs written to `exports/database_ready/`:*
- `bill_of_materials_all.csv`
- `bill_of_materials_all.json`

#### B. Synchronize Database with Downloads
Reads all inspection reports in `downloads/` and synchronizes them into the SQLite database:
```powershell
# Via REST API:
curl -X POST http://127.0.0.1:7500/api/db/sync

# Or via Python direct call:
.\.venv\Scripts\python.exe -c "import database; print(database.sync_all_existing_data())"
```

#### C. Export Hierarchical JSON
Exports document hierarchy (Document ➔ Sheets ➔ Objects ➔ Dimensions & Tolerances):
```powershell
.\.venv\Scripts\python.exe -c "import database; database.export_hierarchical_json('exports/database_ready/hierarchical_documents_all.json')"
```

---

### 4. Running Verification Tests ⭐

Run automated unit and integration tests to ensure system integrity:

```powershell
# Test 1: Verify SQLite Database isolation, object queries, and REST endpoints
.\.venv\Scripts\python.exe tests/test_database_api.py

# Test 2: Verify End-to-End Integrated OCR + YOLO + Auto-Ballooning Pipeline
.\.venv\Scripts\python.exe tests/verify_integrated_pipeline.py

# Test 3: Verify characteristic parsing and GD&T extraction integrity
.\.venv\Scripts\python.exe tests/test_pipeline_verify.py
```

---

## 📁 Organized Project Structure

```
Optimes-P-ID/
│
├── frontend/                     # Interactive Single-Page Web Application
│   ├── index.html                # Modern semantic HTML5 glassmorphic UI
│   ├── styles.css                # Dark-mode design system & ASME GD&T frames
│   ├── index.css                 # Global stylesheets and layout styling
│   ├── app.js                    # Canvas 2D engine, pan/zoom, interactive balloons & metrology
│   └── assets/                   # Optimized icons, SVGs, and vector design elements
│
├── docs/                         # Engineering Documentation & Design References
│   ├── OptiMES_PID_Process_Flow_Documentation.docx  # Full project process flow document
│   ├── architecture/             # Pipeline diagrams, architecture specs, and HTML walk-throughs
│   └── design_specs/             # UI wireframes, import popup assets, and validation screen references
│
├── models/                       # Deep Learning Model Weights & Checkpoints
│   ├── best.pt                   # Trained YOLO11 P&ID component detector
│   ├── last.pt                   # Checkpoint weights
│   ├── yolo11n.pt                # Base YOLO nano model
│   └── data.yaml                 # P&ID classes & dataset configuration
│
├── samples/                      # Raw Blueprint Input Drawings (.pdf, .jpg, .png)
│   ├── *.pdf                     # Multi-page P&ID diagrams and vector CAD blueprints
│   └── *.png, *.jpg              # Sample raster scans and component drawings
│
├── downloads/                    # Generated Inspection Assets & AS9102 Reports
│   ├── *_auto_ballooned.png      # High-resolution drawing with numbered balloons
│   ├── *_ocr_annotated.png       # Color-coded characteristic boxes
│   ├── *_branch_{1..4}_*.png     # 4-Branch semantic master layers
│   ├── *_inspection_report.json  # Full parsed GD&T characteristic dataset
│   ├── *_inspection_report.csv   # AS9102 Form 3 inspection characteristic sheet
│   └── *_multi_branch_layers.pdf # Complete multi-page PDF master layer pack
│
├── exports/                      # Database-ready and Enterprise Exports
│   └── database_ready/           # Categorized BOM CSVs, JSON datasets, and SQLite database
│
├── scripts/                      # Utility Scripts & Diagnostics
│   ├── generate_bom_categorized.py  # Automated BOM categorization script
│   └── find_symbols.py              # Symbol and GD&T balloon inspection utility
│
├── tests/                        # Automated Unit Tests & Verification Suites
│   ├── verify_integrated_pipeline.py  # End-to-end pipeline verification test
│   ├── test_pipeline.py               # Downstream OCR & Ballooning test
│   ├── test_pipeline_verify.py        # Characteristic integrity checker
│   ├── test_database_api.py           # Database and REST API endpoint validation
│   └── test_screenshot_cases.py       # Callout parser unit test
│
├── branch-binary-tailed/         # CAD 4-Branch Layer Extraction Subsystem
│
├── main.py                       # 4-Branch semantic extraction pipeline & CLI runner
├── server.py                     # FastAPI REST API backend server
├── database.py                   # SQLite database engine & CRUD endpoints
├── schema.sql                    # Relational schema definition for P&ID entities
├── ocr_engine.py                 # Multi-pass PaddleOCR (0° + 90°) engine
├── yolo_detector.py              # CAD YOLO11 GD&T deep learning model wrapper
├── deduplication.py              # Zero-duplicate spatial NMS & composite callout merger
├── engineering_parser.py         # ASME Y14.5 GD&T, fits, thread & tolerance parser
├── ballooning_engine.py          # Collision-free auto-ballooning & report generator
├── pid_association.py            # P&ID Component-Tag Spatial Association & Taxonomy Engine
├── branch_binary_tailed.py       # CAD 4-Branch extraction bridge module
├── engineering_dict.txt          # Engineering terms dictionary
├── requirements.txt              # Production dependency specifications
├── .gitignore                    # Version control exclusion rules
├── DOCUMENTATION.md              # Complete technical documentation
└── README.md                     # Project overview & quick start guide
```

---

## 📚 Technical Documentation

For in-depth architectural details, pipeline flowcharts, algorithm specifications, and API endpoints, refer to [DOCUMENTATION.md](DOCUMENTATION.md).
