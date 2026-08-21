# CadOCR & Auto-Ballooning FAI Suite

> Automated CAD & Engineering Drawing Analysis, 4-Branch Layer Extraction, YOLO GD&T Recognition, Auto-Ballooning, and AS9102 First Article Inspection Reporting with an Interactive Web Application.

---

## 📁 Organized Project Structure

```
owncode-completed/
│
├── frontend/                     # Interactive Single-Page Web Application
│   ├── index.html                # Modern semantic HTML5 glassmorphic UI
│   ├── styles.css                # Dark-mode design system & ASME GD&T frames
│   └── app.js                    # Canvas 2D engine, pan/zoom, interactive balloons & metrology
│
├── models/                       # Deep Learning Model Weights & Checkpoints
│   ├── yolo11_gdt.pt             # CAD YOLO11 GD&T annotation detector
│   └── yolo11n.pt                # Base YOLO nano object detection model
│
├── samples/                      # Raw Blueprint Input Drawings (.pdf, .jpg, .png)
│   ├── 1.pdf                     # Vector CAD Drawing
│   ├── 8.pdf                     # Complex CAD Blueprint
│   ├── 9.pdf                     # Standard CAD Drawing
│   ├── 11.png                    # Blueprint scan
│   ├── 24.jpg                    # High-Res Component Scan
│   ├── 43.jpg                    # Part Drawing Image
│   ├── 324.jpg                   # High-Res Blueprint Scan
│   ├── 3b.jpg                    # Mechanical Component Drawing
│   ├── NumberTest1B.pdf          # Test CAD Blueprint
│   ├── f2.jpg                    # Part Outline Image
│   └── Test2.pdf                 # Vector CAD Blueprint
│
├── downloads/                    # Generated Inspection Assets & AS9102 Reports
│   ├── *_auto_ballooned.png      # High-resolution drawing with numbered balloons
│   ├── *_ocr_annotated.png       # Color-coded characteristic boxes
│   ├── *_branch_{1..4}_*.png     # 4-Branch semantic master layers
│   ├── *_inspection_report.json  # Full parsed GD&T characteristic dataset
│   ├── *_inspection_report.csv   # AS9102 Form 3 inspection characteristic sheet
│   └── *_multi_branch_layers.pdf # Complete 9-page PDF master layer pack
│
├── tests/                        # Automated Unit Tests & Diagnostic Scripts
│   ├── verify_integrated_pipeline.py  # End-to-end pipeline verification test
│   ├── test_pipeline.py               # Downstream OCR & Ballooning test
│   ├── test_pipeline_verify.py        # Characteristic integrity checker
│   └── test_screenshot_cases.py       # Callout parser unit test
│
├── main.py                       # 4-Branch semantic extraction pipeline & CLI runner
├── server.py                     # FastAPI REST API backend server
├── ocr_engine.py                 # Multi-pass PaddleOCR (0° + 90°) engine
├── yolo_detector.py              # CAD YOLO11 GD&T deep learning model wrapper
├── deduplication.py              # Zero-duplicate spatial NMS & composite callout merger
├── engineering_parser.py         # ASME Y14.5 GD&T, fits, thread & tolerance parser
├── ballooning_engine.py          # Collision-free auto-ballooning & report generator
├── engineering_dict.txt          # Engineering terms dictionary
├── requirements.txt              # Production dependency specifications
├── .gitignore                    # Version control exclusion rules
├── DOCUMENTATION.md              # Complete technical documentation
└── README.md                     # Project overview & quick start guide
```

---

## 🚀 Quick Start Guide

### 1. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 2. Launch the Interactive Web Application & REST API
```powershell
cd "c:\Ace-Projects\pass-P1 - Copy\owncode-completed"
.\.venv\Scripts\python.exe server.py
```
Open **`http://127.0.0.1:8008`** in your browser.

### 3. Run Command-Line Pipeline on any Sample Drawing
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
