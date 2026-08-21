/**
 * CadOCR & Auto-Ballooning FAI Suite - Client Application
 * Interactive High-DPI Canvas Viewer, Multi-Branch Layer Engine,
 * AS9102 FAI Table, GD&T Inspector & Metrology Sync.
 */

// Global State
const state = {
    documents: [],
    currentDocId: null,
    reportData: null,
    activeLayer: "auto_ballooned",
    
    // Layer and overlay switches
    showBalloons: true,
    showBoxes: true,
    useYolo: true,
    
    // Filters & Search
    typeFilter: "ALL",
    statusFilter: "ALL",
    searchQuery: "",
    
    // Selection & Hover
    selectedBalloonNumber: null,
    hoveredBalloonNumber: null,
    
    // Interactive Editing Mode & Dragging
    interactionMode: "pan", // "pan" or "add-balloon"
    draggingBalloonNumber: null,
    dragOffset: { x: 0, y: 0 },
    wasDraggingBalloon: false,
    pendingBalloonPos: null,
    
    // Measurements cache: { [balloon_number]: { measured_value, status, notes } }
    measurements: {},
    
    // Canvas Pan & Zoom
    scale: 1.0,
    panX: 0,
    panY: 0,
    isDragging: false,
    dragStartX: 0,
    dragStartY: 0,
    
    // Image & Rendering
    currentImage: null,
    imageLoaded: false,
    imageWidth: 0,
    imageHeight: 0,
    imageLayersCache: {},
    
    // Mini-map
    minimapImage: null
};

// Category Color Scheme
const CATEGORY_COLORS = {
    "LINEAR": { bg: "rgba(59, 130, 246, 0.2)", stroke: "#3b82f6", text: "#93c5fd" },
    "DIAMETER": { bg: "rgba(6, 182, 212, 0.2)", stroke: "#06b6d4", text: "#67e8f9" },
    "RADIUS": { bg: "rgba(139, 92, 246, 0.2)", stroke: "#8b5cf6", text: "#c4b5fd" },
    "GDT": { bg: "rgba(236, 72, 153, 0.2)", stroke: "#ec4899", text: "#f472b6" },
    "THREAD": { bg: "rgba(245, 158, 11, 0.2)", stroke: "#f59e0b", text: "#fde047" },
    "ANGLE": { bg: "rgba(16, 185, 129, 0.2)", stroke: "#10b981", text: "#6ee7b7" },
    "CHAMFER": { bg: "rgba(20, 184, 166, 0.2)", stroke: "#14b8a6", text: "#5eead4" },
    "OTHER": { bg: "rgba(100, 116, 139, 0.2)", stroke: "#64748b", text: "#cbd5e1" }
};

// DOM References
let dom = {};

// Initialize on DOM Ready
document.addEventListener("DOMContentLoaded", () => {
    cacheDomElements();
    setupEventListeners();
    initCanvas();
    fetchDocumentsList();
});

function cacheDomElements() {
    dom = {
        docSelect: document.getElementById("document-select"),
        backendStatus: document.getElementById("backend-status-pill"),
        globalSearch: document.getElementById("global-search-input"),
        clearSearchBtn: document.getElementById("clear-search-btn"),
        searchMatchCount: document.getElementById("search-match-count"),
        
        uploadTriggerBtn: document.getElementById("upload-trigger-btn"),
        exportMenuBtn: document.getElementById("export-menu-btn"),
        exportDropdown: document.getElementById("export-dropdown-menu"),
        
        layerPills: document.querySelectorAll(".layer-pill"),
        toggleBalloons: document.getElementById("toggle-vector-balloons"),
        toggleBoxes: document.getElementById("toggle-ocr-boxes"),
        
        viewport: document.getElementById("canvas-viewport"),
        canvas: document.getElementById("drawing-canvas"),
        hudZoomIn: document.getElementById("hud-zoom-in"),
        hudZoomOut: document.getElementById("hud-zoom-out"),
        hudZoomLevel: document.getElementById("hud-zoom-level"),
        hudFitScreen: document.getElementById("hud-fit-screen"),
        hudResetZoom: document.getElementById("hud-reset-zoom"),
        hudToolPan: document.getElementById("hud-tool-pan"),
        hudToolAddBalloon: document.getElementById("hud-tool-add-balloon"),
        
        minimapCanvas: document.getElementById("minimap-canvas"),
        minimapRect: document.getElementById("minimap-viewrect"),
        tooltip: document.getElementById("canvas-tooltip"),
        viewportLoading: document.getElementById("viewport-loading"),
        viewportLoadingText: document.getElementById("viewport-loading-text"),
        
        metaDocName: document.getElementById("meta-doc-name"),
        metaDocRes: document.getElementById("meta-doc-res"),
        metaDocCount: document.getElementById("meta-doc-count"),
        progressBar: document.getElementById("inspection-progress-bar"),
        progressText: document.getElementById("inspection-progress-text"),
        
        panelTabs: document.querySelectorAll(".panel-tab"),
        tabFaiCount: document.getElementById("tab-fai-count"),
        tabSelectedBadge: document.getElementById("tab-selected-badge"),
        tabContentFai: document.getElementById("tab-content-fai-table"),
        tabContentInspector: document.getElementById("tab-content-gdt-inspector"),
        
        typePills: document.querySelectorAll(".type-pill"),
        statusPills: document.querySelectorAll(".status-pill-btn"),
        faiTableBody: document.getElementById("fai-table-body"),
        
        metricTotal: document.getElementById("metric-total"),
        metricPassed: document.getElementById("metric-passed"),
        metricFailed: document.getElementById("metric-failed"),
        metricPending: document.getElementById("metric-pending"),
        saveMeasurementsBtn: document.getElementById("save-measurements-btn"),
        
        inspectorContent: document.getElementById("inspector-content"),
        
        uploadModal: document.getElementById("upload-modal"),
        modalCloseBtn: document.getElementById("modal-close-btn"),
        dropZone: document.getElementById("drop-zone"),
        modalFileInput: document.getElementById("modal-file-input"),
        pipelineStepper: document.getElementById("pipeline-stepper"),
        
        toggleUseYolo: document.getElementById("toggle-use-yolo"),
        yoloToggleLabel: document.getElementById("yolo-toggle-label"),
        reprocessBtn: document.getElementById("reprocess-drawing-btn"),
        modalToggleUseYolo: document.getElementById("modal-toggle-use-yolo"),
        modalYoloToggleLabel: document.getElementById("modal-yolo-toggle-label"),

        addBalloonModal: document.getElementById("add-balloon-modal"),
        addModalCloseBtn: document.getElementById("add-modal-close-btn"),
        addModalCancelBtn: document.getElementById("add-modal-cancel-btn"),
        addModalSubmitBtn: document.getElementById("add-modal-submit-btn"),
        addInputBalloonNum: document.getElementById("add-input-balloon-num"),
        addInputCategory: document.getElementById("add-input-category"),
        addInputCallout: document.getElementById("add-input-callout"),
        addInputNominal: document.getElementById("add-input-nominal"),
        addInputTolPlus: document.getElementById("add-input-tol-plus"),
        addInputTolMinus: document.getElementById("add-input-tol-minus")
    };
}

