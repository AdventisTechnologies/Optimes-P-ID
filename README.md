# Optimus P&ID - CadOCR & Auto-Ballooning FAI Suite

> Automated CAD & Engineering Drawing Analysis, 4-Branch Layer Extraction, YOLO GD&T Recognition, Auto-Ballooning, and AS9102 First Article Inspection Reporting with an Interactive Web Application.

---

## 📁 Organized Project Structure

```
optimes_p&id/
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
├── outputs/                      # Runtime Debug Layers & Visual Artifacts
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

## 🚀 Quick Start Guide

### 1. Launch Backend API & Web Application
```powershell
# Navigate to the project folder
cd optimes_p&id
.\.venv\Scripts\python.exe server.py
```
Open **`http://127.0.0.1:8008`** (or Live Server **`http://127.0.0.1:5500`**) in your browser.

### 2. Run Command-Line Pipeline on any Sample Drawing
```powershell
.\.venv\Scripts\python.exe main.py samples/8.pdf
```
*(With interactive GUI viewer preview)*:
```powershell
.\.venv\Scripts\python.exe main.py samples/8.pdf --gui
```

### 3. Run Automated Tests
```powershell
.\.venv\Scripts\python.exe tests/verify_integrated_pipeline.py
```

---

## 📚 Technical Documentation

For in-depth architectural details, pipeline flowcharts, algorithm specifications, and API endpoints, refer to [DOCUMENTATION.md](DOCUMENTATION.md).