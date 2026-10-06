# CAD 4-Branch Layer Extraction Engine (PyMuPDF)

High-performance engineering drawing and CAD blueprint processing pipeline that decomposes vector CAD PDFs and raster scans into four distinct semantic layers using **PyMuPDF** and Computer Vision algorithms.

---

## 📁 Project Structure

```
autocad/
│
├── samples/                      # Raw Blueprint Drawings (.pdf, .jpg, .png)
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
├── main.py                       # 4-Branch semantic extraction pipeline & CLI runner
├── requirements.txt              # Minimal dependency specifications (PyMuPDF, OpenCV, NumPy)
├── .gitignore                    # Version control exclusion rules
└── README.md                     # Project overview & usage instructions
```

---

## 🔬 The 4 Semantic Branches

The engine separates engineering drawings into four distinct layers:

1. **Branch 1: Text & Symbols Layer** (`output_branch_1_text.png`)
   - Captures all dimensions, tolerances, GD&T symbols, notes, and alphanumeric labels with anti-aliasing preserved.
2. **Branch 2: Linear Geometry & Grids Layer** (`output_branch_2_lines.png`)
   - Isolates border frames, title blocks, table grids, witness lines, and dimension lines.
3. **Branch 3: Arrowheads & Pointers Layer** (`output_branch_3_arrows.png`)
   - Detects and extracts arrowheads, leader pointers, and datum markers anchored to line endpoints.
4. **Branch 4: Part Body & Contours Layer** (`output_branch_4_contours.png`)
   - Pure physical part geometry, cross-hatching, section outlines, and mechanical profiles.

Master reference files are also produced:
- `output_grayscale.png`: Contrast-enhanced master grayscale image.
- `output_black_and_white.png`: Cleaned binary drawing.
- `output_multi_branch_layers.pdf`: 6-page comprehensive PDF containing each branch on an individual page.

---

## 🚀 Quick Start Guide

### 1. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 2. Run the 4-Branch Pipeline
Run on any sample drawing or PDF blueprint:
```powershell
python main.py samples/1.pdf
```

### 3. Interactive Layer Preview GUI
Inspect layers interactively using keyboard controls:
```powershell
python main.py samples/1.pdf --gui
```

**Interactive Controls:**
- `1` : View Branch 1 (Text & Symbols)
- `2` : View Branch 2 (Linear Geometry & Grids)
- `3` : View Branch 3 (Arrowheads & Pointers)
- `4` : View Branch 4 (Part Body & Contours)
- `G` : View Master Grayscale
- `B` : View Master Black & White
- `S` : Save/Export all layers and multi-page PDF
- `Q` / `ESC` : Quit