function setupEventListeners() {
    // Document selector change
    dom.docSelect.addEventListener("change", (e) => {
        loadDocument(e.target.value);
    });

    // Global search input
    dom.globalSearch.addEventListener("input", handleSearch);
    dom.clearSearchBtn.addEventListener("click", () => {
        dom.globalSearch.value = "";
        handleSearch();
    });

    // Layer switch pills
    dom.layerPills.forEach(pill => {
        pill.addEventListener("click", () => {
            dom.layerPills.forEach(p => p.classList.remove("active"));
            pill.classList.add("active");
            state.activeLayer = pill.dataset.layer;

            // Prevent double-balloon ghosting: hide vector balloons on pre-rendered auto_ballooned layer
            if (state.activeLayer === "auto_ballooned") {
                state.showBalloons = false;
                if (dom.toggleBalloons) dom.toggleBalloons.checked = false;
            } else {
                state.showBalloons = true;
                if (dom.toggleBalloons) dom.toggleBalloons.checked = true;
            }

            loadCurrentLayerImage();
        });
    });

    // Overlay switches
    dom.toggleBalloons.addEventListener("change", (e) => {
        state.showBalloons = e.target.checked;
        drawCanvas();
    });
    dom.toggleBoxes.addEventListener("change", (e) => {
        state.showBoxes = e.target.checked;
        drawCanvas();
    });

    // YOLO Pipeline Switches
    const syncYoloState = (enabled) => {
        state.useYolo = enabled;
        if (dom.toggleUseYolo) dom.toggleUseYolo.checked = enabled;
        if (dom.modalToggleUseYolo) dom.modalToggleUseYolo.checked = enabled;
        if (dom.yoloToggleLabel) {
            dom.yoloToggleLabel.textContent = enabled ? "YOLO: ON" : "YOLO: OFF";
            dom.yoloToggleLabel.style.color = enabled ? "var(--accent-cyan)" : "var(--text-secondary)";
        }
        if (dom.modalYoloToggleLabel) {
            dom.modalYoloToggleLabel.textContent = enabled ? "CAD YOLO Model: ON" : "CAD YOLO Model: OFF";
            dom.modalYoloToggleLabel.style.color = enabled ? "var(--accent-cyan)" : "var(--text-secondary)";
        }
    };

    if (dom.toggleUseYolo) {
        dom.toggleUseYolo.addEventListener("change", (e) => syncYoloState(e.target.checked));
    }
    if (dom.modalToggleUseYolo) {
        dom.modalToggleUseYolo.addEventListener("change", (e) => syncYoloState(e.target.checked));
    }
    if (dom.reprocessBtn) {
        dom.reprocessBtn.addEventListener("click", () => {
            if (state.currentDocId) {
                processDocument(state.currentDocId);
            } else {
                alert("Please select a document first.");
            }
        });
    }

    // Zoom & Pan HUD Buttons
    dom.hudZoomIn.addEventListener("click", (e) => { e.stopPropagation(); zoomCanvas(1.25); });
    dom.hudZoomOut.addEventListener("click", (e) => { e.stopPropagation(); zoomCanvas(0.8); });
    dom.hudFitScreen.addEventListener("click", (e) => { e.stopPropagation(); fitCanvasToScreen(); });
    dom.hudResetZoom.addEventListener("click", (e) => { e.stopPropagation(); resetCanvasZoom(); });
    if (dom.hudToolPan) {
        dom.hudToolPan.addEventListener("click", (e) => { e.stopPropagation(); setInteractionMode("pan"); });
        dom.hudToolPan.addEventListener("mousedown", (e) => e.stopPropagation());
    }
    if (dom.hudToolAddBalloon) {
        dom.hudToolAddBalloon.addEventListener("click", (e) => { e.stopPropagation(); setInteractionMode("add-balloon"); });
        dom.hudToolAddBalloon.addEventListener("mousedown", (e) => e.stopPropagation());
    }

    // Add Balloon Modal Listeners
    if (dom.addModalCloseBtn) dom.addModalCloseBtn.addEventListener("click", closeAddBalloonModal);
    if (dom.addModalCancelBtn) dom.addModalCancelBtn.addEventListener("click", closeAddBalloonModal);
    if (dom.addModalSubmitBtn) dom.addModalSubmitBtn.addEventListener("click", submitAddBalloon);

    // Export dropdown toggle
    dom.exportMenuBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        dom.exportDropdown.classList.toggle("hidden");
    });
    document.addEventListener("click", () => {
        dom.exportDropdown.classList.add("hidden");
    });

    // Export items click
    dom.exportDropdown.querySelectorAll(".dropdown-item").forEach(item => {
        item.addEventListener("click", (e) => {
            e.stopPropagation();
            dom.exportDropdown.classList.add("hidden");
            triggerExport(item.dataset.export);
        });
    });

    // Right panel tabs
    dom.panelTabs.forEach(tab => {
        tab.addEventListener("click", () => {
            dom.panelTabs.forEach(t => t.classList.remove("active"));
            tab.classList.add("active");
            if (tab.dataset.tab === "fai-table") {
                dom.tabContentFai.classList.add("active");
                dom.tabContentInspector.classList.remove("active");
            } else {
                dom.tabContentFai.classList.remove("active");
                dom.tabContentInspector.classList.add("active");
                renderInspector();
            }
        });
    });

    // Type filter pills
    dom.typePills.forEach(pill => {
        pill.addEventListener("click", () => {
            dom.typePills.forEach(p => p.classList.remove("active"));
            pill.classList.add("active");
            state.typeFilter = pill.dataset.filter;
            renderFaiTable();
            drawCanvas();
        });
    });

    // Status filter pills
    dom.statusPills.forEach(pill => {
        pill.addEventListener("click", () => {
            dom.statusPills.forEach(p => p.classList.remove("active"));
            pill.classList.add("active");
            state.statusFilter = pill.dataset.status;
            renderFaiTable();
            drawCanvas();
        });
    });

    // Save measurements button
    dom.saveMeasurementsBtn.addEventListener("click", saveMeasurementsToServer);

    // Upload Modal triggers
    dom.uploadTriggerBtn.addEventListener("click", () => {
        dom.uploadModal.classList.remove("hidden");
        dom.dropZone.classList.remove("hidden");
        dom.pipelineStepper.classList.add("hidden");
    });
    dom.modalCloseBtn.addEventListener("click", () => {
        dom.uploadModal.classList.add("hidden");
    });

    // Dropzone events
    dom.dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dom.dropZone.classList.add("dragover");
    });
    dom.dropZone.addEventListener("dragleave", () => {
        dom.dropZone.classList.remove("dragover");
    });
    dom.dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dom.dropZone.classList.remove("dragover");
        if (e.dataTransfer.files.length > 0) {
            handleFileUpload(e.dataTransfer.files[0]);
        }
    });
    dom.modalFileInput.addEventListener("change", (e) => {
        if (e.target.files.length > 0) {
            handleFileUpload(e.target.files[0]);
        }
    });

    // Window resize
    window.addEventListener("resize", handleWindowResize);
}

/* ==========================================================================
   Canvas Pan, Zoom & Interaction Engine
   ========================================================================== */
let ctx = null;
let minimapCtx = null;

function initCanvas() {
    ctx = dom.canvas.getContext("2d");
    minimapCtx = dom.minimapCanvas.getContext("2d");
    
    // Mouse events for pan & zoom
    dom.viewport.addEventListener("mousedown", handleMouseDown);
    window.addEventListener("mousemove", handleMouseMove);
    window.addEventListener("mouseup", handleMouseUp);
    dom.viewport.addEventListener("wheel", handleWheel, { passive: false });
    
    // Canvas click for hit testing
    dom.canvas.addEventListener("click", handleCanvasClick);
    
    handleWindowResize();
}

function handleWindowResize() {
    const rect = dom.viewport.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    dom.canvas.width = rect.width * dpr;
    dom.canvas.height = rect.height * dpr;
    dom.canvas.style.width = `${rect.width}px`;
    dom.canvas.style.height = `${rect.height}px`;
    
    drawCanvas();
}

function setInteractionMode(mode) {
    state.interactionMode = mode;
    if (dom.hudToolPan) dom.hudToolPan.classList.toggle("active", mode === "pan");
    if (dom.hudToolAddBalloon) dom.hudToolAddBalloon.classList.toggle("active", mode === "add-balloon");
    if (dom.viewport) {
        dom.viewport.style.cursor = mode === "add-balloon" ? "crosshair" : "grab";
    }

    // Switch to clean grayscale background layer if currently on pre-rendered static auto_ballooned layer
    if (state.activeLayer === "auto_ballooned") {
        state.activeLayer = "grayscale";
        dom.layerPills.forEach(p => p.classList.toggle("active", p.dataset.layer === "grayscale"));
        loadCurrentLayerImage();
    }

    state.showBalloons = true;
    if (dom.toggleBalloons) dom.toggleBalloons.checked = true;
    drawCanvas();
}

function handleMouseDown(e) {
    if (e.button !== 0) return; // Left click only

    // Ignore clicks on HUD buttons or minimap
    if (e.target.closest && (e.target.closest(".canvas-hud") || e.target.closest(".minimap-container") || e.target.closest(".modal-backdrop"))) {
        return;
    }

    const canvasRect = dom.canvas.getBoundingClientRect();
    const mouseX = e.clientX - canvasRect.left;
    const mouseY = e.clientY - canvasRect.top;
    const imgX = (mouseX - state.panX) / state.scale;
    const imgY = (mouseY - state.panY) / state.scale;

    state.wasDraggingBalloon = false;

    // Check if hitting a balloon circle in Pan/Move mode
    if (state.interactionMode === "pan" && state.imageLoaded && state.reportData) {
        const hitBalloon = findHitBalloonCenterCircle(imgX, imgY);
        if (hitBalloon) {
            state.draggingBalloonNumber = hitBalloon.balloon_number;
            state.dragOffset = {
                x: imgX - hitBalloon.balloon_center.x,
                y: imgY - hitBalloon.balloon_center.y
            };
            selectCharacteristic(hitBalloon.balloon_number, true);
            if (dom.viewport) dom.viewport.style.cursor = "grabbing";
            return;
        }
    }

    if (state.interactionMode === "pan") {
        state.isDragging = true;
        state.dragStartX = e.clientX - state.panX;
        state.dragStartY = e.clientY - state.panY;
        if (dom.viewport) dom.viewport.style.cursor = "grabbing";
    }
}

