# OptiMES P&ID Platform — Comprehensive UI Configuration & Technical Reference Manual

> **Document Version:** 2.5.0  
> **Target System:** OptiMES P&ID Engineering Analysis & Digitization Platform  
> **Core Frontend Technologies:** HTML5 · Vanilla CSS3 (Custom Design System) · ES6+ JavaScript · Scalable Vector Graphics (SVG 2.0) · Vite  
> **Backend Integration:** FastAPI · PyMuPDF · OpenCV · PaddleOCR · Ultralytics YOLO11 · Uvicorn  
> **Default Service Port:** `http://localhost:8008` (Served via FastAPI `StaticFiles`) / `http://localhost:3000` (Vite Hot-Reload Dev Server)  

---

## Table of Contents

1. [Executive Summary & UI Architecture](#1-executive-summary--ui-architecture)
2. [Complete Features Catalog](#2-complete-features-catalog)
   - [2.1 Top Common Navigation Header](#21-top-common-navigation-header)
   - [2.2 Left Pane: Interactive P&ID Diagram Viewer](#22-left-pane-interactive-pid-diagram-viewer)
   - [2.3 Right Pane: Multi-Module Engineering Sidebar](#23-right-pane-multi-module-engineering-sidebar)
     - [Module 1: Instrumentation](#module-1-instrumentation)
     - [Module 2: Mapping](#module-2-mapping)
     - [Module 3: Bill of Material (BOM)](#module-3-bill-of-material-bom)
     - [Module 4: Editing & Verification Inspector](#module-4-editing--verification-inspector)
   - [2.4 Full Import & Upload Pop-Up Modal](#24-full-import--upload-pop-up-modal)
   - [2.5 Dynamic Toast Notification Engine](#25-dynamic-toast-notification-engine)
3. [User Operational Manual & Workflows](#3-user-operational-manual--workflows)
   - [Workflow 1: Importing & Multi-Page Document Ingestion](#workflow-1-importing--multi-page-document-ingestion)
   - [Workflow 2: Layer Switching & Deep Visual Inspection](#workflow-2-layer-switching--deep-visual-inspection)
   - [Workflow 3: Filtering & Navigating Instrumentation](#workflow-3-filtering--navigating-instrumentation)
   - [Workflow 4: Two-Step Interactive Tag-to-Equipment Mapping](#workflow-4-two-step-interactive-tag-to-equipment-mapping)
   - [Workflow 5: Bill of Materials Auditing & CSV Export](#workflow-5-bill-of-materials-auditing--csv-export)
   - [Workflow 6: Quality Assurance Verification & In-Place Editing](#workflow-6-quality-assurance-verification--in-place-editing)
   - [Workflow 7: Multi-Format Data Exporting](#workflow-7-multi-format-data-exporting)
   - [Complete Keyboard Shortcuts & Mouse Gestures](#complete-keyboard-shortcuts--mouse-gestures)
4. [How the UI Is Integrated in Code](#4-how-the-ui-is-integrated-in-code)
   - [4.1 Directory & File Layout](#41-directory--file-layout)
   - [4.2 Backend Server Mounting & Static File Delivery](#42-backend-server-mounting--static-file-delivery)
   - [4.3 Comprehensive REST API Client Endpoints Table](#43-comprehensive-rest-api-client-endpoints-table)
   - [4.4 Global Application State (`APP_STATE`) Deep-Dive](#44-global-application-state-app_state-deep-dive)
   - [4.5 Viewport Math, Canvas Coordinate System & Matrix Affine Transforms](#45-viewport-math-canvas-coordinate-system--matrix-affine-transforms)
   - [4.6 SVG Multi-Layer Rendering Pipeline](#46-svg-multi-layer-rendering-pipeline)
   - [4.7 CSS Design Tokens, Glassmorphism & Theme System](#47-css-design-tokens-glassmorphism--theme-system)

---

## 1. Executive Summary & UI Architecture

The **OptiMES P&ID Engineering Analysis & Digitization Platform UI** is a specialized, high-performance web workbench engineered specifically for process engineers, instrumentation technicians, and CAD QA specialists. It bridges the gap between raw CAD vector drawings, deep learning computer vision models (PaddleOCR, Ultralytics YOLO11), and downstream industrial engineering workflows (AS9102 First Article Inspection ballooning, Bill of Materials generation, and tag-to-instrument association).

```
┌──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                          TOP COMMON NAVIGATION HEADER                                            │
│  [Logo] [Import] [Export ▾]              [ Active Document Selector ▾ ]            [Search Tag...] [Status: Active]│
├───────────────────────────────────────────────────────────────────┬──────────────────────────────────────────────┤
│                     LEFT VIEWPORT PANE                            │             RIGHT MODULE SIDEBAR             │
│                                                                   │ ┌──────────────────────────────────────────┐ │
│  ┌─────────────────────────────┐   ┌───────────────────────────┐  │ │ Module Selector: [ Instrumentation ▾ ]   │ │
│  │ Change View ▾ (9 Layers)    │   │  < Page 1 of 6 >          │  │ ├──────────────────────────────────────────┤ │
│  └─────────────────────────────┘   └───────────────────────────┘  │ │ Category Filters (Valve, Motor, Notes...)│ │
│                                                                   │ │ Sub-Type Chips (BFV, BV, GV, NRV...)     │ │
│  ┌─────────────────────────────────────────────────────────────┐  │ │ Overall View Switch [ON / OFF]           │ │
│  │                                                             │  │ ├──────────────────────────────────────────┤ │
│  │              SVG INTERACTIVE STAGE & CANVAS                 │  │ │ Live Engineering Characteristics Table   │ │
│  │                                                             │  │ │  # | Category | Tag / Size | Conf | Coords│ │
│  │  - High-Resolution P&ID Drawing Raster (Up to 12,000 px)    │  │ │ ───┼──────────┼────────────┼──────┼───────│ │
│  │  - Non-Occluding Inspection Balloons with Leader Lines      │  │ │  1 │ Valve    │ DM-0001    │ 99%  │ (X,Y) │ │
│  │  - Color-Coded OCR Text Bounding Boxes                      │  │ │  2 │ Motor    │ P-101A     │ 97%  │ (X,Y) │ │
│  │  - YOLO Component Bounding Boxes with Category Glow         │  │ │  3 │ Instr.   │ PT-1002    │ 98%  │ (X,Y) │ │
│  │  - Interactive Gold Spotlight Focus & Floating Data Badge   │  │ │  4 │ Piping   │ 250 NB     │ 95%  │ (X,Y) │ │
│  │  - Live Rubberband Equipment-to-Tag Connection Lines        │  │ └──────────────────────────────────────────┘ │
│  │                                                             │  │                                              │
│  └─────────────────────────────────────────────────────────────┘  │                                              │
│                                                                   │                                              │
│  ┌───────────────────────────────┐     ┌───────────────────────┐  │                                              │
│  │ [Cursor] [Hand] [Fit] [- 100% +]│    │ Mini-Map Radar Inset  │  │                                              │
│  └───────────────────────────────┘     └───────────────────────┘  │                                              │
└───────────────────────────────────────────────────────────────────┴──────────────────────────────────────────────┘
```

### Key Technical Characteristics
- **Zero Framework Bloat:** Implemented strictly in standard ES6 JavaScript and HTML5/SVG without heavy UI frameworks (React, Angular, Vue) to achieve maximum 60 FPS pan and zoom speeds across gigantic 12,000-pixel CAD blueprints.
- **Dual-Pane Split Layout:** Left side is dedicated to high-precision diagram navigation and layer inspection; right side provides deep domain tools (Instrumentation, Mapping, BOM, Editing).
- **Direct Backend Coupling:** Directly serves from FastAPI's asynchronous backend via static files on port 8008, eliminating cross-origin resource sharing (CORS) friction and simplifying deployment.

---

## 2. Complete Features Catalog

### 2.1 Top Common Navigation Header

The top navigation header (`#top-nav`) provides persistent workspace-level operations:

1. **Brand Identity Container (`#logo-container`)**:
   - Renders the official OptiMES industrial vector SVG logo (`OptiMES Logo.svg`).
   - Clicking triggers a clean reset to the home state.

2. **Import Document Button (`#nav-import-btn`)**:
   - Styled with an accent pill background and import glyph.
   - Launches the full-screen **Import Pop-Up Modal**, enabling multi-page PDF ingestion, page selection, and file drag-and-drop.

3. **Export Dropdown System (`#export-dropdown-wrapper`)**:
   - Triggered by `#nav-export-btn` with animated chevron toggle.
   - Popover menu (`#export-menu`) presents 3 distinct industrial formats:
     - **PDF (Multi-Page)** (`#export-pdf-opt`): Streams the consolidated 6-to-9 page CAD layer document package (`output_multi_branch_layers.pdf`).
     - **JSON Report** (`#export-json-opt`): Downloads the complete AS9102-compliant inspection JSON report containing all OCR tokens, YOLO symbols, coordinates, and tolerances.
     - **CSV Report** (`#export-csv-opt`): Downloads formatted AS9102 Form 3 inspection characteristic sheets for spreadsheet and ERP ingestion.

4. **Active Document Selector (`#doc-dropdown-wrapper`)**:
   - Displays current file name (`#current-doc-name`, e.g., `TZ-TAN-90-PPS1-130004-R6.pdf`).
   - Popover list (`#doc-menu-list`) dynamically lists all P&ID files present on the server. Selecting any drawing automatically swaps the active document, reloads layers, and refreshes sidebars.

5. **Global Search Engine (`#nav-search-box`)**:
   - Real-time input (`#global-search-input`) with auto-complete matching across tags, equipment codes, line sizes, and notes.
   - Includes clear search button (`#clear-search-btn`) and live match counter (`#search-match-count`, e.g., `4 matches`).
   - Automatically highlights matching text boxes on the canvas, centers the viewport on the first match, and dims non-matching entities.

6. **System Status Indicator (`#system-status-indicator`)**:
   - Features a pulsating status LED dot (`.status-dot`):
     - **Green (`#22c55e`)**: Connected / Ready.
     - **Amber (`#f59e0b`)**: Processing / OCR in progress.
     - **Red (`#ef4444`)**: Disconnected / API Error.
   - Live status readout (`#system-status-text`, e.g., `AI Digitizer Active`).

---

### 2.2 Left Pane: Interactive P&ID Diagram Viewer

The viewport pane (`#pid-viewport-pane`) hosts the graphical CAD exploration engine.

#### 1. Change View Layer Dropdown (`#change-view-wrapper`)
Allows instantaneous switching between raw images, AI overlays, and the 4-branch semantic separation layers. Operates as a **strict radio selection**:
- **Auto-Ballooning Layer (`#layer-ballooning`)**: Displays color-coded inspection balloons (①, ②, ③...) with leader lines anchored to text callouts and symbols.
- **OCR Box Layer (`#layer-ocrbox`)**: Overlays high-contrast rectangular bounding boxes on all recognized alphanumeric tokens with confidence-tinted fills.
- **Black & White Layer (`#layer-bw`)**: Displays the pure, cleaned binary drawing (healed voids, zero noise, high opacity).
- **Grayscale Layer (`#layer-grayscale`)**: Displays the chromatic contrast-enhanced master grayscale drawing.
- **Text Layer (Branch 1) (`#layer-text`)**: Displays isolated alphanumeric typography, notes, and GD&T symbols on a pure white background (boosted 2.2x density).
- **Lines Layer (Branch 2) (`#layer-lines`)**: Displays isolated process piping lines, border frames, title blocks, and grid geometry.
- **Arrows Layer (Branch 3) (`#layer-arrows`)**: Displays isolated flow direction arrows, leader pointers, and datum markers.
- **Contra Layer (Branch 4) (`#layer-contra`)**: Displays isolated physical part silhouettes, vessel shells, and cross-hatching.
- **YOLO Layer (`#layer-yolo`)**: Displays deep learning bounding boxes around detected equipment (Tanks, Pumps, Valves, Instruments) with category-specific colors and labels.

#### 2. Multi-Page Navigation Header (`#page-nav-controls`)
- **Previous Page Button (`#prev-page-btn`)**: Decrements page index (disabled on Page 1).
- **Page Indicator Pill (`#page-indicator`)**: Displays current page status (`#current-page-text`, e.g., `Page 1 of 4`).
- **Next Page Button (`#next-page-btn`)**: Increments page index.
- Switching pages immediately fetches that page's specific branch layers, OCR tokens, and YOLO detections.

#### 3. High-Precision Canvas Stage (`#canvas-stage`)
- Uses nested wrappers (`#canvas-transform-wrapper`) combining an underlying high-resolution bitmap raster (`#pid-base-diagram`) and a vector SVG overlay layer (`#annotations-svg-layer`).
- Responsive SVG coordinate space (`viewBox="0 0 W H"`) matching the native CAD raster pixel coordinates exactly.
- **SVG Layer Groups**:
  - `#svg-lines-group`: Highlighting vector piping paths.
  - `#svg-arrows-group`: Flow markers and directional indicators.
  - `#svg-ocr-group`: Alphanumeric token bounding boxes.
  - `#svg-yolo-group`: Deep learning equipment bounding boxes.
  - `#svg-connector-lines`: Equipment-to-tag association lines.
  - `#svg-balloons-group`: AS9102 inspection balloons with leader stems.
  - `#svg-interactive-nodes`: Interactive anchor points for mapping.
  - `#svg-rubberband-group`: Dynamic mouse-following connection lines.
  - `#svg-spotlight-group`: Radial spotlight cutout for focused readability.

#### 4. Interactive Balloon Dragging & Repositioning
- Users can click and drag any inspection balloon (circle + number) directly on the SVG canvas.
- The leader line dynamically stretches and recalculates its termination point to follow the balloon in real time.
- Upon release, the updated balloon coordinates are saved into the local state and can be persisted to the backend.

#### 5. Golden Spotlight Readability Effect
- Hovering or selecting any element dims the surrounding canvas with a dark semi-transparent veil (`rgba(11, 14, 20, 0.7)`).
- A circular radial gradient spotlight (`#gold-spotlight-glow`) illuminates the target entity.
- A floating inspection data pill pops up over the target displaying Tag ID, Category, Confidence %, Nominal Value, and Coordinate values.

#### 6. Floating Navigation Toolbar (`#viewer-toolbar`)
Positioned at bottom-left in a sleek glassmorphic pill:
- **Cursor Selection Tool (`#tool-cursor`)**: Activates click-to-select, balloon drag, and element inspection mode (Hot-key: `V`).
- **Pan Hand Tool (`#tool-hand`)**: Activates canvas drag-to-pan mode (Hot-key: `H`).
- **Fit Screen Tool (`#tool-fit`)**: Computes optimal bounding box scale to fit the drawing within the viewport (Hot-key: `F`).
- **Zoom Quick Controls**: Zoom In (`#tool-zoom-in`, `+`), Zoom Out (`#tool-zoom-out`, `-`), and live Zoom Level readout (`#zoom-level-text`, e.g., `125%`).

#### 7. Interactive Mini-Map Radar Inset (`#minimap-container`)
- Located at bottom-right of the viewport.
- Displays an overview thumbnail (`#minimap-image`) of the full P&ID sheet.
- Features a semi-transparent draggable view indicator box (`#minimap-viewport`).
- Dragging or clicking within the mini-map immediately scrolls and re-centers the main viewport canvas.

---

### 2.3 Right Pane: Multi-Module Engineering Sidebar

The sidebar pane (`#module-sidebar-pane`) houses four distinct engineering modules accessible via the top mode switcher (`#module-dropdown-wrapper`).

---

#### Module 1: Instrumentation
Optimized for tag identification, symbol counting, and characteristic logging.

1. **Category Filter Grid (`.inst-category-grid`)**:
   Contains 6 interactive toggle cards with real-time detection counters:
   - **Valve ( ⋈ )** (`#cat-valve-1`): Gate, globe, check, and ball valves.
   - **Motor ( Ⓜ )** (`#cat-motor`): Pump motors, skimmer drives, agitators.
   - **Instrument ( ⬡ )** (`#cat-instrument`): Pressure, temperature, flow transmitters.
   - **Piping ( → )** (`#cat-piping`): Process lines, cooling water, drain slurry.
   - **Control Valve ( ⋈ )** (`#cat-valve-2`): Actuated and pneumatic control valves.
   - **Notes ( ABC )** (`#cat-notes`): Drawing callouts, spec breaks, revision flags.
   - Clicking any card toggles visibility of that entity type on the canvas and filters the table below.

2. **Sub-Type Filter Chips (`.sub-type-chips-row`)**:
   Refines components by specific engineering subtype:
   - **Valve Sub-Types**: All Valves, Butterfly (BFV), Ball (BV), Gate (GV), Check (NRV).
   - **Motor Sub-Types**: All Motors, Skimmer Drive, Centrifugal Pump, Agitator.
   - **Instrument Sub-Types**: All Instruments, Pressure (PT), Flow (FT), Level (LG).
   - **Piping Sub-Types**: All Piping, Cooling Water (CW), Process Water (WP), Drain & Slurry.
   - **Notes Sub-Types**: All Notes, Revision Flags (R3), Spec Breaks, Equipment Labels.

3. **Overall View Toggle Switch (`#overall-view-toggle-btn`)**:
   - Master toggle allowing quick suppression or restoration of all active filters with one click.

4. **Instrumentation Data Table (`#inst-table-body`)**:
   - Clean tabular display of all detected characteristics:
     - **#**: Sequential characteristic / balloon number.
     - **Category**: Component class with color badge.
     - **Diameter / Tag**: Parsed alphanumeric tag (e.g., `250 NB`, `DM-0005`, `PT-1002`).
     - **Coordinates**: Drawing pixel position `(X, Y)`.
     - **Confidence**: Model detection confidence score with color coding (>95% Green, 85-95% Amber, <85% Red).
   - Clicking any table row spotlights and pans the canvas to center on that component.

---

#### Module 2: Mapping
Designed for associating instrumentation symbols with alphanumeric tag identifiers.

1. **Map Mode Toggle Switch (`#map-mode-toggle-btn`)**:
   - Enables the interactive two-step connection mode.
   - When active, a dynamic HUD banner appears at the top of the canvas guiding the user.

2. **Dual Tag / Document Linking Bar (`#link-feature-bar`)**:
   - **Source Input (`#link-input-source`)**: Tag ID or Source reference (e.g., `DM-0005`).
   - **Link Icon Graphic**: Visual bidirectional link indicator.
   - **Target Input (`#link-input-target`)**: Instrument or Equipment identifier (e.g., `P-101A`).
   - **Link Action Button (`#link-action-btn`)**: Manually establishes the association in backend memory.
   - **Locate Button (`#link-locate-btn`)**: Triggers an animated gold pulse spotlight centering the mapped pair on canvas.
   - **Validation Status Indicator (`#link-validation-indicator`)**: Visual indicator displaying whether the association is verified, pending, or conflicting.

3. **Mapping Items List (`#mapping-items-list`)**:
   - Displays paired cards showing Tag ID ↔ Instrument associations.
   - Includes proximity distance metrics (in pixels), confidence scores, and an unlink button to sever incorrect associations.

---

#### Module 3: Bill of Material (BOM)
Generates structured procurement lists and equipment counts.

1. **BOM Metrics Header (`.bom-metrics-header`)**:
   - **Total Components**: Live count of all physical valves, instruments, and pumps.
   - **Lines / Pipes**: Total count of distinct pipeline segments.
   - **Valves**: Total count of inline valves.
   - **Verified %**: Quality verification rate (percentage of items with confidence > 90%).

2. **Material Breakdown Progress Bars (`.bom-material-breakdown`)**:
   - Visual progress bars estimating material composition:
     - **Stainless Steel 316L (54%)**
     - **Carbon Steel A106 (32%)**
     - **PTFE / Special Alloy (14%)**

3. **BOM Filter Chips & CSV Export**:
   - Filter chips: `All Items`, `Valves`, `Motors`, `Pipes`.
   - **Export CSV Button (`#bom-export-csv-btn`)**: Downloads the complete Bill of Materials formatted as a standard CSV spreadsheet (`BOM_Export.csv`).

4. **Structured BOM Table (`#bom-table-body`)**:
   - Columns: `Item / Code`, `Description`, `Size / Spec`, `Qty`, `Status`, `Tag ID`.

---

#### Module 4: Editing & Verification Inspector
Provides full CRUD capabilities over detected characteristics and AI verification.

1. **Toolbox Actions (`.edit-tools-grid`)**:
   - **Add Tag (`#edit-tool-add-tag`)**: Turns cursor into an annotation crosshair; clicking the canvas creates a new characteristic at that exact coordinate.
   - **Box Detect (`#edit-tool-box`)**: Toggles bounding box visibility on/off.
   - **Auto-Link (`#edit-tool-relink`)**: Re-runs the Hungarian bipartite matching algorithm on the server to re-associate orphan tags.
   - **Refresh (`#edit-tool-re-ocr`)**: Reloads drawing characteristics and re-syncs state.

2. **AI Confidence Threshold Slider (`#conf-threshold-slider`)**:
   - Range from 60% to 99% with live readout (`#conf-threshold-val`).
   - Filters out low-confidence OCR text or YOLO detections in real time.

3. **Element Property Inspector Form (`#inspector-form`)**:
   - **Tag Identifier**: Text input for updating element name/tag.
   - **Component Category**: Dropdown (`Valve`, `Motor`, `Instrument`, `Piping`, `Equipment`, `Notes`).
   - **Diameter / Size**: Physical dimension or nominal bore.
   - **Confidence**: Read-only or overridden confidence rating.
   - **Coordinates (X, Y)**: Precise pixel anchor coordinates.
   - **Measured Value**: Actual inspection caliper reading (in mm).
   - **QA Status**: Quality status dropdown (`UNMEASURED`, `PASS`, `FAIL`).
   - **Update Element (`#inspect-save-btn`)**: Commits edits to backend.
   - **Delete Element (`#inspect-delete-btn`)**: Permanently removes characteristic.

---

### 2.4 Full Import & Upload Pop-Up Modal

The modal (`#import-modal-overlay`) handles document ingestion and multi-page configuration:

1. **Modal Header**:
   - Heading (`Import`).
   - Document Selector Pill (`#modal-doc-name`).
   - **Select All Pages Button (`#import-select-all-btn`)**: Toggles all page checkboxes simultaneously.
   - Close Button (`#import-modal-close-btn`).

2. **Page Thumbnails Grid (`#thumbnails-grid`)**:
   - Renders interactive thumbnail cards for every page of the selected PDF.
   - Each card displays page number, aspect ratio preview, and selection checkbox.

3. **Drag & Drop Upload Dropzone (`#import-upload-dropzone`)**:
   - Drag-and-drop zone with animated dashed border.
   - Supports direct upload of `.pdf`, `.png`, `.jpg`, `.jpeg`, `.tiff` files.
   - Hidden file input (`#custom-file-input`) for standard file browser browsing.

4. **YOLO GD&T Detection Checkbox (`#import-yolo-toggle`)**:
   - Allows users to toggle YOLO equipment symbol detection on or off before running the pipeline.

5. **Pages Selected Counter (`#selected-pages-count`)**:
   - Live badge showing total pages queued for processing (e.g., `4 pages selected`).

6. **Process / Finish Button (`#import-finish-btn`)**:
   - Initiates processing on selected pages, closes modal, and displays progress toasts.

---

### 2.5 Dynamic Toast Notification Engine

The toast notification engine (`#toast-container`) provides non-intrusive feedback:
- Located at top-right of the screen.
- Supports 4 styles: `success` (green), `info` (blue), `warning` (amber), `error` (red).
- Features auto-dismissal after 3.5 seconds with smooth fade-in and slide-out CSS transitions.

---

## 3. User Operational Manual & Workflows

### Workflow 1: Importing & Multi-Page Document Ingestion
1. Click the **Import** button in the top navigation header.
2. Either drag a PDF into the dropzone or click **Browse file** to upload a new drawing.
3. Review the generated thumbnails in the grid.
4. Click individual thumbnails to select specific pages (or click **Select All Pages**).
5. Ensure **Enable YOLO GD&T** is checked if symbol detection is desired.
6. Click **Process / Finish**. The modal closes and progress toasts inform you of stage completion.

---

### Workflow 2: Layer Switching & Deep Visual Inspection
1. Click the **Change View** dropdown button in the viewer top bar.
2. Select any desired layer:
   - Choose **Auto - Ballooning** to review inspection callout balloons.
   - Choose **Text** to view isolated alphanumeric text (Branch 1).
   - Choose **Lines** to inspect process piping lines without text interference (Branch 2).
   - Choose **Arrows** to verify flow direction pointers (Branch 3).
   - Choose **Contra** to examine vessel shells and contours (Branch 4).
   - Choose **YOLO** to see deep learning bounding boxes around valves, tanks, and pumps.
3. Use the mouse wheel or toolbar zoom controls (`+`, `-`) to inspect details at up to 800% zoom.

---

### Workflow 3: Filtering & Navigating Instrumentation
1. Ensure the sidebar is in **Instrumentation** mode (default).
2. Click any Category Card (e.g., **Valve**) to toggle its visibility on the drawing.
3. Use the **Sub-Type Chips** (e.g., `Select VALVE type` -> `Butterfly Valve (BFV)`) to isolate specific hardware.
4. Scroll the **Instrumentation Table** at the bottom of the sidebar.
5. Click on any row: the canvas smoothly animates and centers directly on that component with a golden spotlight.

---

### Workflow 4: Two-Step Interactive Tag-to-Equipment Mapping
1. Switch sidebar mode to **Mapping**.
2. Toggle the **Map Mode** switch to **ON**. The dynamic HUD banner appears on canvas:
   *`● Step 1: Click Tag ID on canvas to map to Instrument.`*
3. Click a text tag (e.g., `DM-0005`) on the diagram. The banner updates:
   *`● Step 2: Now click Instrument / Equipment to complete connection.`*
4. A dynamic rubberband guide line follows your cursor.
5. Click the associated valve or equipment symbol.
6. The connection line turns solid cyan, an association card is created in the sidebar, and the link is persisted to the backend.

---

### Workflow 5: Bill of Materials Auditing & CSV Export
1. Switch sidebar mode to **Bill Of Material**.
2. Review top-level KPIs (Total Components, Lines, Valves, Verified %).
3. Use filter chips (`Valves`, `Motors`, `Pipes`) to narrow the BOM list.
4. Click **Export CSV** to download `BOM_Export.csv`.

---

### Workflow 6: Quality Assurance Verification & In-Place Editing
1. Switch sidebar mode to **Editing**.
2. Click **Add Tag** and click anywhere on the diagram to insert a missed tag.
3. Click an existing element to load its properties into the **Element Inspector**:
   - Correct the Tag Identifier or Category if needed.
   - Enter physical caliper measurements in the **Measured Value** field.
   - Set QA Status to **PASS** or **FAIL**.
4. Click **Update Element** to commit changes.

---

### Workflow 7: Multi-Format Data Exporting
1. Click the **Export** dropdown button in the top navigation header.
2. Select desired export:
   - **PDF (Multi-Page)**: Downloads the consolidated 6-page CAD layer pack (`output_multi_branch_layers.pdf`).
   - **JSON**: Downloads full characteristic JSON metadata.
   - **CSV**: Downloads AS9102 Form 3 characteristic spreadsheet.

---

### Complete Keyboard Shortcuts & Mouse Gestures

| Key / Gesture | Context | Action Performed |
| :--- | :--- | :--- |
| `V` | Canvas Stage | Activate Selection Cursor Tool |
| `H` | Canvas Stage | Activate Pan Hand Tool |
| `F` | Canvas Stage | Fit Diagram to Screen |
| `+` or `=` | Canvas Stage | Zoom In (+25%) |
| `-` or `_` | Canvas Stage | Zoom Out (-25%) |
| `0` | Canvas Stage | Reset Zoom to 100% |
| `Mouse Wheel` | Canvas Stage | Smooth Zoom In / Out toward cursor location |
| `Click + Drag` | Pan Mode / Spacebar | Smooth Viewport Panning |
| `Click + Drag` | Cursor on Balloon | Reposition Balloon and adjust leader line |
| `Escape` | Modal / Mapping | Close Active Modal or Cancel Interactive Connector |
| `1` - `4` | Viewport Pane | Direct Layer Quick-Switch (1: Text, 2: Lines, 3: Arrows, 4: Contours) |
| `G` | Viewport Pane | View Master Grayscale Drawing |
| `B` | Viewport Pane | View Master Black & White Drawing |

---

## 4. How the UI Is Integrated in Code

### 4.1 Directory & File Layout

```
OptiMES P&ID ( Finished Product )/
├── p&id-website/                      # Vite Frontend Application Source
│   ├── index.html                    # Single-Page UI DOM Structure (770 lines)
│   ├── index.css                     # Complete Design System & Stylesheet (50.8 KB)
│   ├── package.json                  # Vite build scripts & dependencies
│   ├── src/
│   │   └── main.js                   # Unified Frontend Application Controller (3,443 lines)
│   ├── assets/                       # SVG Icons, Diagrams & Branding Graphics
│   │   ├── common_top_nav/           # Header glyphs (Logo, Import, Export)
│   │   ├── viewing_window/           # Viewport glyphs (Cursor, Hand, Fit, Eye)
│   │   ├── module_window/            # Sidebar glyphs & category diagrams
│   │   ├── mapping/                  # Mapping & link indicator icons
│   │   └── import_popup/             # Modal dialog assets
│   └── dist/                         # Compiled Production Static Assets
├── frontend/                         # Direct static backup assets
├── server.py                         # FastAPI Backend Application Server (854 lines)
├── main.py                           # Core 4-Branch & AI Auto-Ballooning Engine
└── branch-binary-tailed/             # Standalone 4-Branch Extraction Engine
```

---

### 4.2 Backend Server Mounting & Static File Delivery

The frontend is served directly by the FastAPI backend in [server.py](file:///c:/Users/Admin/Desktop/OptiMES%20P&ID%20%28%20Finished%20Product%20%29/server.py):

```python
# Lines 39-43 in server.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOADS_DIR = os.path.join(BASE_DIR, "downloads")
FRONTEND_DIR = os.path.join(BASE_DIR, "p&id-website", "dist") if os.path.exists(os.path.join(BASE_DIR, "p&id-website", "dist")) else os.path.join(BASE_DIR, "frontend")
os.makedirs(DOWNLOADS_DIR, exist_ok=True)
os.makedirs(FRONTEND_DIR, exist_ok=True)

# Lines 847-850 in server.py
if os.path.exists(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server:app", host="0.0.0.0", port=8008, reload=False)
```

- When running locally, navigating to `http://localhost:8008` immediately serves [index.html](file:///c:/Users/Admin/Desktop/OptiMES%20P&ID%20%28%20Finished%20Product%20%29/p&id-website/index.html).
- The client automatically resolves `API_BASE = ""` when on port `8008`, executing all AJAX/fetch calls relative to the host.

---

### 4.3 Comprehensive REST API Client Endpoints Table

All frontend operations communicate through the following REST API surface:

| Endpoint URL | HTTP Method | Payload / Query Params | Frontend Function | Purpose |
| :--- | :---: | :--- | :--- | :--- |
| `/api/documents` | `GET` | None | `fetchDocumentList()` | Retrieves list of all available P&ID drawings in workspace. |
| `/api/upload` | `POST` | `multipart/form-data` (`file`) | `uploadDocument()` | Uploads new `.pdf` or image drawing to server. |
| `/api/process` | `POST` | `{"pdf_file": str, "page_selection": str, "use_yolo": bool}` | `processDocumentPages()` | Executes Stage 1 4-Branch extraction and Stage 2 OCR/Ballooning. |
| `/api/documents/{doc_id}/pages/{page}` | `GET` | Path params: `doc_id`, `page` | `fetchDocumentData()` | Returns characteristics list, image dimensions, and layer URLs. |
| `/api/documents/{doc_id}/associations` | `GET` | Path params: `doc_id` | `fetchAssociationData()` | Retrieves equipment-to-tag bipartite matching results. |
| `/api/documents/{doc_id}/associations/link` | `POST` | `{"tag_id": str, "instrument_id": str, "page": int}` | `saveCustomMapping()` | Persists manual tag-to-equipment connection link. |
| `/api/documents/{doc_id}/associations/link` | `DELETE` | `{"tag_id": str, "instrument_id": str}` | `unlinkAssociation()` | Deletes existing association link. |
| `/api/documents/{doc_id}/characteristics/{char_id}` | `PUT` | `{"tag": str, "category": str, "actual_val": float, ...}` | `updateElementData()` | Commits inspector form edits to characteristic record. |
| `/api/documents/{doc_id}/characteristics/{char_id}` | `DELETE` | Path params: `doc_id`, `char_id` | `deleteElement()` | Deletes characteristic and its balloon from report. |
| `/api/documents/{doc_id}/pages/{page}/layers/{layer}` | `GET` | Path params: `doc_id`, `page`, `layer` | `updateActiveLayerImage()` | Streams lossless PNG for specific branch (`text`, `lines`, `arrows`, `contra`). |
| `/api/documents/{doc_id}/export/{format}` | `GET` | Path params: `format` (`pdf`, `json`, `csv`) | `exportData()` | Downloads multi-branch PDF pack, JSON, or AS9102 CSV report. |
| `/api/search_and_highlight` | `POST` | `multipart/form-data` (`file`, `targets`) | `executeServerSearchHighlight()` | Generates server-side highlight bounding boxes for search targets. |

---

### 4.4 Global Application State (`APP_STATE`) Deep-Dive

The frontend application in [p&id-website/src/main.js](file:///c:/Users/Admin/Desktop/OptiMES%20P&ID%20%28%20Finished%20Product%20%29/p&id-website/src/main.js) maintains state in a single reactive controller object:

```javascript
const APP_STATE = {
  // Document Context
  documents: [],
  currentDocId: null,
  currentDocName: "Mam's_PID.pdf",
  currentPage: 1,
  totalPages: 1,
  processedPages: [1],
  reportData: null,
  associationData: null,
  customMappings: {},
  measurements: {},

  // Navigation & Active Mode
  activeModule: 'instrumentation', // 'instrumentation' | 'mapping' | 'bom' | 'editing'
  activeTool: 'cursor',          // 'cursor' | 'hand'

  // Layer State (Strict Radio)
  activeLayer: 'auto_ballooned',
  layers: {
    ballooning: true, ocrBox: false, bw: false, grayscale: false,
    text: false, lines: false, arrows: false, contra: false, yolo: false
  },

  // Instrumentation Category Filters
  categoryFilters: {
    valve: true, motor: true, instrument: true,
    piping: true, 'control-valve': true, notes: true
  },

  // Sub-Type Chips Filter
  subTypeFilter: {
    valve: 'all', motor: 'all', instrument: 'all', piping: 'all', notes: 'all'
  },

  // Selection & Spotlight Focus
  selectedElementId: null,
  hoveredElementId: null,
  confidenceThreshold: 90,
  searchQuery: "",

  // Balloon Dragging
  isDraggingBalloon: false,
  draggedBalloonNum: null,
  draggedChar: null,

  // Two-Step Interactive Connector (Mapping Mode)
  mapModeActive: false,
  connectStep: 1, // 1: Pick Tag -> 2: Pick Instrument
  selectedTagForConnect: null,
  connectMousePos: null,
  linkValidated: false,
  isMappingTopMinimized: false,

  // Canvas Viewport Pan & Zoom
  zoom: 1.0,
  panX: 0,
  panY: 0,
  isDragging: false,
  dragStartX: 0,
  dragStartY: 0,
  imageWidth: 3300,
  imageHeight: 2550,

  // Sidebar Panel State
  isFilterMinimized: false,
  overallViewActive: true,

  // Import Modal State
  importDocId: null,
  importDocName: "",
  importTotalPages: 1,
  importSelectedPages: new Set([1]),
  importUseYolo: true
};
```

---

### 4.5 Viewport Math, Canvas Coordinate System & Matrix Affine Transforms

To support seamless zooming and panning across blueprints up to 12,000 pixels wide without DOM re-layout overhead, the viewport relies on CSS matrix transforms applied to `#canvas-transform-wrapper`:

```javascript
function applyCanvasTransform() {
  DOM.canvasWrapper.style.transform = 
    `translate(${APP_STATE.panX}px, ${APP_STATE.panY}px) scale(${APP_STATE.zoom})`;
  updateMinimapViewport();
}
```

#### Coordinate Projection Math
Converting mouse viewport client coordinates $(X_{client}, Y_{client})$ to SVG drawing pixel coordinates $(X_{svg}, Y_{svg})$:

```javascript
function screenToSvgCoords(screenX, screenY) {
  const rect = DOM.canvasStage.getBoundingClientRect();
  const relX = screenX - rect.left - APP_STATE.panX;
  const relY = screenY - rect.top - APP_STATE.panY;
  
  return {
    x: relX / APP_STATE.zoom,
    y: relY / APP_STATE.zoom
  };
}
```

#### Zooming Centered at Cursor
When zooming via the mouse wheel, the anchor point under the cursor remains visually stationary:

```javascript
function zoomAtPoint(zoomFactor, originX, originY) {
  const newZoom = Math.min(Math.max(APP_STATE.zoom * zoomFactor, 0.2), 8.0);
  if (newZoom === APP_STATE.zoom) return;

  const rect = DOM.canvasStage.getBoundingClientRect();
  const mouseX = originX - rect.left;
  const mouseY = originY - rect.top;

  APP_STATE.panX = mouseX - (mouseX - APP_STATE.panX) * (newZoom / APP_STATE.zoom);
  APP_STATE.panY = mouseY - (mouseY - APP_STATE.panY) * (newZoom / APP_STATE.zoom);
  APP_STATE.zoom = newZoom;

  applyCanvasTransform();
  updateZoomText();
}
```

---

### 4.6 SVG Multi-Layer Rendering Pipeline

The SVG layer (`#annotations-svg-layer`) renders annotations using dedicated vector groups:

1. **Inspection Balloons (`#svg-balloons-group`)**:
   - Renders a `<circle>` with non-occluding radius (default 18-24 px).
   - Renders centered `<text>` with the characteristic number.
   - Computes `<line>` leader connecting balloon center $(B_x, B_y)$ to element bounding box anchor $(A_x, A_y)$.
   - Listens to `mousedown` for drag-and-drop repositioning.

2. **OCR Bounding Boxes (`#svg-ocr-group`)**:
   - Renders `<rect>` elements matching detected token coordinates `[x, y, w, h]`.
   - Fills with translucent cyan (`rgba(6, 182, 212, 0.15)`) and stroke (`#06b6d4`).

3. **YOLO Equipment Boxes (`#svg-yolo-group`)**:
   - Distinctive border color coding per category:
     - **Valves**: Amber (`#f59e0b`).
     - **Tanks / Vessels**: Purple (`#a855f7`).
     - **Pumps / Motors**: Blue (`#3b82f6`).
     - **Instruments**: Emerald (`#10b981`).
   - Renders text badge over the box displaying equipment name and confidence score.

4. **Equipment-to-Tag Connector Lines (`#svg-connector-lines`)**:
   - Renders `<path>` or `<line>` connecting equipment centroids to their associated tag callouts.
   - Styled with subtle cyan glow (`stroke="#06b6d4" stroke-dasharray="4 2"`).

---

### 4.7 CSS Design Tokens, Glassmorphism & Theme System

The design system in [p&id-website/index.css](file:///c:/Users/Admin/Desktop/OptiMES%20P&ID%20%28%20Finished%20Product%20%29/p&id-website/index.css) implements an industrial dark-mode palette:

```css
:root {
  /* Surface & Background Colors */
  --bg-primary: #0B0E14;        /* Deep blueprint obsidian */
  --bg-secondary: #121824;      /* Elevated card background */
  --bg-tertiary: #1A2234;       /* Panel borders & hover states */
  --bg-glass: rgba(18, 24, 36, 0.85); /* Glassmorphic backing */

  /* Text & Typography */
  --text-primary: #FFFFFF;      /* High-contrast headings */
  --text-secondary: #94A3B8;    /* Subtitles & metadata */
  --text-muted: #64748B;        /* Placeholders & disabled labels */

  /* Industrial Accents */
  --accent-blue: #2F88FF;       /* Active buttons, selections */
  --accent-cyan: #06B6D4;       /* OCR tokens & connector lines */
  --accent-gold: #FFE600;       /* Spotlight focus & highlights */
  --accent-emerald: #10B981;    /* Pass status & high confidence */
  --accent-amber: #F59E0B;      /* Medium confidence & warnings */
  --accent-rose: #F43F5E;       /* Fail status & error alerts */

  /* Border & Radii Tokens */
  --border-subtle: rgba(255, 255, 255, 0.08);
  --border-active: rgba(47, 136, 255, 0.5);
  --radius-sm: 4px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-pill: 9999px;

  /* Shadows & Glows */
  --shadow-elevation: 0 8px 32px rgba(0, 0, 0, 0.45);
  --glow-gold: 0 0 16px rgba(255, 230, 0, 0.6);
  --glow-blue: 0 0 16px rgba(47, 136, 255, 0.5);
}
```

- **Backdrop Filters**: Uses `backdrop-filter: blur(12px)` on navigation headers, floating toolbars, and popover menus for a polished modern appearance.
- **Micro-Animations**: All interactive buttons, chip pills, and category cards include `transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1)` easing curves for responsive, fluid interaction.

---

## 5. Maintenance & Extension Guidelines

1. **Adding a New Branch / Layer View**:
   - In [index.html](file:///c:/Users/Admin/Desktop/OptiMES%20P&ID%20%28%20Finished%20Product%20%29/p&id-website/index.html), add a `<button class="layer-opt-btn" data-layer="myLayer">` inside `#change-view-menu`.
   - In [server.py](file:///c:/Users/Admin/Desktop/OptiMES%20P&ID%20%28%20Finished%20Product%20%29/server.py), register the layer image endpoint under `/api/documents/{doc_id}/pages/{page}/layers/myLayer`.
   - In [p&id-website/src/main.js](file:///c:/Users/Admin/Desktop/OptiMES%20P&ID%20%28%20Finished%20Product%20%29/p&id-website/src/main.js), handle the layer string inside `updateActiveLayerImage()`.

2. **Compiling Production Bundles**:
   - When modifying files in `p&id-website/src/`, recompile the static production bundle using:
     ```powershell
     cd "c:\Users\Admin\Desktop\OptiMES P&ID ( Finished Product )\p&id-website"
     node node_modules/vite/bin/vite.js build
     ```
   - The compiled files output directly to `p&id-website/dist/`, which [server.py](file:///c:/Users/Admin/Desktop/OptiMES%20P&ID%20%28%20Finished%20Product%20%29/server.py) immediately serves at `http://localhost:8008`.