function handleMouseMove(e) {
    const canvasRect = dom.canvas.getBoundingClientRect();
    const mouseX = e.clientX - canvasRect.left;
    const mouseY = e.clientY - canvasRect.top;
    const imgX = (mouseX - state.panX) / state.scale;
    const imgY = (mouseY - state.panY) / state.scale;

    // 1. Dragging a balloon annotation
    if (state.draggingBalloonNumber !== null && state.reportData && state.reportData.characteristics) {
        const char = state.reportData.characteristics.find(c => c.balloon_number === state.draggingBalloonNumber);
        if (char && char.balloon_center) {
            char.balloon_center.x = Math.round(imgX - state.dragOffset.x);
            char.balloon_center.y = Math.round(imgY - state.dragOffset.y);
            state.wasDraggingBalloon = true;
            drawCanvas();
        }
        return;
    }

    // 2. Dragging/panning canvas
    if (state.isDragging) {
        state.panX = e.clientX - state.dragStartX;
        state.panY = e.clientY - state.dragStartY;
        drawCanvas();
        return;
    }

    // 3. Hover hit testing & Cursors
    if (state.interactionMode === "add-balloon") {
        if (dom.viewport) dom.viewport.style.cursor = "crosshair";
        hideTooltip();
        return;
    }

    if (!state.imageLoaded || !state.reportData) return;

    const hitBalloon = findHitBalloonCenterCircle(imgX, imgY);
    if (hitBalloon) {
        if (dom.viewport) dom.viewport.style.cursor = "move";
        state.hoveredBalloonNumber = hitBalloon.balloon_number;
        showTooltip(hitBalloon, e.clientX, e.clientY);
    } else {
        const hit = findHitCharacteristic(imgX, imgY);
        if (hit) {
            state.hoveredBalloonNumber = hit.balloon_number;
            showTooltip(hit, e.clientX, e.clientY);
            if (dom.viewport) dom.viewport.style.cursor = "pointer";
        } else {
            state.hoveredBalloonNumber = null;
            hideTooltip();
            if (dom.viewport) dom.viewport.style.cursor = "grab";
        }
    }
    drawCanvas();
}

function handleMouseUp() {
    state.isDragging = false;
    state.draggingBalloonNumber = null;
    if (dom.viewport) {
        dom.viewport.style.cursor = state.interactionMode === "add-balloon" ? "crosshair" : "grab";
    }
}

function handleWheel(e) {
    e.preventDefault();
    const canvasRect = dom.canvas.getBoundingClientRect();
    const mouseX = e.clientX - canvasRect.left;
    const mouseY = e.clientY - canvasRect.top;

    const zoomFactor = e.deltaY < 0 ? 1.15 : 0.85;
    const newScale = Math.max(0.08, Math.min(15.0, state.scale * zoomFactor));

    // Anchor zoom around cursor
    state.panX = mouseX - (mouseX - state.panX) * (newScale / state.scale);
    state.panY = mouseY - (mouseY - state.panY) * (newScale / state.scale);
    state.scale = newScale;

    updateZoomDisplay();
    drawCanvas();
}

function zoomCanvas(factor) {
    const canvasRect = dom.canvas.getBoundingClientRect();
    const centerX = canvasRect.width / 2;
    const centerY = canvasRect.height / 2;

    const newScale = Math.max(0.08, Math.min(15.0, state.scale * factor));
    state.panX = centerX - (centerX - state.panX) * (newScale / state.scale);
    state.panY = centerY - (centerY - state.panY) * (newScale / state.scale);
    state.scale = newScale;

    updateZoomDisplay();
    drawCanvas();
}

function fitCanvasToScreen() {
    if (!state.imageLoaded || state.imageWidth === 0) return;

    const rect = dom.viewport.getBoundingClientRect();
    const scaleX = (rect.width - 40) / state.imageWidth;
    const scaleY = (rect.height - 40) / state.imageHeight;
    state.scale = Math.min(scaleX, scaleY);

    state.panX = (rect.width - state.imageWidth * state.scale) / 2;
    state.panY = (rect.height - state.imageHeight * state.scale) / 2;

    updateZoomDisplay();
    drawCanvas();
}

function resetCanvasZoom() {
    const rect = dom.viewport.getBoundingClientRect();
    state.scale = 1.0;
    state.panX = (rect.width - state.imageWidth) / 2;
    state.panY = (rect.height - state.imageHeight) / 2;

    updateZoomDisplay();
    drawCanvas();
}

function updateZoomDisplay() {
    dom.hudZoomLevel.textContent = `${Math.round(state.scale * 100)}%`;
}

function handleCanvasClick(e) {
    if (!state.imageLoaded || !state.reportData) return;

    // Ignore clicks on HUD buttons or minimap
    if (e.target.closest && (e.target.closest(".canvas-hud") || e.target.closest(".minimap-container") || e.target.closest(".modal-backdrop"))) {
        return;
    }

    if (state.wasDraggingBalloon) {
        state.wasDraggingBalloon = false;
        return;
    }

    const canvasRect = dom.canvas.getBoundingClientRect();
    const mouseX = e.clientX - canvasRect.left;
    const mouseY = e.clientY - canvasRect.top;

    const imgX = (mouseX - state.panX) / state.scale;
    const imgY = (mouseY - state.panY) / state.scale;

    if (state.interactionMode === "add-balloon") {
        openAddBalloonModal(imgX, imgY);
        return;
    }

    const hit = findHitCharacteristic(imgX, imgY);
    if (hit) {
        selectCharacteristic(hit.balloon_number, true);
    }
}

function findHitBalloonCenterCircle(imgX, imgY) {
    if (!state.reportData || !state.reportData.characteristics) return null;
    const chars = getFilteredCharacteristics();
    // Generous hit target: at least 35 screen pixels regardless of zoom scale
    const hitRadius = Math.max(30, 35 / (state.scale || 1.0));

    for (let c of chars) {
        if (c.balloon_center) {
            const bx = c.balloon_center.x;
            const by = c.balloon_center.y;
            if (Math.hypot(imgX - bx, imgY - by) <= hitRadius) {
                return c;
            }
        }
    }
    return null;
}

function findHitCharacteristic(imgX, imgY) {
    if (!state.reportData || !state.reportData.characteristics) return null;

    const chars = getFilteredCharacteristics();
    const hitRadius = Math.max(30, 35 / (state.scale || 1.0));

    for (let c of chars) {
        // Check balloon center circle hit
        if (c.balloon_center) {
            const bx = c.balloon_center.x;
            const by = c.balloon_center.y;
            const dist = Math.hypot(imgX - bx, imgY - by);
            if (dist <= hitRadius) {
                return c;
            }
        }

        // Check bounding box hit
        if (c.bounding_box && c.bounding_box.length === 4) {
            const [x, y, w, h] = c.bounding_box;
            if (imgX >= x && imgX <= x + w && imgY >= y && imgY <= y + h) {
                return c;
            }
        }
    }
    return null;
}

/* ==========================================================================
   Canvas Drawing & Layer Rendering
   ========================================================================== */
function drawCanvas() {
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const width = dom.canvas.width;
    const height = dom.canvas.height;

    ctx.save();
    ctx.clearRect(0, 0, width, height);

    // Apply high-DPR transform
    ctx.scale(dpr, dpr);

    // Apply Pan & Zoom
    ctx.translate(state.panX, state.panY);
    ctx.scale(state.scale, state.scale);

    // 1. Draw Active Image Layer
    if (state.imageLoaded && state.currentImage) {
        ctx.drawImage(state.currentImage, 0, 0, state.imageWidth, state.imageHeight);
    }

    // 2. Draw Interactive Vector Overlays
    if (state.reportData && state.reportData.characteristics) {
        const chars = getFilteredCharacteristics();

        // 2a. OCR Bounding Boxes
        if (state.showBoxes) {
            for (let c of chars) {
                if (!c.bounding_box || c.bounding_box.length !== 4) continue;
                const [x, y, w, h] = c.bounding_box;
                const cat = c.characteristic_type || "OTHER";
                const col = CATEGORY_COLORS[cat] || CATEGORY_COLORS["OTHER"];

                const isSelected = c.balloon_number === state.selectedBalloonNumber;
                const isHovered = c.balloon_number === state.hoveredBalloonNumber;

                ctx.lineWidth = isSelected ? 3.5 / state.scale : (isHovered ? 2.5 / state.scale : 1.5 / state.scale);
                ctx.strokeStyle = isSelected ? "#00f2fe" : col.stroke;
                ctx.fillStyle = isSelected ? "rgba(0, 242, 254, 0.3)" : col.bg;

                ctx.fillRect(x, y, w, h);
                ctx.strokeRect(x, y, w, h);
            }
        }

        // 2b. Interactive Vector Balloons
        if (state.showBalloons) {
            for (let c of chars) {
                if (!c.balloon_center) continue;
                const bx = c.balloon_center.x;
                const by = c.balloon_center.y;
                const bNum = c.balloon_number;

                const isSelected = bNum === state.selectedBalloonNumber;
                const isHovered = bNum === state.hoveredBalloonNumber;
                const radius = (isSelected ? 22 : 18);

                // Draw Leader Pointer Line from Balloon Center to BBox Center
                if (c.bounding_box && c.bounding_box.length === 4) {
                    const [bx1, by1, bw, bh] = c.bounding_box;
                    const cx = bx1 + bw / 2;
                    const cy = by1 + bh / 2;

                    ctx.beginPath();
                    ctx.moveTo(bx, by);
                    ctx.lineTo(cx, cy);
                    ctx.lineWidth = 1.2 / state.scale;
                    ctx.strokeStyle = isSelected ? "#00f2fe" : "rgba(255, 0, 127, 0.7)";
                    ctx.setLineDash([3 / state.scale, 3 / state.scale]);
                    ctx.stroke();
                    ctx.setLineDash([]);
                }

                // Balloon Outer Glow / Ring for Selection
                if (isSelected) {
                    ctx.beginPath();
                    ctx.arc(bx, by, radius + 6 / state.scale, 0, Math.PI * 2);
                    ctx.strokeStyle = "#00f2fe";
                    ctx.lineWidth = 3 / state.scale;
                    ctx.stroke();
                }

                // Check Inspection Status (Pass/Fail)
                const measurement = state.measurements[bNum] || {};
                const status = measurement.status || c.status;

                // Balloon Body Circle
                ctx.beginPath();
                ctx.arc(bx, by, radius, 0, Math.PI * 2);

                if (status === "PASS") {
                    ctx.fillStyle = "#059669";
                } else if (status === "FAIL") {
                    ctx.fillStyle = "#dc2626";
                } else {
                    ctx.fillStyle = isSelected ? "#ff007f" : (isHovered ? "#ff2a9d" : "#e11d48");
                }
                ctx.fill();

                ctx.lineWidth = 2 / state.scale;
                ctx.strokeStyle = "#ffffff";
                ctx.stroke();

                // Balloon Text Number
                ctx.fillStyle = "#ffffff";
                ctx.font = `bold ${Math.round(radius * 1.05)}px 'JetBrains Mono', sans-serif`;
                ctx.textAlign = "center";
                ctx.textBaseline = "middle";
                ctx.fillText(bNum.toString(), bx, by + 1);
            }
        }
    }

    ctx.restore();

    // Render Minimap
    drawMinimap();
}

function drawMinimap() {
    if (!minimapCtx || !state.imageLoaded) return;

    const mw = dom.minimapCanvas.width = 140;
    const mh = dom.minimapCanvas.height = 100;

    minimapCtx.clearRect(0, 0, mw, mh);

    if (state.currentImage) {
        minimapCtx.drawImage(state.currentImage, 0, 0, mw, mh);
    }

    // Viewport box in minimap coordinates
    const scaleX = mw / state.imageWidth;
    const scaleY = mh / state.imageHeight;

    const rect = dom.viewport.getBoundingClientRect();
    const vx = (-state.panX / state.scale) * scaleX;
    const vy = (-state.panY / state.scale) * scaleY;
    const vw = (rect.width / state.scale) * scaleX;
    const vh = (rect.height / state.scale) * scaleY;

    dom.minimapRect.style.left = `${Math.max(0, vx)}px`;
    dom.minimapRect.style.top = `${Math.max(0, vy)}px`;
    dom.minimapRect.style.width = `${Math.min(mw, vw)}px`;
    dom.minimapRect.style.height = `${Math.min(mh, vh)}px`;
}

function showTooltip(char, screenX, screenY) {
    dom.tooltip.classList.remove("hidden");
    const rect = dom.viewport.getBoundingClientRect();

    let left = screenX - rect.left + 15;
    let top = screenY - rect.top + 15;

    // Prevent overflow
    if (left + 240 > rect.width) left = screenX - rect.left - 250;
    if (top + 120 > rect.height) top = screenY - rect.top - 130;

    dom.tooltip.style.left = `${left}px`;
    dom.tooltip.style.top = `${top}px`;

    document.getElementById("tooltip-balloon-pill").textContent = `① #${char.balloon_number}`;
    
    const typePill = document.getElementById("tooltip-type-pill");
    const cat = char.characteristic_type || "OTHER";
    typePill.textContent = cat;
    const col = CATEGORY_COLORS[cat] || CATEGORY_COLORS["OTHER"];
    typePill.style.backgroundColor = col.bg;
    typePill.style.color = col.text;

    document.getElementById("tooltip-conf-pill").textContent = `${Math.round((char.confidence || 1.0) * 100)}%`;
    document.getElementById("tooltip-callout").textContent = char.cleaned_text || char.raw_ocr_text || "-";

    const minL = char.min_limit !== null ? char.min_limit : "-";
    const maxL = char.max_limit !== null ? char.max_limit : "-";
    const units = char.units || "mm";
    document.getElementById("tooltip-limits").textContent = `${minL} ~ ${maxL} ${units}`;
}

function hideTooltip() {
    dom.tooltip.classList.add("hidden");
}

/* ==========================================================================
   Data Fetching & Document Lifecycle
   ========================================================================== */
async function fetchDocumentsList() {
    try {
        const res = await fetch("/api/documents");
        if (!res.ok) throw new Error("Failed to fetch documents");
        const data = await res.json();
        state.documents = data.documents || [];

        renderDocumentSelect();

        // Select first processed document
        if (state.documents.length > 0) {
            const firstProcessed = state.documents.find(d => d.processed) || state.documents[0];
            dom.docSelect.value = firstProcessed.id;
            loadDocument(firstProcessed.id);
        }
    } catch (err) {
        console.error("API Error:", err);
        dom.backendStatus.textContent = "● Offline";
        dom.backendStatus.className = "status-pill status-offline";
    }
}

function renderDocumentSelect() {
    dom.docSelect.innerHTML = "";
    state.documents.forEach(doc => {
        const opt = document.createElement("option");
        opt.value = doc.id;
        opt.textContent = `${doc.filename} ${doc.processed ? `(${doc.total_characteristics} items)` : "(Unprocessed)"}`;
        dom.docSelect.appendChild(opt);
    });
}

async function loadDocument(docId) {
    if (!docId) return;
    state.currentDocId = docId;
    state.selectedBalloonNumber = null;
    state.hoveredBalloonNumber = null;

    showViewportLoading("Loading Inspection Report...");

    try {
        const res = await fetch(`/api/document/${docId}`);
        if (!res.ok) {
            // If unprocessed, prompt to run pipeline
            if (confirm(`Document '${docId}' has not been processed yet. Run downstream pipeline now?`)) {
                await processDocument(docId);
                return;
            } else {
                hideViewportLoading();
                return;
            }
        }

        const data = await res.json();
        state.reportData = data;
        state.measurements = {};

        // Populate initial measurements from report
        if (data.characteristics) {
            data.characteristics.forEach(c => {
                if (c.measured_value !== undefined && c.measured_value !== null) {
                    state.measurements[c.balloon_number] = {
                        measured_value: c.measured_value,
                        status: c.status || "PASS",
                        notes: c.notes || ""
                    };
                }
            });
        }

        // Update Header & Meta
        dom.metaDocName.textContent = data.drawing_file || docId;
        if (data.image_dimensions) {
            dom.metaDocRes.textContent = `${data.image_dimensions.width} x ${data.image_dimensions.height}`;
            state.imageWidth = data.image_dimensions.width;
            state.imageHeight = data.image_dimensions.height;
        }
        dom.metaDocCount.textContent = data.total_characteristics || 0;
        dom.tabFaiCount.textContent = data.total_characteristics || 0;

        // Load active image layer
        await loadCurrentLayerImage();

        // Render UI panels
        updateSummaryMetrics();
        renderFaiTable();
        renderInspector();
        fitCanvasToScreen();
    } catch (err) {
        console.error("Failed to load document:", err);
        alert(`Error loading document '${docId}': ${err.message}`);
    } finally {
        hideViewportLoading();
    }
}

async function loadCurrentLayerImage() {
    if (!state.currentDocId) return;

    showViewportLoading(`Rendering ${state.activeLayer}...`);

    const layerUrl = `/api/layer/${state.currentDocId}/${state.activeLayer}`;

    return new Promise((resolve) => {
        const img = new Image();
        img.crossOrigin = "anonymous";
        img.onload = () => {
            state.currentImage = img;
            state.imageLoaded = true;
            state.imageWidth = img.naturalWidth;
            state.imageHeight = img.naturalHeight;
            hideViewportLoading();
            drawCanvas();
            resolve();
        };
        img.onerror = () => {
            console.warn(`Layer '${state.activeLayer}' not found, falling back to grayscale.`);
            if (state.activeLayer !== "grayscale") {
                state.activeLayer = "grayscale";
                loadCurrentLayerImage().then(resolve);
            } else {
                hideViewportLoading();
                resolve();
            }
        };
        img.src = layerUrl;
    });
}

function showViewportLoading(text) {
    dom.viewportLoadingText.textContent = text;
    dom.viewportLoading.classList.remove("hidden");
}

function hideViewportLoading() {
    dom.viewportLoading.classList.add("hidden");
}

/* ==========================================================================
   AS9102 FAI Table Rendering & Filtering
   ========================================================================== */
function getFilteredCharacteristics() {
    if (!state.reportData || !state.reportData.characteristics) return [];

    return state.reportData.characteristics.filter(c => {
        // Type filter
        if (state.typeFilter !== "ALL" && c.characteristic_type !== state.typeFilter) {
            return false;
        }

        // Status filter
        const m = state.measurements[c.balloon_number] || {};
        const status = m.status || c.status || "UNMEASURED";
        if (state.statusFilter !== "ALL") {
            if (state.statusFilter === "UNMEASURED" && status !== "UNMEASURED" && status !== undefined) return false;
            if (state.statusFilter === "PASS" && status !== "PASS") return false;
            if (state.statusFilter === "FAIL" && status !== "FAIL") return false;
        }

        // Search query
        if (state.searchQuery) {
            const q = state.searchQuery.toLowerCase();
            const text = `${c.balloon_number} ${c.cleaned_text || ''} ${c.raw_ocr_text || ''} ${c.characteristic_type || ''} ${c.fit_class || ''} ${c.thread_spec || ''}`.toLowerCase();
            if (!text.includes(q)) return false;
        }

        return true;
    });
}

function renderFaiTable() {
    const chars = getFilteredCharacteristics();
    dom.faiTableBody.innerHTML = "";

    // Update filter counts
    updateFilterPillCounts();

    if (chars.length === 0) {
        dom.faiTableBody.innerHTML = `<tr><td colspan="9" class="empty-table-cell">No characteristics match current filter.</td></tr>`;
        return;
    }

    chars.forEach(c => {
        const bNum = c.balloon_number;
        const isSelected = bNum === state.selectedBalloonNumber;
        const tr = document.createElement("tr");
        tr.id = `fai-row-${bNum}`;
        if (isSelected) tr.classList.add("selected");

        const cat = c.characteristic_type || "OTHER";
        const col = CATEGORY_COLORS[cat] || CATEGORY_COLORS["OTHER"];

        const measurement = state.measurements[bNum] || {};
        const measuredVal = measurement.measured_value !== undefined ? measurement.measured_value : (c.measured_value !== undefined ? c.measured_value : "");
        const status = measurement.status || c.status || "UNMEASURED";

        let statusBadge = `<span class="status-tag tag-pending">Pending</span>`;
        if (status === "PASS") statusBadge = `<span class="status-tag tag-pass">PASS</span>`;
        if (status === "FAIL") statusBadge = `<span class="status-tag tag-fail">FAIL</span>`;

        const minL = c.min_limit !== null ? c.min_limit : "-";
        const maxL = c.max_limit !== null ? c.max_limit : "-";
        const nom = c.nominal_value !== null ? c.nominal_value : "-";

        let tolStr = "-";
        if (c.upper_tolerance !== null || c.lower_tolerance !== null) {
            const ut = c.upper_tolerance !== null ? `+${c.upper_tolerance}` : "";
            const lt = c.lower_tolerance !== null ? `${c.lower_tolerance}` : "";
            tolStr = `${ut} / ${lt}`;
        }

        tr.innerHTML = `
            <td class="col-balloon"><span class="balloon-badge">${bNum}</span></td>
            <td class="col-type"><span class="type-badge" style="background:${col.bg}; color:${col.text}; border:1px solid ${col.stroke}">${cat}</span></td>
            <td class="col-callout callout-cell">${escapeHtml(c.cleaned_text || c.raw_ocr_text || "-")}</td>
            <td class="col-nominal nominal-cell">${nom}</td>
            <td class="col-tol tol-cell">${tolStr}</td>
            <td class="col-limits limits-cell">${minL} ~ ${maxL}</td>
            <td class="col-measured">
                <input type="number" step="0.001" class="measured-input ${status === 'PASS' ? 'pass' : (status === 'FAIL' ? 'fail' : '')}" 
                       data-balloon="${bNum}" value="${measuredVal !== null ? measuredVal : ''}" placeholder="0.00">
            </td>
            <td class="col-status" id="status-cell-${bNum}">${statusBadge}</td>
            <td class="col-conf conf-pill">${Math.round((c.confidence || 1.0) * 100)}%</td>
        `;

        // Row click to select & pan canvas
        tr.addEventListener("click", (e) => {
            if (e.target.tagName !== "INPUT") {
                selectCharacteristic(bNum, true);
            }
        });

        // Measurement input change event
        const input = tr.querySelector(".measured-input");
        input.addEventListener("input", (e) => {
            handleMeasurementInput(bNum, e.target.value, c);
        });

        dom.faiTableBody.appendChild(tr);
    });
}

function updateFilterPillCounts() {
    if (!state.reportData || !state.reportData.characteristics) return;
    const all = state.reportData.characteristics;

    document.getElementById("count-all").textContent = all.length;
    document.getElementById("count-linear").textContent = all.filter(c => c.characteristic_type === "LINEAR").length;
    document.getElementById("count-diameter").textContent = all.filter(c => c.characteristic_type === "DIAMETER").length;
    document.getElementById("count-radius").textContent = all.filter(c => c.characteristic_type === "RADIUS").length;
    document.getElementById("count-gdt").textContent = all.filter(c => c.characteristic_type === "GDT").length;
    document.getElementById("count-thread").textContent = all.filter(c => c.characteristic_type === "THREAD").length;
    document.getElementById("count-angle").textContent = all.filter(c => c.characteristic_type === "ANGLE").length;

    let passCount = 0;
    let failCount = 0;
    all.forEach(c => {
        const m = state.measurements[c.balloon_number] || {};
        const s = m.status || c.status;
        if (s === "PASS") passCount++;
        if (s === "FAIL") failCount++;
    });

    document.getElementById("count-pass").textContent = passCount;
    document.getElementById("count-fail").textContent = failCount;
}

function handleMeasurementInput(bNum, valueStr, charData) {
    if (valueStr.trim() === "") {
        delete state.measurements[bNum];
    } else {
        const val = parseFloat(valueStr);
        let status = "UNMEASURED";

        if (!isNaN(val)) {
            const minL = charData.min_limit;
            const maxL = charData.max_limit;

            if (minL !== null && maxL !== null) {
                status = (val >= minL && val <= maxL) ? "PASS" : "FAIL";
            } else {
                status = "PASS";
            }
        }

        state.measurements[bNum] = {
            measured_value: isNaN(val) ? null : val,
            status: status,
            notes: state.measurements[bNum]?.notes || ""
        };
    }

    // Update row visual
    const tr = document.getElementById(`fai-row-${bNum}`);
    if (tr) {
        const input = tr.querySelector(".measured-input");
        const statusCell = document.getElementById(`status-cell-${bNum}`);
        const m = state.measurements[bNum] || {};

        input.className = `measured-input ${m.status === 'PASS' ? 'pass' : (m.status === 'FAIL' ? 'fail' : '')}`;
        if (m.status === "PASS") statusCell.innerHTML = `<span class="status-tag tag-pass">PASS</span>`;
        else if (m.status === "FAIL") statusCell.innerHTML = `<span class="status-tag tag-fail">FAIL</span>`;
        else statusCell.innerHTML = `<span class="status-tag tag-pending">Pending</span>`;
    }

    updateSummaryMetrics();
    drawCanvas();
    if (state.selectedBalloonNumber === bNum) {
        renderInspector();
    }
}

function selectCharacteristic(bNum, panToCenter = false) {
    state.selectedBalloonNumber = bNum;
    dom.tabSelectedBadge.textContent = `#${bNum}`;

    // Highlight row in table and scroll into view
    document.querySelectorAll(".fai-table tbody tr").forEach(r => r.classList.remove("selected"));
    const row = document.getElementById(`fai-row-${bNum}`);
    if (row) {
        row.classList.add("selected");
        row.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }

    // Pan canvas to center on balloon
    if (panToCenter && state.reportData && state.reportData.characteristics) {
        const char = state.reportData.characteristics.find(c => c.balloon_number === bNum);
        if (char && char.balloon_center) {
            const rect = dom.viewport.getBoundingClientRect();
            const targetX = char.balloon_center.x;
            const targetY = char.balloon_center.y;

            // Target zoom 2.0x for crisp inspection
            state.scale = Math.max(state.scale, 1.8);
            state.panX = rect.width / 2 - targetX * state.scale;
            state.panY = rect.height / 2 - targetY * state.scale;
            updateZoomDisplay();
        }
    }

    drawCanvas();
    renderInspector();
}

function updateDocumentMetrics() {
    if (!state.reportData || !state.reportData.characteristics) return;
    const count = state.reportData.characteristics.length;
    state.reportData.total_characteristics = count;
    if (dom.metaDocCount) dom.metaDocCount.textContent = count;
    if (dom.tabFaiCount) dom.tabFaiCount.textContent = count;
    updateSummaryMetrics();
}

function updateSummaryMetrics() {
    if (!state.reportData || !state.reportData.characteristics) return;

    const all = state.reportData.characteristics;
    const total = all.length;
    let passed = 0;
    let failed = 0;
    let measured = 0;

    all.forEach(c => {
        const m = state.measurements[c.balloon_number] || {};
        const val = m.measured_value !== undefined ? m.measured_value : c.measured_value;
        const status = m.status || c.status;

        if (val !== undefined && val !== null) measured++;
        if (status === "PASS") passed++;
        if (status === "FAIL") failed++;
    });

    const pending = total - (passed + failed);
    const progressPct = total > 0 ? Math.round((measured / total) * 100) : 0;

    dom.metricTotal.textContent = total;
    dom.metricPassed.textContent = passed;
    dom.metricFailed.textContent = failed;
    dom.metricPending.textContent = pending;

    dom.progressBar.style.width = `${progressPct}%`;
    dom.progressText.textContent = `${progressPct}%`;
}

/* ==========================================================================
   Tab 2: ASME Y14.5 GD&T & Feature Inspector
   ========================================================================== */
function renderInspector() {
    if (!state.selectedBalloonNumber || !state.reportData) {
        dom.inspectorContent.innerHTML = `
            <div class="empty-inspector">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
                    <circle cx="12" cy="12" r="10"></circle>
                    <circle cx="12" cy="12" r="4"></circle>
                    <line x1="4.93" y1="4.93" x2="9.17" y2="9.17"></line>
                    <line x1="14.83" y1="14.83" x2="19.07" y2="19.07"></line>
                    <line x1="14.83" y1="9.17" x2="19.07" y2="4.93"></line>
                    <line x1="4.93" y1="19.07" x2="9.17" y2="14.83"></line>
                </svg>
                <p>No Characteristic Selected</p>
                <span>Click any balloon on the drawing canvas or select a row in the FAI table to inspect details.</span>
            </div>
        `;
        return;
    }

    const c = state.reportData.characteristics.find(item => item.balloon_number === state.selectedBalloonNumber);
    if (!c) return;

    const bNum = c.balloon_number;
    const cat = c.characteristic_type || "OTHER";
    const col = CATEGORY_COLORS[cat] || CATEGORY_COLORS["OTHER"];
    const m = state.measurements[bNum] || {};
    const measuredVal = m.measured_value !== undefined ? m.measured_value : (c.measured_value !== undefined ? c.measured_value : null);
    const status = m.status || c.status || "UNMEASURED";

    // 1. Feature Control Frame (ASME Y14.5 / ISO 1101)
    let fcfHtml = "";
    if (c.gdt_info && c.gdt_info.formatted_frame) {
        fcfHtml = `
            <div class="inspector-card">
                <span class="inspector-card-title">ASME Y14.5 Feature Control Frame</span>
                <div class="gdt-fcf-container">
                    <div class="gdt-fcf-cell gdt-symbol-cell">${escapeHtml(c.gdt_info.symbol || '⌖')}</div>
                    <div class="gdt-fcf-cell">${escapeHtml(c.gdt_info.tolerance_value || c.cleaned_text || '')} ${c.gdt_info.material_condition || ''}</div>
                    ${(c.gdt_info.datums || []).map(d => `<div class="gdt-fcf-cell">${escapeHtml(d)}</div>`).join('')}
                </div>
            </div>
        `;
    }

    // 2. Tolerance Limit Gauge Visualizer
    let gaugeHtml = "";
    if (c.min_limit !== null && c.max_limit !== null) {
        const minL = c.min_limit;
        const maxL = c.max_limit;
        const nom = c.nominal_value !== null ? c.nominal_value : (minL + maxL) / 2;

        let needleLeft = 50;
        if (measuredVal !== null) {
            const range = (maxL - minL) * 1.6 || 1;
            const center = (minL + maxL) / 2;
            needleLeft = 50 + ((measuredVal - center) / range) * 100;
            needleLeft = Math.max(5, Math.min(95, needleLeft));
        }

        gaugeHtml = `
            <div class="inspector-card">
                <span class="inspector-card-title">Tolerance Limit Gauge</span>
                <div class="tol-gauge-container">
                    <div class="tol-gauge-track">
                        <div class="tol-gauge-tolerance-zone" style="left: 20%; width: 60%;"></div>
                        ${measuredVal !== null ? `<div class="tol-gauge-needle" style="left: ${needleLeft}%;"></div>` : ''}
                    </div>
                    <div class="tol-gauge-labels">
                        <span>Min: <strong>${minL}</strong></span>
                        <span>Nominal: <strong>${nom}</strong></span>
                        <span>Max: <strong>${maxL}</strong></span>
                    </div>
                </div>
            </div>
        `;
    }

    dom.inspectorContent.innerHTML = `
        <div class="inspector-card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <div style="display:flex; align-items:center; gap:8px;">
                    <span class="balloon-badge" style="width:28px; height:28px; font-size:0.9rem;">${bNum}</span>
                    <span class="type-badge" style="background:${col.bg}; color:${col.text}; border:1px solid ${col.stroke}; font-size:0.8rem; padding:3px 8px;">${cat}</span>
                </div>
                <span class="conf-pill" style="font-size:0.85rem;">Confidence: ${Math.round((c.confidence || 1.0) * 100)}%</span>
            </div>
            
        <div class="inspector-card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <span class="inspector-card-title">Drawing Callout & Semantics</span>
                <button class="btn btn-outline" id="toggle-edit-callout-btn" style="padding: 2px 8px; font-size: 0.72rem;">✏️ Edit Callout</button>
            </div>
            
            <div style="margin-top:6px;" id="callout-display-box">
                <div style="font-family:var(--font-mono); font-size:1.3rem; font-weight:700; color:#fff;">
                    ${escapeHtml(c.cleaned_text || c.raw_ocr_text || "-")}
                </div>
            </div>

            <div id="edit-callout-form" class="hidden" style="display:flex; flex-direction:column; gap:10px; margin-top:8px; padding-top:10px; border-top:1px dashed var(--border-glass);">
                <div>
                    <label style="font-size:0.72rem; color:var(--text-muted); display:block; margin-bottom:2px;">Drawing Callout Text</label>
                    <input type="text" id="edit-input-callout" value="${escapeHtml(c.cleaned_text || c.raw_ocr_text || '')}" class="modal-text-input" style="background:rgba(0,0,0,0.3); border:1px solid var(--border-glass); border-radius:4px; padding:6px; color:#fff; width:100%; font-family:var(--font-mono);">
                </div>
                <div style="display:flex; gap:8px;">
                    <div style="flex:1;">
                        <label style="font-size:0.72rem; color:var(--text-muted); display:block; margin-bottom:2px;">Category</label>
                        <select id="edit-input-category" style="background:var(--bg-card); border:1px solid var(--border-glass); border-radius:4px; padding:6px; color:#fff; width:100%;">
                            <option value="LINEAR" ${cat === "LINEAR" ? "selected" : ""}>LINEAR</option>
                            <option value="DIAMETER" ${cat === "DIAMETER" ? "selected" : ""}>DIAMETER (Ø)</option>
                            <option value="RADIUS" ${cat === "RADIUS" ? "selected" : ""}>RADIUS (R)</option>
                            <option value="GDT" ${cat === "GDT" ? "selected" : ""}>GD&T</option>
                            <option value="THREAD" ${cat === "THREAD" ? "selected" : ""}>THREAD</option>
                            <option value="ANGLE" ${cat === "ANGLE" ? "selected" : ""}>ANGLE</option>
                            <option value="OTHER" ${cat === "OTHER" ? "selected" : ""}>OTHER</option>
                        </select>
                    </div>
                    <div style="flex:1;">
                        <label style="font-size:0.72rem; color:var(--text-muted); display:block; margin-bottom:2px;">Nominal</label>
                        <input type="number" step="any" id="edit-input-nominal" value="${c.nominal_value !== null && c.nominal_value !== undefined ? c.nominal_value : ''}" style="background:rgba(0,0,0,0.3); border:1px solid var(--border-glass); border-radius:4px; padding:6px; color:#fff; width:100%; font-family:var(--font-mono);">
                    </div>
                </div>
                <div style="display:flex; gap:8px;">
                    <div style="flex:1;">
                        <label style="font-size:0.72rem; color:var(--text-muted); display:block; margin-bottom:2px;">Tol (+)</label>
                        <input type="number" step="any" id="edit-input-tol-plus" value="${c.upper_tolerance !== null && c.upper_tolerance !== undefined ? c.upper_tolerance : ''}" style="background:rgba(0,0,0,0.3); border:1px solid var(--border-glass); border-radius:4px; padding:6px; color:#fff; width:100%; font-family:var(--font-mono);">
                    </div>
                    <div style="flex:1;">
                        <label style="font-size:0.72rem; color:var(--text-muted); display:block; margin-bottom:2px;">Tol (-)</label>
                        <input type="number" step="any" id="edit-input-tol-minus" value="${c.lower_tolerance !== null && c.lower_tolerance !== undefined ? c.lower_tolerance : ''}" style="background:rgba(0,0,0,0.3); border:1px solid var(--border-glass); border-radius:4px; padding:6px; color:#fff; width:100%; font-family:var(--font-mono);">
                    </div>
                </div>
                <button id="save-edit-callout-btn" class="btn btn-primary" style="margin-top:4px; padding:6px 12px; font-size:0.8rem;">💾 Save Callout Edits</button>
            </div>
        </div>

        ${fcfHtml}
        ${gaugeHtml}

        <div class="inspector-card">
            <span class="inspector-card-title">Engineering Parameters</span>
            <div class="inspector-kv-grid">
                <div class="inspector-kv-item">
                    <span class="kv-key">Nominal Value</span>
                    <span class="kv-val">${c.nominal_value !== null ? c.nominal_value : '-'} ${c.units || 'mm'}</span>
                </div>
                <div class="inspector-kv-item">
                    <span class="kv-key">Tolerance Zone</span>
                    <span class="kv-val">${c.upper_tolerance !== null ? `+${c.upper_tolerance}` : '+0'} / ${c.lower_tolerance !== null ? c.lower_tolerance : '-0'}</span>
                </div>
                <div class="inspector-kv-item">
                    <span class="kv-key">Quantity</span>
                    <span class="kv-val">${c.quantity || 1}X</span>
                </div>
                <div class="inspector-kv-item">
                    <span class="kv-key">Fit / Thread</span>
                    <span class="kv-val">${c.fit_class || c.thread_spec || '-'}</span>
                </div>
                <div class="inspector-kv-item" style="grid-column: span 2;">
                    <span class="kv-key">Raw OCR Text Stream</span>
                    <span class="kv-val" style="color:var(--text-secondary); font-size:0.78rem;">${escapeHtml(c.raw_ocr_text || '-')}</span>
                </div>
            </div>
        </div>

        <div class="inspector-card">
            <span class="inspector-card-title">Metrology Measurement Input</span>
            <div style="display:flex; gap:10px; align-items:center;">
                <input type="number" step="0.001" id="inspector-measured-input" 
                       class="measured-input ${status === 'PASS' ? 'pass' : (status === 'FAIL' ? 'fail' : '')}" 
                       style="flex:1; padding:8px 12px; font-size:1rem;" 
                       value="${measuredVal !== null ? measuredVal : ''}" placeholder="Enter measured value...">
                <button class="btn btn-save" id="inspector-save-single-btn">Update</button>
            </div>
            <div style="margin-top: 10px; padding-top: 10px; border-top: 1px dashed var(--border-glass); display: flex; justify-content: flex-end;">
                <button class="btn btn-delete" id="inspector-delete-btn" style="padding: 6px 12px; font-size: 0.78rem;">🗑️ Delete Balloon #${bNum}</button>
            </div>
        </div>
    `;

    // Inspector input listener
    const inspInput = document.getElementById("inspector-measured-input");
    const inspBtn = document.getElementById("inspector-save-single-btn");
    const inspDeleteBtn = document.getElementById("inspector-delete-btn");

    const toggleEditBtn = document.getElementById("toggle-edit-callout-btn");
    const editForm = document.getElementById("edit-callout-form");
    const saveEditBtn = document.getElementById("save-edit-callout-btn");
    const editCalloutInput = document.getElementById("edit-input-callout");
    const editNominalInput = document.getElementById("edit-input-nominal");
    const editTolPlusInput = document.getElementById("edit-input-tol-plus");
    const editTolMinusInput = document.getElementById("edit-input-tol-minus");

    if (editCalloutInput) {
        editCalloutInput.addEventListener("input", (e) => {
            const parsed = parseSemanticsFromCalloutText(e.target.value);
            if (parsed.nominal !== null && editNominalInput) editNominalInput.value = parsed.nominal;
            if (parsed.tolPlus !== null && editTolPlusInput) editTolPlusInput.value = parsed.tolPlus;
            if (parsed.tolMinus !== null && editTolMinusInput) editTolMinusInput.value = parsed.tolMinus;
        });
    }

    if (toggleEditBtn && editForm) {
        toggleEditBtn.addEventListener("click", () => {
            editForm.classList.toggle("hidden");
        });
    }

    if (saveEditBtn) {
        saveEditBtn.addEventListener("click", () => {
            saveCalloutEdits(bNum);
        });
    }

    if (inspInput && inspBtn) {
        inspBtn.addEventListener("click", () => {
            handleMeasurementInput(bNum, inspInput.value, c);
            const tableInput = document.querySelector(`.measured-input[data-balloon="${bNum}"]`);
            if (tableInput) tableInput.value = inspInput.value;
        });
    }

    if (inspDeleteBtn) {
        inspDeleteBtn.addEventListener("click", () => {
            deleteCharacteristic(bNum);
        });
    }
}

function parseSemanticsFromCalloutText(text) {
    if (!text) return { nominal: null, tolPlus: null, tolMinus: null, minL: null, maxL: null };

    // 1. Plus-minus tolerance "12.5 ±0.05" or "12.5 +/- 0.05"
    const pmMatch = text.match(/([+-]?\d+(?:\.\d+)?)\s*(?:±|\+\/-|\+-)\s*(\d+(?:\.\d+)?)/);
    if (pmMatch) {
        const nom = parseFloat(pmMatch[1]);
        const tol = parseFloat(pmMatch[2]);
        return { nominal: nom, tolPlus: tol, tolMinus: -tol, minL: nom - tol, maxL: nom + tol };
    }

    // 2. Dual tolerance "12.5 +0.1/-0.05"
    const ulMatch = text.match(/([+-]?\d+(?:\.\d+)?)\s*\+(\d+(?:\.\d+)?)\s*\/\s*-(\d+(?:\.\d+)?)/);
    if (ulMatch) {
        const nom = parseFloat(ulMatch[1]);
        const tp = parseFloat(ulMatch[2]);
        const tm = -parseFloat(ulMatch[3]);
        return { nominal: nom, tolPlus: tp, tolMinus: tm, minL: nom + tm, maxL: nom + tp };
    }

    // 3. Simple number "1" or "Ø25.4" or "R10"
    const numMatch = text.match(/([+-]?\d+(?:\.\d+)?)/);
    if (numMatch) {
        const nom = parseFloat(numMatch[1]);
        return { nominal: nom, tolPlus: null, tolMinus: null, minL: nom, maxL: nom };
    }

    return { nominal: null, tolPlus: null, tolMinus: null, minL: null, maxL: null };
}

function saveCalloutEdits(bNum) {
    if (!state.reportData || !state.reportData.characteristics) return;
    const char = state.reportData.characteristics.find(c => c.balloon_number === bNum);
    if (!char) return;

    const calloutInput = document.getElementById("edit-input-callout");
    const categoryInput = document.getElementById("edit-input-category");
    const nominalInput = document.getElementById("edit-input-nominal");
    const tolPlusInput = document.getElementById("edit-input-tol-plus");
    const tolMinusInput = document.getElementById("edit-input-tol-minus");

    const newText = calloutInput ? calloutInput.value.trim() : "";
    char.cleaned_text = newText;
    char.raw_ocr_text = newText;

    if (categoryInput) char.characteristic_type = categoryInput.value;

    const parsed = parseSemanticsFromCalloutText(newText);

    const userNominal = nominalInput && nominalInput.value.trim() !== "" ? parseFloat(nominalInput.value) : null;
    const userTolPlus = tolPlusInput && tolPlusInput.value.trim() !== "" ? parseFloat(tolPlusInput.value) : null;
    const userTolMinus = tolMinusInput && tolMinusInput.value.trim() !== "" ? parseFloat(tolMinusInput.value) : null;

    // Use user explicit input if provided, otherwise auto-parsed semantic values!
    const finalNominal = userNominal !== null ? userNominal : parsed.nominal;
    const finalTolPlus = userTolPlus !== null ? userTolPlus : parsed.tolPlus;
    const finalTolMinus = userTolMinus !== null ? userTolMinus : parsed.tolMinus;

    char.nominal_value = finalNominal;
    char.upper_tolerance = finalTolPlus;
    char.lower_tolerance = finalTolMinus;

    if (finalNominal !== null) {
        char.min_limit = finalTolMinus !== null ? finalNominal + finalTolMinus : (parsed.minL !== null ? parsed.minL : finalNominal);
        char.max_limit = finalTolPlus !== null ? finalNominal + finalTolPlus : (parsed.maxL !== null ? parsed.maxL : finalNominal);
    } else {
        char.min_limit = null;
        char.max_limit = null;
    }

    renderFaiTable();
    renderInspector();
    drawCanvas();
}

function openAddBalloonModal(imgX, imgY) {
    state.pendingBalloonPos = { x: Math.round(imgX), y: Math.round(imgY) };
    const chars = (state.reportData && state.reportData.characteristics) ? state.reportData.characteristics : [];
    const maxNum = chars.reduce((max, c) => Math.max(max, c.balloon_number || 0), 0);
    const nextNum = maxNum + 1;

    if (dom.addInputBalloonNum) dom.addInputBalloonNum.value = nextNum;
    if (dom.addInputCategory) dom.addInputCategory.value = "LINEAR";
    if (dom.addInputCallout) dom.addInputCallout.value = "";
    if (dom.addInputNominal) dom.addInputNominal.value = "";
    if (dom.addInputTolPlus) dom.addInputTolPlus.value = "";
    if (dom.addInputTolMinus) dom.addInputTolMinus.value = "";

    if (dom.addBalloonModal) dom.addBalloonModal.classList.remove("hidden");
}

function closeAddBalloonModal() {
    if (dom.addBalloonModal) dom.addBalloonModal.classList.add("hidden");
    state.pendingBalloonPos = null;
}

function submitAddBalloon() {
    if (!state.reportData || !state.pendingBalloonPos) return;

    const bNum = parseInt(dom.addInputBalloonNum.value, 10);
    const category = dom.addInputCategory.value || "LINEAR";
    const callout = dom.addInputCallout.value.trim() || "0.0";
    const nomVal = dom.addInputNominal.value !== "" ? parseFloat(dom.addInputNominal.value) : null;
    const tolPlus = dom.addInputTolPlus.value !== "" ? parseFloat(dom.addInputTolPlus.value) : null;
    const tolMinus = dom.addInputTolMinus.value !== "" ? parseFloat(dom.addInputTolMinus.value) : null;

    let minL = null;
    let maxL = null;
    if (nomVal !== null) {
        minL = tolMinus !== null ? nomVal + tolMinus : nomVal;
        maxL = tolPlus !== null ? nomVal + tolPlus : nomVal;
    }

    const newChar = {
        balloon_number: bNum,
        characteristic_type: category,
        cleaned_text: callout,
        raw_ocr_text: callout,
        nominal_value: nomVal,
        upper_tolerance: tolPlus,
        lower_tolerance: tolMinus,
        min_limit: minL,
        max_limit: maxL,
        units: "mm",
        confidence: 1.0,
        status: "UNMEASURED",
        balloon_center: { x: state.pendingBalloonPos.x, y: state.pendingBalloonPos.y },
        bounding_box: [state.pendingBalloonPos.x - 30, state.pendingBalloonPos.y - 15, 60, 30]
    };

    if (!state.reportData.characteristics) state.reportData.characteristics = [];
    state.reportData.characteristics.push(newChar);
    state.reportData.total_characteristics = state.reportData.characteristics.length;

    closeAddBalloonModal();
    setInteractionMode("pan");

    updateDocumentMetrics();
    renderFaiTable();
    selectCharacteristic(bNum, true);
    drawCanvas();
}

function deleteCharacteristic(bNum) {
    if (!state.reportData || !state.reportData.characteristics) return;

    if (!confirm(`Are you sure you want to delete Balloon #${bNum}?`)) return;

    state.reportData.characteristics = state.reportData.characteristics.filter(c => c.balloon_number !== bNum);
    state.reportData.total_characteristics = state.reportData.characteristics.length;
    delete state.measurements[bNum];

    if (state.selectedBalloonNumber === bNum) {
        state.selectedBalloonNumber = null;
        if (dom.tabSelectedBadge) dom.tabSelectedBadge.textContent = "None";
    }

    updateDocumentMetrics();
    renderFaiTable();
    renderInspector();
    drawCanvas();
}

/* ==========================================================================
   Global Search & Filter Bar
   ========================================================================== */
function handleSearch() {
    const query = dom.globalSearch.value.trim();
    state.searchQuery = query;

    if (query) {
        dom.clearSearchBtn.classList.remove("hidden");
        const chars = getFilteredCharacteristics();
        dom.searchMatchCount.textContent = `${chars.length} matches`;
        dom.searchMatchCount.classList.remove("hidden");
    } else {
        dom.clearSearchBtn.classList.add("hidden");
        dom.searchMatchCount.classList.add("hidden");
    }

    renderFaiTable();
    drawCanvas();
}

/* ==========================================================================
   Exports & Server Actions
   ========================================================================== */
function triggerExport(fileType) {
    if (!state.currentDocId) {
        alert("Please select a document first.");
        return;
    }
    const downloadUrl = `/api/download/${state.currentDocId}/${fileType}`;
    const link = document.createElement("a");
    link.href = downloadUrl;
    link.download = "";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

async function saveMeasurementsToServer() {
    if (!state.currentDocId) return;

    const measurementsList = Object.keys(state.measurements).map(k => ({
        balloon_number: parseInt(k, 10),
        measured_value: state.measurements[k].measured_value,
        status: state.measurements[k].status,
        notes: state.measurements[k].notes
    }));

    try {
        // 1. Save measurements
        const res1 = await fetch(`/api/measurements/${state.currentDocId}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ measurements: measurementsList })
        });
        if (!res1.ok) throw new Error("Failed to save measurements");

        // 2. Save characteristics (additions, moves, deletions)
        if (state.reportData && state.reportData.characteristics) {
            const res2 = await fetch(`/api/characteristics/${state.currentDocId}`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ characteristics: state.reportData.characteristics })
            });
            if (!res2.ok) throw new Error("Failed to save updated characteristics");
        }

        alert("Measurements and canvas balloon edits successfully saved!");
    } catch (err) {
        console.error("Save error:", err);
        alert(`Error saving inspections: ${err.message}`);
    }
}

async function handleFileUpload(file) {
    if (!file) return;

    dom.dropZone.classList.add("hidden");
    dom.pipelineStepper.classList.remove("hidden");

    // Animate pipeline stages
    animatePipelineStep(1);

    const useYolo = state.useYolo !== false;
    const formData = new FormData();
    formData.append("file", file);
    formData.append("use_yolo", useYolo);

    try {
        setTimeout(() => animatePipelineStep(2), 1500);
        setTimeout(() => animatePipelineStep(3), 3500);
        setTimeout(() => animatePipelineStep(4), 5500);
        setTimeout(() => animatePipelineStep(5), 7500);

        const res = await fetch("/api/upload", {
            method: "POST",
            body: formData
        });

        if (!res.ok) throw new Error(await res.text());

        const report = await res.json();
        dom.uploadModal.classList.add("hidden");

        // Refresh documents and switch
        await fetchDocumentsList();
        dom.docSelect.value = report.doc_id;
        loadDocument(report.doc_id);
    } catch (err) {
        console.error("Upload failed:", err);
        alert(`Pipeline error: ${err.message}`);
        dom.uploadModal.classList.add("hidden");
    }
}

function animatePipelineStep(stepNum) {
    for (let i = 1; i <= 5; i++) {
        const step = document.getElementById(`step-${i}`);
        if (i < stepNum) {
            step.className = "step-item completed";
        } else if (i === stepNum) {
            step.className = "step-item active";
        } else {
            step.className = "step-item";
        }
    }
}

async function processDocument(docId) {
    const useYolo = state.useYolo !== false;
    showViewportLoading(`Running AI Pipeline on ${docId} (YOLO: ${useYolo ? 'ON' : 'OFF'})...`);
    try {
        const res = await fetch(`/api/process/${docId}?use_yolo=${useYolo}`, { method: "POST" });
        if (!res.ok) throw new Error(await res.text());
        await fetchDocumentsList();
        loadDocument(docId);
    } catch (err) {
        console.error("Process error:", err);
        alert(`Processing failed: ${err.message}`);
    } finally {
        hideViewportLoading();
    }
}

function escapeHtml(str) {
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}
