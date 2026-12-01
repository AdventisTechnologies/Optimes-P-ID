/**
 * CadOCR & Auto-Ballooning FAI Suite - Client Application
 * Interactive High-DPI Canvas Viewer, Multi-Branch Layer Engine,
 * AS9102 FAI Table, BOM Inventory, QA & Metrology Sync.
 */

// Backend API Base URL (auto-switches between relative for port 7500 and absolute for live-server)
const API_BASE = (window.location.port === "7500") ? "" : "http://127.0.0.1:7500";

// Global State
const state = {
    documents: [],
    currentDocId: null,
    reportData: null,
    activeLayer: "auto_ballooned",
    
    // Layer and overlay switches
    showBalloons: true,
    showBoxes: true,
    showConnectors: true,
    maxDistance: 350,
    tagFilterMode: "standard",
    associationData: null,
    hoveredAssociationId: null,
    selectedAssociationId: null,
    useYolo: true,

    // Tag Mapping & Custom Assignment (Connector Mode)
    customMappings: {},
    connectMode: false,
    connectStep: 1, // 1 = Waiting to select Tag (serial number), 2 = Waiting to select Instrument
    selectedTagForConnect: null, // Holds the Step 1 selected Tag characteristic
    connectMousePos: null, // Dynamic mouse coordinate {x, y} for rubber-band vector guideline in Step 2
    mappingFilter: "ALL",
    mappingSearch: "",
    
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
    cleanDrawingImage: null,
    imageLoaded: false,
    imageWidth: 0,
    imageHeight: 0,
    imageLayersCache: {},

    // Highlight & Exclusive Focus
    bomFilter: null,
    qaHighlightItem: null,
    
    // Mini-map
    minimapImage: null,

    // Multi-page document state
    currentPage: 1,
    totalPages: 1,
    processedPages: [],
    isMultipage: false,
    sheetScope: "current" // "current" (default) or "all"
};

// Category Color Scheme
// P&ID Category Color Scheme
const CATEGORY_COLORS = {
    "VALVE": { bg: "rgba(239, 68, 68, 0.2)", stroke: "#ef4444", text: "#fca5a5" },
    "BALL_VALVE": { bg: "rgba(249, 115, 22, 0.2)", stroke: "#f97316", text: "#fdba74" },
    "CHECK_VALVE": { bg: "rgba(16, 185, 129, 0.2)", stroke: "#10b981", text: "#6ee7b7" },
    "CONTROL_VALVE": { bg: "rgba(168, 85, 247, 0.2)", stroke: "#a855f7", text: "#d8b4fe" },
    "RELIEF_VALVE": { bg: "rgba(244, 63, 94, 0.2)", stroke: "#f43f5e", text: "#fda4af" },
    "GATE_VALVE": { bg: "rgba(6, 182, 212, 0.2)", stroke: "#06b6d4", text: "#67e8f9" },
    "GLOBE_VALVE": { bg: "rgba(14, 165, 233, 0.2)", stroke: "#0ea5e9", text: "#7dd3fc" },
    "BUTTERFLY_VALVE": { bg: "rgba(236, 72, 153, 0.2)", stroke: "#ec4899", text: "#f472b6" },
    "MOTOR_VALVE": { bg: "rgba(99, 102, 241, 0.2)", stroke: "#6366f1", text: "#a5b4fc" },
    "INSTRUMENT": { bg: "rgba(234, 179, 8, 0.2)", stroke: "#eab308", text: "#fef08a" },
    "MOTOR": { bg: "rgba(59, 130, 246, 0.25)", stroke: "#3b82f6", text: "#93c5fd" },
    "EQUIPMENT": { bg: "rgba(59, 130, 246, 0.25)", stroke: "#3b82f6", text: "#93c5fd" },
    "PUMP": { bg: "rgba(59, 130, 246, 0.25)", stroke: "#3b82f6", text: "#93c5fd" },
    "TANK": { bg: "rgba(59, 130, 246, 0.25)", stroke: "#3b82f6", text: "#93c5fd" },
    "LINE": { bg: "rgba(20, 184, 166, 0.2)", stroke: "#14b8a6", text: "#5eead4" },
    "NOTE": { bg: "rgba(100, 116, 139, 0.2)", stroke: "#64748b", text: "#cbd5e1" },
    "TAG": { bg: "rgba(168, 85, 247, 0.2)", stroke: "#a855f7", text: "#d8b4fe" },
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
        toggleConnectors: document.getElementById("toggle-pid-connectors"),
        sliderMaxDist: document.getElementById("slider-max-dist"),
        sliderMaxDistVal: document.getElementById("slider-max-dist-val"),
        
        viewport: document.getElementById("canvas-viewport"),
        canvas: document.getElementById("drawing-canvas"),
        canvasHighlightHud: document.getElementById("canvas-highlight-hud"),
        highlightHudText: document.getElementById("highlight-hud-text"),
        highlightHudClearBtn: document.getElementById("highlight-hud-clear-btn"),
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
        tabBomCount: document.getElementById("tab-bom-count"),
        tabOrphanCount: document.getElementById("tab-orphan-count"),
        tabContentFai: document.getElementById("tab-content-fai-table"),
        tabContentBom: document.getElementById("tab-content-bom-inventory"),
        tabContentQa: document.getElementById("tab-content-qa-diagnostics"),
        
        bomKpiTagged: document.getElementById("bom-kpi-tagged"),
        bomKpiRate: document.getElementById("bom-kpi-rate"),
        bomKpiValves: document.getElementById("bom-kpi-valves"),
        bomKpiInst: document.getElementById("bom-kpi-inst"),
        bomSearchInput: document.getElementById("bom-search-input"),
        btnExportBomCsv: document.getElementById("btn-export-bom-csv"),
        btnExportBomJson: document.getElementById("btn-export-bom-json"),
        bomTableBody: document.getElementById("bom-table-body"),
        
        qaOrphanTagsCount: document.getElementById("qa-orphan-tags-count"),
        qaUntaggedSymbolsCount: document.getElementById("qa-untagged-symbols-count"),
        qaOrphanTagsList: document.getElementById("qa-orphan-tags-list"),
        qaUntaggedSymbolsList: document.getElementById("qa-untagged-symbols-list"),
        
        sheetPills: document.querySelectorAll(".sheet-pill-btn"),
        scopeCurPageNum: document.getElementById("scope-cur-page-num"),
        typePills: document.querySelectorAll(".type-pill"),
        statusPills: document.querySelectorAll(".status-pill-btn"),
        faiTableBody: document.getElementById("fai-table-body"),
        
        metricTotal: document.getElementById("metric-total"),
        metricPassed: document.getElementById("metric-passed"),
        metricFailed: document.getElementById("metric-failed"),
        metricPending: document.getElementById("metric-pending"),
        saveMeasurementsBtn: document.getElementById("save-measurements-btn"),
        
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
        addInputTolMinus: document.getElementById("add-input-tol-minus"),

        // Multi-page controls
        pageNavWrapper: document.getElementById("page-nav-wrapper"),
        prevPageBtn: document.getElementById("prev-page-btn"),
        nextPageBtn: document.getElementById("next-page-btn"),
        pageSelect: document.getElementById("page-select"),
        totalPagesCount: document.getElementById("total-pages-count"),

        // Process options modal
        processPagesModal: document.getElementById("process-pages-modal"),
        processModalCloseBtn: document.getElementById("process-modal-close-btn"),
        processModalCancelBtn: document.getElementById("process-modal-cancel-btn"),
        processModalConfirmBtn: document.getElementById("process-modal-confirm-btn"),
        processModalDocTitle: document.getElementById("process-modal-doc-title"),
        processModalPageInfo: document.getElementById("process-modal-page-info"),
        processAllCount: document.getElementById("process-all-count"),
        processCurrentPageNum: document.getElementById("process-current-page-num"),
        scopeAllPages: document.getElementById("scope-all-pages"),
        scopeCurrentPage: document.getElementById("scope-current-page"),
        scopeCustomPages: document.getElementById("scope-custom-pages"),
        customPagesInputBox: document.getElementById("custom-pages-input-box"),
        customPagesInput: document.getElementById("custom-pages-input"),
        processModalToggleYolo: document.getElementById("process-modal-toggle-yolo"),
        processModalYoloLabel: document.getElementById("process-modal-yolo-label"),

        uploadPagesInput: document.getElementById("upload-pages-input"),

        // Tag Mapping Tab & Interactive Connect Mode
        tabContentMapping: document.getElementById("tab-content-tag-mapping"),
        tabMappingCount: document.getElementById("tab-mapping-count"),
        btnToggleConnectMode: document.getElementById("btn-toggle-connect-mode"),
        connectModeLabel: document.getElementById("connect-mode-label"),
        connectModeBanner: document.getElementById("connect-mode-banner"),
        connectModeStepText: document.getElementById("connect-mode-step-text"),
        btnCancelConnect: document.getElementById("btn-cancel-connect"),
        btnSaveMappings: document.getElementById("btn-save-mappings"),
        mappingSearchInput: document.getElementById("mapping-search-input"),
        mappingPills: document.querySelectorAll(".mapping-pill"),
        mappingListContainer: document.getElementById("mapping-list-container"),
        countMapAll: document.getElementById("count-map-all"),
        countMapMapped: document.getElementById("count-map-mapped"),
        countMapUnmapped: document.getElementById("count-map-unmapped")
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
    if (dom.toggleConnectors) {
        dom.toggleConnectors.addEventListener("change", (e) => {
            state.showConnectors = e.target.checked;
            drawCanvas();
        });
    }
    if (dom.sliderMaxDist) {
        let debounceTimer = null;
        dom.sliderMaxDist.addEventListener("input", (e) => {
            const val = e.target.value;
            if (dom.sliderMaxDistVal) dom.sliderMaxDistVal.textContent = `${val}px`;
            state.maxDistance = parseFloat(val);
            clearTimeout(debounceTimer);
            debounceTimer = setTimeout(() => {
                fetchPIDAssociations();
            }, 120);
        });
    }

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
                openProcessPagesModal();
            } else {
                alert("Please select a document first.");
            }
        });
    }

    // Multi-page navigation listeners
    if (dom.prevPageBtn) {
        dom.prevPageBtn.addEventListener("click", () => switchPage(state.currentPage - 1));
    }
    if (dom.nextPageBtn) {
        dom.nextPageBtn.addEventListener("click", () => switchPage(state.currentPage + 1));
    }
    if (dom.pageSelect) {
        dom.pageSelect.addEventListener("change", (e) => switchPage(parseInt(e.target.value, 10)));
    }

    // Process pages modal listeners
    if (dom.processModalCloseBtn) dom.processModalCloseBtn.addEventListener("click", closeProcessPagesModal);
    if (dom.processModalCancelBtn) dom.processModalCancelBtn.addEventListener("click", closeProcessPagesModal);
    if (dom.processModalConfirmBtn) dom.processModalConfirmBtn.addEventListener("click", executeProcessFromModal);

    if (dom.scopeAllPages) {
        dom.scopeAllPages.addEventListener("change", () => {
            if (dom.customPagesInputBox) dom.customPagesInputBox.classList.add("hidden");
        });
    }
    if (dom.scopeCurrentPage) {
        dom.scopeCurrentPage.addEventListener("change", () => {
            if (dom.customPagesInputBox) dom.customPagesInputBox.classList.add("hidden");
        });
    }
    if (dom.scopeCustomPages) {
        dom.scopeCustomPages.addEventListener("change", () => {
            if (dom.customPagesInputBox) {
                dom.customPagesInputBox.classList.remove("hidden");
                if (dom.customPagesInput) dom.customPagesInput.focus();
            }
        });
    }

    if (dom.processModalToggleYolo) {
        dom.processModalToggleYolo.addEventListener("change", (e) => {
            if (dom.processModalYoloLabel) {
                dom.processModalYoloLabel.textContent = e.target.checked ? "CAD YOLO Model: ON" : "CAD YOLO Model: OFF";
                dom.processModalYoloLabel.style.color = e.target.checked ? "var(--accent-cyan)" : "var(--text-secondary)";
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
            
            // Hide all tab panes
            document.querySelectorAll(".panel-section .tab-pane").forEach(p => p.classList.remove("active"));
            
            if (tab.dataset.tab === "fai-table") {
                if (dom.tabContentFai) dom.tabContentFai.classList.add("active");
            } else if (tab.dataset.tab === "bom-inventory") {
                if (dom.tabContentBom) dom.tabContentBom.classList.add("active");
                renderBomTable();
            } else if (tab.dataset.tab === "qa-diagnostics") {
                if (dom.tabContentQa) dom.tabContentQa.classList.add("active");
                renderQaDiagnostics();
            } else if (tab.dataset.tab === "tag-mapping") {
                if (dom.tabContentMapping) dom.tabContentMapping.classList.add("active");
                renderTagMappingSection();
            }
        });
    });

    // Tag Mapping toolbar listeners
    if (dom.btnToggleConnectMode) {
        dom.btnToggleConnectMode.addEventListener("click", () => {
            toggleConnectMode(!state.connectMode);
        });
    }
    if (dom.btnCancelConnect) {
        dom.btnCancelConnect.addEventListener("click", () => {
            toggleConnectMode(false);
        });
    }
    if (dom.btnSaveMappings) {
        dom.btnSaveMappings.addEventListener("click", async () => {
            await saveCustomMappingsToServer();
            alert("✓ Custom P&ID tag mappings saved successfully!");
        });
    }
    if (dom.mappingSearchInput) {
        dom.mappingSearchInput.addEventListener("input", (e) => {
            state.mappingSearch = e.target.value.toLowerCase();
            renderTagMappingSection();
        });
    }
    if (dom.mappingPills) {
        dom.mappingPills.forEach(pill => {
            pill.addEventListener("click", () => {
                dom.mappingPills.forEach(p => p.classList.remove("active"));
                pill.classList.add("active");
                state.mappingFilter = pill.dataset.mapFilter || "ALL";
                renderTagMappingSection();
            });
        });
    }

    if (dom.mappingListContainer) {
        dom.mappingListContainer.addEventListener("mouseover", (e) => {
            const card = e.target.closest(".mapping-card");
            if (card && card.dataset.balloon) {
                const bNum = parseInt(card.dataset.balloon, 10);
                if (state.hoveredBalloonNumber !== bNum) {
                    state.hoveredBalloonNumber = bNum;
                    drawCanvas();
                }
            }
        });
        dom.mappingListContainer.addEventListener("mouseout", (e) => {
            const card = e.target.closest(".mapping-card");
            if (card) {
                state.hoveredBalloonNumber = null;
                drawCanvas();
            }
        });
    }

    // BOM search & export listeners
    if (dom.bomSearchInput) {
        dom.bomSearchInput.addEventListener("input", (e) => {
            renderBomTable(e.target.value);
        });
    }
    if (dom.btnExportBomCsv) {
        dom.btnExportBomCsv.addEventListener("click", () => {
            if (!state.currentDocId) return;
            const p = state.isMultipage ? `page=${state.currentPage}&` : "";
            window.open(`${API_BASE}/api/pid/bom/export/${state.currentDocId}?${p}format=csv&max_distance=${state.maxDistance}`, "_blank");
        });
    }
    if (dom.btnExportBomJson) {
        dom.btnExportBomJson.addEventListener("click", () => {
            if (!state.currentDocId) return;
            const p = state.isMultipage ? `page=${state.currentPage}&` : "";
            window.open(`${API_BASE}/api/pid/bom/export/${state.currentDocId}?${p}format=json&max_distance=${state.maxDistance}`, "_blank");
        });
    }

    // Sheet Scope filter pills (Current Sheet vs All Sheets)
    if (dom.sheetPills) {
        dom.sheetPills.forEach(pill => {
            pill.addEventListener("click", () => {
                dom.sheetPills.forEach(p => p.classList.remove("active"));
                pill.classList.add("active");
                state.sheetScope = pill.dataset.scope || "current";
                renderFaiTable();
                updateFilterPillCounts();
            });
        });
    }

    // Type filter pills & Sub-type pills
    dom.typePills.forEach(pill => {
        pill.addEventListener("click", () => {
            dom.typePills.forEach(p => p.classList.remove("active"));
            pill.classList.add("active");
            state.typeFilter = pill.dataset.filter;
            state.bomFilter = null;
            state.selectedBalloonNumber = null;
            state.qaHighlightItem = null;

            document.querySelectorAll(".bom-row").forEach(r => r.classList.remove("active"));
            document.querySelectorAll(".fai-table tbody tr").forEach(r => r.classList.remove("selected"));

            updateHighlightHUD();
            renderFaiTable();
            drawCanvas();
            if (state.typeFilter !== "ALL") {
                fitHighlightedItems();
            }
        });
    });

    // Status filter pills
    dom.statusPills.forEach(pill => {
        pill.addEventListener("click", () => {
            dom.statusPills.forEach(p => p.classList.remove("active"));
            pill.classList.add("active");
            state.statusFilter = pill.dataset.status;
            state.bomFilter = null;
            state.selectedBalloonNumber = null;
            state.qaHighlightItem = null;

            document.querySelectorAll(".fai-table tbody tr").forEach(r => r.classList.remove("selected"));

            updateHighlightHUD();
            renderFaiTable();
            drawCanvas();
            if (state.statusFilter !== "ALL") {
                fitHighlightedItems();
            }
        });
    });

    // Highlight HUD clear button
    if (dom.highlightHudClearBtn) {
        dom.highlightHudClearBtn.addEventListener("click", clearAllHighlights);
    }

    // BOM KPI Cards Quick Filter Clicks
    if (dom.bomKpiValves) {
        dom.bomKpiValves.closest(".bom-kpi-card")?.addEventListener("click", () => {
            switchPanelTab("fai-table");
            dom.typePills.forEach(p => p.classList.toggle("active", p.dataset.filter === "VALVE"));
            state.typeFilter = "VALVE";
            state.bomFilter = null;
            state.selectedBalloonNumber = null;
            updateHighlightHUD();
            renderFaiTable();
            drawCanvas();
            fitHighlightedItems();
        });
    }
    if (dom.bomKpiInst) {
        dom.bomKpiInst.closest(".bom-kpi-card")?.addEventListener("click", () => {
            switchPanelTab("fai-table");
            dom.typePills.forEach(p => p.classList.toggle("active", p.dataset.filter === "INSTRUMENT"));
            state.typeFilter = "INSTRUMENT";
            state.bomFilter = null;
            state.selectedBalloonNumber = null;
            updateHighlightHUD();
            renderFaiTable();
            drawCanvas();
            fitHighlightedItems();
        });
    }
    if (dom.bomKpiTagged) {
        dom.bomKpiTagged.closest(".bom-kpi-card")?.addEventListener("click", () => {
            switchPanelTab("fai-table");
            clearAllHighlights();
        });
    }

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
    dom.viewport.addEventListener("mouseleave", () => {
        if (state.hoveredBalloonNumber !== null) {
            state.hoveredBalloonNumber = null;
            hideTooltip();
            document.querySelectorAll(".row-hover-highlight").forEach(el => el.classList.remove("row-hover-highlight"));
            document.querySelectorAll(".card-hover-highlight").forEach(el => el.classList.remove("card-hover-highlight"));
            if (dom.viewport) dom.viewport.style.cursor = state.interactionMode === "add-balloon" ? "crosshair" : "grab";
            drawCanvas();
        }
    });
    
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

    // Interactive Connector Mode: strictly only tags and instruments can be interacted with!
    if (state.connectMode) {
        state.connectMousePos = { x: imgX, y: imgY };
        const prevHover = state.hoveredBalloonNumber;

        if (state.connectStep === 1 || !state.selectedTagForConnect) {
            // STEP 1: ONLY tags containing serial numbers / identifiers can be hovered & interacted with
            const hitTag = findHitTag(imgX, imgY);
            if (hitTag) {
                state.hoveredBalloonNumber = hitTag.balloon_number;
                if (dom.viewport) dom.viewport.style.cursor = "pointer";
                const tagText = (hitTag.cleaned_text || hitTag.raw_ocr_text || hitTag.tag_text || "").trim();
                showCustomTooltip(`🏷️ <strong>Step 1:</strong> Click to select Tag "<strong>${escapeHtml(tagText)}</strong>"`, e.clientX, e.clientY);
            } else {
                state.hoveredBalloonNumber = null;
                hideTooltip();
                if (dom.viewport) dom.viewport.style.cursor = "crosshair";
            }
        } else {
            // STEP 2: ONLY instruments can be hovered & interacted with (or click another tag to update selection)
            const hitInst = findHitInstrument(imgX, imgY);
            if (hitInst) {
                state.hoveredBalloonNumber = hitInst.balloon_number;
                if (dom.viewport) dom.viewport.style.cursor = "pointer";
                const cat = resolvePidType(hitInst);
                const selTagText = (state.selectedTagForConnect.cleaned_text || state.selectedTagForConnect.raw_ocr_text || state.selectedTagForConnect.tag_text || "").trim();
                showCustomTooltip(`⚙️ <strong>Step 2:</strong> Click to map ${cat} #${hitInst.balloon_number} to Tag "<strong>${escapeHtml(selTagText)}</strong>"`, e.clientX, e.clientY);
            } else {
                const hitOtherTag = findHitTag(imgX, imgY);
                if (hitOtherTag && hitOtherTag.balloon_number !== state.selectedTagForConnect.balloon_number) {
                    state.hoveredBalloonNumber = hitOtherTag.balloon_number;
                    if (dom.viewport) dom.viewport.style.cursor = "pointer";
                    const otherText = (hitOtherTag.cleaned_text || hitOtherTag.raw_ocr_text || hitOtherTag.tag_text || "").trim();
                    showCustomTooltip(`🏷️ Click to change Tag selection to "<strong>${escapeHtml(otherText)}</strong>"`, e.clientX, e.clientY);
                } else {
                    state.hoveredBalloonNumber = null;
                    hideTooltip();
                    if (dom.viewport) dom.viewport.style.cursor = "crosshair";
                }
            }
        }

        if (prevHover !== state.hoveredBalloonNumber || state.connectStep === 2) {
            drawCanvas();
        }
        return;
    }

    const prevHover = state.hoveredBalloonNumber;

    // Strict containment highlighting when Connector mode is OFF:
    // Highlight ONLY when the cursor is directly on top of the given text box or instrument symbol
    const hitTag = findHitTag(imgX, imgY);
    if (hitTag) {
        state.hoveredBalloonNumber = hitTag.balloon_number;
        const tagText = extractPureTag(hitTag);
        showCustomTooltip(`🏷️ <strong>Tag:</strong> "<strong>${escapeHtml(tagText || '#' + hitTag.balloon_number)}</strong>" <span style="opacity: 0.7; font-size: 0.72rem;">(#${hitTag.balloon_number})</span>`, e.clientX, e.clientY);
        if (dom.viewport) dom.viewport.style.cursor = "pointer";
    } else {
        const hitInst = findHitInstrument(imgX, imgY);
        if (hitInst) {
            state.hoveredBalloonNumber = hitInst.balloon_number;
            const cat = resolvePidType(hitInst);
            const desc = hitInst.cleaned_text || hitInst.raw_ocr_text || cat;
            showCustomTooltip(`⚙️ <strong>${escapeHtml(cat)}:</strong> #${hitInst.balloon_number} <span style="opacity: 0.7; font-size: 0.72rem;">(${escapeHtml(desc)})</span>`, e.clientX, e.clientY);
            if (dom.viewport) dom.viewport.style.cursor = "pointer";
        } else {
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
                    // Cursor is not directly on any box -> immediately deactivate highlight
                    state.hoveredBalloonNumber = null;
                    hideTooltip();
                    if (dom.viewport) dom.viewport.style.cursor = "grab";
                }
            }
        }
    }

    // Sync hover highlight to DOM tables and mapping cards
    if (prevHover !== state.hoveredBalloonNumber) {
        document.querySelectorAll(".row-hover-highlight").forEach(el => el.classList.remove("row-hover-highlight"));
        document.querySelectorAll(".card-hover-highlight").forEach(el => el.classList.remove("card-hover-highlight"));

        if (state.hoveredBalloonNumber) {
            const tableRow = document.querySelector(`tr[data-balloon="${state.hoveredBalloonNumber}"]`);
            if (tableRow) tableRow.classList.add("row-hover-highlight");

            const mapCard = document.querySelector(`.mapping-card[data-balloon="${state.hoveredBalloonNumber}"]`);
            if (mapCard) {
                mapCard.classList.add("card-hover-highlight");
                mapCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
            }
        }
        drawCanvas();
    }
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

function extractPureTag(item) {
    if (!item) return "";
    let str = "";
    if (typeof item === "string") {
        str = item;
    } else {
        const ocr = (item.raw_ocr_text || "").trim();
        const cleaned = (item.cleaned_text || "").trim();
        const assigned = (item.assigned_tag || item.associated_tag || "").trim();

        const genericTypes = ["VALVE", "BALL_VALVE", "CHECK_VALVE", "CONTROL_VALVE", "GATE_VALVE", "EQUIPMENT", "PUMP", "TANK", "INSTRUMENT", "MOTOR", "COMPONENT"];
        if (ocr && !genericTypes.includes(ocr.toUpperCase()) && !ocr.includes("Object")) {
            str = ocr;
        } else if (assigned) {
            str = assigned;
        } else {
            str = cleaned || ocr;
        }
    }

    let prev = "";
    str = str.trim();
    while (str !== prev) {
        prev = str;
        // Strip nested parentheses wrapper: CATEGORY (...) -> ...
        str = str.replace(/^[A-Z0-9_-]+(?:\s+[A-Z0-9_-]+)*\s*\(\s*(.*)\s*\)$/i, "$1").trim();
        // Strip category prefixes: "VALVE:", "BALL_VALVE:", "NOTE:", etc.
        str = str.replace(/^(?:BALL_VALVE|VALVE|EQUIPMENT|PUMP|TANK|INSTRUMENT|NOTE|COMPONENT|TAG|VALVE_TAG)\s*[:\-]\s*/i, "").trim();
        // Strip "NOTE (...): "
        str = str.replace(/^NOTE\s*\([^)]*\)\s*[:\-]?\s*/i, "").trim();
        // Strip label prefixes: "ball valve tag id", "tag id", "serial no"
        str = str.replace(/^(?:ball\s+valve\s+tag\s+id|valve\s+tag\s+id|tag\s+id|serial\s+no|tag\s+no|tag)\s*[:\-]?\s*/i, "").trim();
        const innerMatch = str.match(/^(?:NOTE|TAG)\s*\(\s*([^)]+)\s*\)$/i);
        if (innerMatch) {
            str = innerMatch[1].trim();
        }
    }
    return str.trim();
}

function handleCanvasClick(e) {
    if (!state.imageLoaded || !state.reportData) return;
    if (state.isDragging) return;
    if (e.target !== dom.canvas) return;

    // Check if clicked element was a canvas HUD or modal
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

    // Interactive Connector Mode: Two-step process
    // 1. First click: select Tag containing serial number of specific instrument
    // 2. Second click: select Instrument to map to previously selected Tag
    if (state.connectMode) {
        if (state.connectStep === 1 || !state.selectedTagForConnect) {
            // STEP 1: Select Tag
            const hitTag = findHitTag(imgX, imgY);
            if (!hitTag) {
                updateConnectBanner("⚠️ Please click a <strong>Tag callout</strong> containing the serial number first.", "banner-warning");
                return;
            }
            const tagText = extractPureTag(hitTag);
            if (!tagText) {
                updateConnectBanner("⚠️ Clicked element has no readable tag text. Please click a valid Tag.", "banner-warning");
                return;
            }
            state.selectedTagForConnect = hitTag;
            state.connectStep = 2;
            state.selectedBalloonNumber = hitTag.balloon_number;
            updateConnectBanner(`🏷️ <strong>Step 1 Selected:</strong> Tag "<strong>${escapeHtml(tagText)}</strong>" (#${hitTag.balloon_number}). <strong>Step 2:</strong> Now click the target Instrument symbol to map...`, "banner-step2");
            drawCanvas();
        } else {
            // STEP 2: Select Instrument to map to Step 1 Tag
            const hitInst = findHitInstrument(imgX, imgY);
            if (!hitInst) {
                // If user clicked another Tag instead, switch Step 1 selection to that Tag
                const hitAnotherTag = findHitTag(imgX, imgY);
                if (hitAnotherTag && hitAnotherTag.balloon_number !== state.selectedTagForConnect.balloon_number) {
                    const newTagText = extractPureTag(hitAnotherTag);
                    if (newTagText) {
                        state.selectedTagForConnect = hitAnotherTag;
                        state.selectedBalloonNumber = hitAnotherTag.balloon_number;
                        updateConnectBanner(`🏷️ <strong>Updated Tag to:</strong> "<strong>${escapeHtml(newTagText)}</strong>" (#${hitAnotherTag.balloon_number}). <strong>Step 2:</strong> Click target Instrument...`, "banner-step2");
                        drawCanvas();
                        return;
                    }
                }
                updateConnectBanner("⚠️ Please click the target <strong>Instrument symbol</strong> on canvas to map.", "banner-warning");
                return;
            }

            // Successfully map Instrument to Tag!
            const instId = hitInst.balloon_number;
            const pureTag = extractPureTag(state.selectedTagForConnect);
            const cat = resolvePidType(hitInst);

            assignCustomMapping(instId, pureTag, state.selectedTagForConnect.balloon_number, cat);

            updateConnectBanner(`✅ <strong>Mapped:</strong> Tag "<strong>${escapeHtml(pureTag)}</strong>" ➔ Instrument <strong>${cat} #${instId}</strong>! Select next Tag or toggle off.`, "banner-success");

            // Reset step for next pair
            state.selectedTagForConnect = null;
            state.connectStep = 1;
            drawCanvas();
        }
        return;
    }

    const hit = findHitTag(imgX, imgY) || findHitBalloonCenterCircle(imgX, imgY) || findHitInstrument(imgX, imgY) || findHitCharacteristic(imgX, imgY);
    if (hit) {
        selectCharacteristic(hit.balloon_number, true);
    }
}

function isTagCharacteristic(c) {
    if (!c) return false;
    const txt = String(c.cleaned_text || c.raw_ocr_text || c.tag_text || "").trim();
    if (!txt) return false;

    // Explicit tag categories
    if (c.characteristic_type === "VALVE_TAG" || c.characteristic_type === "TAG") return true;
    if (c.is_tag) return true;

    // Check if it's an object symbol (instruments, valves, pumps, tanks, motors)
    const cat = resolvePidType(c);
    const isSymbol = c.is_object || [
        "VALVE", "BALL_VALVE", "CHECK_VALVE", "CONTROL_VALVE", "RELIEF_VALVE",
        "GATE_VALVE", "GLOBE_VALVE", "BUTTERFLY_VALVE", "MOTOR_VALVE",
        "INSTRUMENT", "MOTOR", "EQUIPMENT", "PUMP", "TANK", "COMPONENT"
    ].includes(cat);

    if (!isSymbol) {
        return true; // Any OCR text callout containing serial number, tag, line code, or numbers
    }

    // If it's not a YOLO object bounding box and contains alphanumeric tag/serial patterns
    if (!c.is_object && (/\d{3,}/.test(txt) || /^[A-Z]{1,4}\s*[-_]?\s*\d+/i.test(txt))) {
        return true;
    }
    return false;
}

function isInstrumentCharacteristic(c) {
    if (!c) return false;
    if (c.is_object) return true;
    const cat = resolvePidType(c);
    if ([
        "INSTRUMENT", "VALVE", "BALL_VALVE", "CHECK_VALVE", "CONTROL_VALVE", "RELIEF_VALVE",
        "GATE_VALVE", "GLOBE_VALVE", "BUTTERFLY_VALVE", "MOTOR_VALVE", "EQUIPMENT", "PUMP",
        "TANK", "MOTOR", "COMPONENT"
    ].includes(cat)) {
        return true;
    }
    const pType = classifyPidItem(c);
    if (pType === "INSTRUMENT" || pType === "VALVE" || pType === "MOTOR") return true;
    return false;
}

function distanceToBox(px, py, x, y, w, h) {
    const dx = Math.max(x - px, 0, px - (x + w));
    const dy = Math.max(y - py, 0, py - (y + h));
    return Math.hypot(dx, dy);
}

function findHitTag(imgX, imgY) {
    if (!state.reportData || !state.reportData.characteristics) return null;
    const chars = getFilteredCharacteristics(true);
    let bestHit = null;
    let minArea = Infinity;

    for (let c of chars) {
        if (!isTagCharacteristic(c)) continue;
        if (!c.bounding_box || c.bounding_box.length !== 4) continue;
        const [x, y, w, h] = c.bounding_box;
        // Strictly inside the exact bounding box (0px tolerance)
        if (imgX >= x && imgX <= x + w && imgY >= y && imgY <= y + h) {
            const area = w * h;
            if (area < minArea) {
                minArea = area;
                bestHit = c;
            }
        }
    }
    return bestHit;
}

function findHitInstrument(imgX, imgY) {
    if (!state.reportData || !state.reportData.characteristics) return null;
    const chars = getFilteredCharacteristics(true);
    let bestHit = null;
    let minArea = Infinity;

    for (let c of chars) {
        if (!isInstrumentCharacteristic(c)) continue;
        if (!c.bounding_box || c.bounding_box.length !== 4) continue;
        const [x, y, w, h] = c.bounding_box;
        // Strictly inside the exact bounding box (0px tolerance)
        if (imgX >= x && imgX <= x + w && imgY >= y && imgY <= y + h) {
            const area = w * h;
            if (area < minArea) {
                minArea = area;
                bestHit = c;
            }
        }
    }
    return bestHit;
}

function showCustomTooltip(htmlText, screenX, screenY) {
    if (!dom.tooltip || !dom.viewport) return;
    const rect = dom.viewport.getBoundingClientRect();
    let left = screenX - rect.left + 15;
    let top = screenY - rect.top + 15;
    if (left + 280 > rect.width) left = screenX - rect.left - 290;
    if (top + 80 > rect.height) top = screenY - rect.top - 90;

    dom.tooltip.style.left = `${left}px`;
    dom.tooltip.style.top = `${top}px`;
    dom.tooltip.innerHTML = `<div style="padding: 6px 12px; font-size: 0.8rem; font-family: var(--font-sans); color: #fff; background: rgba(5,7,15,0.96); border: 1.5px solid #00f2fe; border-radius: 6px; box-shadow: 0 4px 18px rgba(0,0,0,0.65); white-space: nowrap;">${htmlText}</div>`;
    dom.tooltip.classList.remove("hidden");
}

function updateConnectBanner(htmlMessage, bannerClass = "") {
    if (dom.connectModeBanner) {
        dom.connectModeBanner.className = `connect-mode-banner ${bannerClass}`.trim();
    }
    if (dom.connectModeStepText) {
        dom.connectModeStepText.innerHTML = htmlMessage;
    }
}

function findHitBalloonCenterCircle(imgX, imgY) {
    if (!state.showBalloons || !state.reportData || !state.reportData.characteristics) return null;
    const chars = getFilteredCharacteristics(true);
    // Strict circle hit: exact radius of balloon circle
    const hitRadius = 12 / (state.scale || 1.0);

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
    const chars = getFilteredCharacteristics(true);
    let bestHit = null;
    let minArea = Infinity;

    for (let c of chars) {
        if (!c.bounding_box || c.bounding_box.length !== 4) continue;
        const [x, y, w, h] = c.bounding_box;
        // Strictly inside the exact bounding box (0px tolerance)
        if (imgX >= x && imgX <= x + w && imgY >= y && imgY <= y + h) {
            const area = w * h;
            if (area < minArea) {
                minArea = area;
                bestHit = c;
            }
        }
    }
    return bestHit;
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

    // 1. Draw Active Image Layer (or Clean Master Drawing when highlighting/filtering)
    const highlightActive = isHighlightActive();
    let bgImg = state.currentImage;
    if (highlightActive && state.cleanDrawingImage && (state.activeLayer === "auto_ballooned" || state.activeLayer === "ocr_annotated" || state.activeLayer === "yolo_annotated")) {
        bgImg = state.cleanDrawingImage;
    }

    if (state.imageLoaded && bgImg) {
        ctx.drawImage(bgImg, 0, 0, state.imageWidth, state.imageHeight);
    }

    // 1b. Dimming overlay for spotlight highlight mode
    if (highlightActive && state.imageLoaded) {
        ctx.fillStyle = "rgba(10, 15, 26, 0.48)";
        ctx.fillRect(0, 0, state.imageWidth, state.imageHeight);
    }

    // 2. Draw Interactive Vector Overlays
    if (state.reportData && state.reportData.characteristics) {
        const chars = getFilteredCharacteristics(true);

        // 2a. OCR Bounding Boxes & Spotlight Highlights
        if (state.showBoxes || highlightActive) {
            for (let c of chars) {
                if (!c.bounding_box || c.bounding_box.length !== 4) continue;
                const [x, y, w, h] = c.bounding_box;
                const cat = resolvePidType(c);
                const col = CATEGORY_COLORS[cat] || CATEGORY_COLORS["OTHER"];

                const isSelected = c.balloon_number === state.selectedBalloonNumber;
                const isHovered = c.balloon_number === state.hoveredBalloonNumber;
                const isConnectSource = state.selectedTagForConnect && state.selectedTagForConnect.balloon_number === c.balloon_number;
                const isEligibleTag = state.connectMode && state.connectStep === 1 && isTagCharacteristic(c);
                const isEligibleInst = state.connectMode && state.connectStep === 2 && isInstrumentCharacteristic(c);

                // Lighten / spotlight the drawing underneath the highlighted item (strictly 0px tolerance)
                if (highlightActive) {
                    ctx.save();
                    ctx.fillStyle = "rgba(255, 255, 255, 0.16)";
                    ctx.fillRect(x, y, w, h);
                    ctx.restore();
                }

                // High readability coloring for hovered tag or connector source (strictly 0px bleed)
                if (isHovered) {
                    ctx.save();
                    ctx.lineWidth = 2 / state.scale;
                    ctx.strokeStyle = "#FFE600";
                    ctx.fillStyle = "rgba(255, 230, 0, 0.42)";
                    ctx.fillRect(x, y, w, h);
                    ctx.strokeRect(x, y, w, h);
                    ctx.restore();
                } else if (isConnectSource) {
                    ctx.save();
                    ctx.shadowColor = "#FFE600";
                    ctx.shadowBlur = 20 / state.scale;
                    ctx.lineWidth = 4.2 / state.scale;
                    ctx.strokeStyle = "#FFE600";
                    ctx.fillStyle = "rgba(255, 230, 0, 0.45)";
                    ctx.fillRect(x, y, w, h);
                    ctx.strokeRect(x, y, w, h);
                    ctx.restore();
                } else if (isEligibleTag) {
                    ctx.save();
                    ctx.lineWidth = 2.2 / state.scale;
                    ctx.strokeStyle = "rgba(0, 242, 254, 0.85)";
                    ctx.fillStyle = "rgba(0, 242, 254, 0.15)";
                    ctx.setLineDash([4 / state.scale, 3 / state.scale]);
                    ctx.fillRect(x, y, w, h);
                    ctx.strokeRect(x, y, w, h);
                    ctx.restore();
                } else if (isEligibleInst) {
                    ctx.save();
                    ctx.lineWidth = 2.4 / state.scale;
                    ctx.strokeStyle = "rgba(16, 185, 129, 0.85)";
                    ctx.fillStyle = "rgba(16, 185, 129, 0.16)";
                    ctx.setLineDash([4 / state.scale, 3 / state.scale]);
                    ctx.fillRect(x, y, w, h);
                    ctx.strokeRect(x, y, w, h);
                    ctx.restore();
                } else {
                    ctx.lineWidth = isSelected ? 4.0 / state.scale : (highlightActive ? 2.8 / state.scale : 1.5 / state.scale);
                    ctx.strokeStyle = isSelected ? "#00f2fe" : col.stroke;
                    ctx.fillStyle = isSelected ? "rgba(0, 242, 254, 0.35)" : (highlightActive ? col.bg.replace("0.2", "0.32") : col.bg);
                    ctx.fillRect(x, y, w, h);
                    ctx.strokeRect(x, y, w, h);
                }

                // Category & Callout mini-badge above box in highlight or selection mode
                if (highlightActive || isSelected || isHovered || isConnectSource) {
                    const tagTxt = c.assigned_tag || c.cleaned_text || c.raw_ocr_text || '';
                    let badgeText = `${cat}${tagTxt ? `: ${tagTxt}` : ''}`.slice(0, 36);
                    if (isConnectSource) {
                        badgeText = `🏷️ STEP 1 TAG: ${tagTxt || '#' + c.balloon_number}`;
                    }

                    ctx.font = `bold ${Math.max(9, Math.round((isHovered || isConnectSource ? 13 : 11) / state.scale))}px 'JetBrains Mono', sans-serif`;
                    const metrics = ctx.measureText(badgeText);
                    const padX = (isHovered || isConnectSource ? 8 : 5) / state.scale;
                    const bH = (isHovered || isConnectSource ? 22 : 17) / state.scale;
                    const bW = metrics.width + padX * 2;
                    const bY = Math.max(0, y - bH - 3 / state.scale);

                    if (isHovered || isConnectSource) {
                        ctx.fillStyle = "rgba(5, 7, 15, 0.98)";
                        ctx.fillRect(x, bY, bW, bH);
                        ctx.strokeStyle = "#FFE600";
                        ctx.lineWidth = 2.2 / state.scale;
                        ctx.strokeRect(x, bY, bW, bH);
                        ctx.fillStyle = "#FFE600"; // Luminous gold text for high readability
                    } else {
                        ctx.fillStyle = "rgba(15, 23, 42, 0.94)";
                        ctx.fillRect(x, bY, bW, bH);
                        ctx.strokeStyle = isSelected ? "#00f2fe" : col.stroke;
                        ctx.lineWidth = 1.0 / state.scale;
                        ctx.strokeRect(x, bY, bW, bH);
                        ctx.fillStyle = isSelected ? "#00f2fe" : (col.text || "#ffffff");
                    }
                    ctx.textAlign = "left";
                    ctx.textBaseline = "middle";
                    ctx.fillText(badgeText, x + padX, bY + bH / 2);
                }
            }
        }

        // 2b. Interactive Vector Balloons
        if (state.showBalloons || highlightActive) {
            for (let c of chars) {
                if (!c.balloon_center) continue;
                const bx = c.balloon_center.x;
                const by = c.balloon_center.y;
                const bNum = c.balloon_number;

                const isSelected = bNum === state.selectedBalloonNumber;
                const isHovered = bNum === state.hoveredBalloonNumber;
                const isConnectSource = state.selectedTagForConnect && state.selectedTagForConnect.balloon_number === bNum;
                const radius = (isSelected || isConnectSource ? 22 : 18);

                // Draw Leader Pointer Line from Balloon Center to BBox Center
                if (c.bounding_box && c.bounding_box.length === 4) {
                    const [bx1, by1, bw, bh] = c.bounding_box;
                    const cx = bx1 + bw / 2;
                    const cy = by1 + bh / 2;

                    ctx.beginPath();
                    ctx.moveTo(bx, by);
                    ctx.lineTo(cx, cy);
                    ctx.lineWidth = (isSelected || highlightActive || isConnectSource ? 1.5 : 1.2) / state.scale;
                    ctx.strokeStyle = isConnectSource ? "#FFE600" : (isSelected ? "#00f2fe" : "rgba(255, 0, 127, 0.85)");
                    ctx.setLineDash([3 / state.scale, 3 / state.scale]);
                    ctx.stroke();
                    ctx.setLineDash([]);
                }

                // Balloon Outer Glow / Ring for Selection or Highlight Focus
                if (isSelected || highlightActive || isConnectSource) {
                    const cat = resolvePidType(c);
                    const col = CATEGORY_COLORS[cat] || CATEGORY_COLORS["OTHER"];
                    ctx.beginPath();
                    ctx.arc(bx, by, radius + (isSelected || isConnectSource ? 6 : 4) / state.scale, 0, Math.PI * 2);
                    ctx.strokeStyle = isConnectSource ? "#FFE600" : (isSelected ? "#00f2fe" : col.stroke);
                    ctx.lineWidth = (isSelected || isConnectSource ? 3.5 : 2.2) / state.scale;
                    ctx.stroke();
                }

                // Check Inspection Status (Pass/Fail)
                const measurement = state.measurements[bNum] || {};
                const status = measurement.status || c.status;

                // Balloon Body Circle
                ctx.beginPath();
                ctx.arc(bx, by, radius, 0, Math.PI * 2);

                if (isConnectSource) {
                    ctx.fillStyle = "#d97706";
                } else if (status === "PASS") {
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

        // 2c. P&ID Component-to-Tag Connector Vectors & Canonical Badges (User-Mapped Only)
        if (state.showConnectors && state.customMappings && state.reportData && state.reportData.characteristics) {
            const manualEntries = Object.entries(state.customMappings).filter(([sId, m]) => m && m.tag_text && m.tag_text.trim());
            for (let [sIdStr, m] of manualEntries) {
                const sId = parseInt(sIdStr, 10);
                const symChar = chars.find(c => c.balloon_number === sId);
                if (!symChar) continue;

                // Match tag characteristic by id or tag_text
                let tagChar = null;
                if (m.tag_id) {
                    tagChar = chars.find(c => c.balloon_number === m.tag_id);
                }
                if (!tagChar && m.tag_text) {
                    const cleanT = m.tag_text.trim().toLowerCase();
                    tagChar = chars.find(c => (c.cleaned_text || c.raw_ocr_text || "").trim().toLowerCase() === cleanT);
                }
                if (!tagChar) continue;

                // When in highlight mode, only draw connectors for highlighted items
                if (highlightActive) {
                    const isMatched = chars.some(c => c.balloon_number === sId || (c.cleaned_text && c.cleaned_text.includes(m.tag_text)));
                    if (!isMatched) continue;
                }

                const isHovered = sId === state.hoveredBalloonNumber || tagChar.balloon_number === state.hoveredBalloonNumber;
                const isSelected = sId === state.selectedBalloonNumber || tagChar.balloon_number === state.selectedBalloonNumber;

                const sx = symChar.balloon_center ? symChar.balloon_center.x : (symChar.bounding_box[0] + symChar.bounding_box[2] / 2);
                const sy = symChar.balloon_center ? symChar.balloon_center.y : (symChar.bounding_box[1] + symChar.bounding_box[3] / 2);
                const tx = tagChar.balloon_center ? tagChar.balloon_center.x : (tagChar.bounding_box[0] + tagChar.bounding_box[2] / 2);
                const ty = tagChar.balloon_center ? tagChar.balloon_center.y : (tagChar.bounding_box[1] + tagChar.bounding_box[3] / 2);

                // Glowing vector connector line
                ctx.beginPath();
                ctx.moveTo(sx, sy);
                ctx.lineTo(tx, ty);
                ctx.lineWidth = (isSelected ? 3.8 : (isHovered ? 3.2 : 2.0)) / state.scale;
                ctx.strokeStyle = isSelected ? "#00f2fe" : (isHovered ? "#FFE600" : "rgba(6, 182, 212, 0.85)");
                if (!isHovered && !isSelected) {
                    ctx.setLineDash([5 / state.scale, 4 / state.scale]);
                }
                ctx.stroke();
                ctx.setLineDash([]);

                // Dot endpoints
                ctx.beginPath();
                ctx.arc(sx, sy, (isHovered ? 6 : 4) / state.scale, 0, Math.PI * 2);
                ctx.fillStyle = isSelected ? "#00f2fe" : (isHovered ? "#FFE600" : "#06b6d4");
                ctx.fill();

                ctx.beginPath();
                ctx.arc(tx, ty, (isHovered ? 5.5 : 3.5) / state.scale, 0, Math.PI * 2);
                ctx.fillStyle = isSelected ? "#00f2fe" : (isHovered ? "#FFE600" : "#10b981");
                ctx.fill();

                // Canonical label badge pill midway along vector
                const midX = (sx + tx) / 2;
                const midY = (sy + ty) / 2;
                const catName = resolvePidType(symChar);
                const badgeText = `${catName} #${sId} ➔ ${m.tag_text}`;

                ctx.font = `bold ${Math.round((isHovered ? 12 : 11) / state.scale)}px 'JetBrains Mono', sans-serif`;
                const textMetrics = ctx.measureText(badgeText);
                const padX = (isHovered ? 8 : 6) / state.scale;
                const bw = textMetrics.width + padX * 2;
                const bh = (isHovered ? 20 : 18) / state.scale;

                ctx.fillStyle = "rgba(5, 7, 15, 0.96)";
                ctx.fillRect(midX - bw / 2, midY - bh / 2, bw, bh);
                ctx.strokeStyle = isSelected ? "#00f2fe" : (isHovered ? "#FFE600" : "#00f2fe");
                ctx.lineWidth = (isHovered ? 1.8 : 1.2) / state.scale;
                ctx.strokeRect(midX - bw / 2, midY - bh / 2, bw, bh);

                ctx.fillStyle = isHovered ? "#FFE600" : (isSelected ? "#00f2fe" : "#38bdf8");
                ctx.textAlign = "center";
                ctx.textBaseline = "middle";
                ctx.fillText(badgeText, midX, midY + (0.5 / state.scale));
            }
        }

        // 2d. Interactive Elastic Connector Guideline (Connector Mode Step 2)
        if (state.connectMode && state.connectStep === 2 && state.selectedTagForConnect) {
            const tagChar = state.selectedTagForConnect;
            let tx = 0, ty = 0;
            if (tagChar.balloon_center) {
                tx = tagChar.balloon_center.x;
                ty = tagChar.balloon_center.y;
            } else if (tagChar.bounding_box && tagChar.bounding_box.length === 4) {
                tx = tagChar.bounding_box[0] + tagChar.bounding_box[2] / 2;
                ty = tagChar.bounding_box[1] + tagChar.bounding_box[3] / 2;
            }

            // Target destination: hovered instrument or mouse coordinate
            let dx = state.connectMousePos ? state.connectMousePos.x : tx;
            let dy = state.connectMousePos ? state.connectMousePos.y : ty;
            let targetInst = null;

            if (state.hoveredBalloonNumber) {
                targetInst = chars.find(c => c.balloon_number === state.hoveredBalloonNumber && isInstrumentCharacteristic(c));
                if (targetInst) {
                    if (targetInst.balloon_center) {
                        dx = targetInst.balloon_center.x;
                        dy = targetInst.balloon_center.y;
                    } else if (targetInst.bounding_box && targetInst.bounding_box.length === 4) {
                        dx = targetInst.bounding_box[0] + targetInst.bounding_box[2] / 2;
                        dy = targetInst.bounding_box[1] + targetInst.bounding_box[3] / 2;
                    }
                }
            }

            // Draw glowing elastic guideline
            ctx.save();
            ctx.beginPath();
            ctx.moveTo(tx, ty);
            ctx.lineTo(dx, dy);
            ctx.lineWidth = 3.2 / state.scale;
            ctx.strokeStyle = targetInst ? "#10b981" : "#FFE600";
            ctx.shadowColor = targetInst ? "#10b981" : "#FFE600";
            ctx.shadowBlur = 14 / state.scale;
            ctx.setLineDash([6 / state.scale, 4 / state.scale]);
            ctx.stroke();
            ctx.setLineDash([]);

            // Draw animated pulse rings on endpoints
            ctx.beginPath();
            ctx.arc(tx, ty, 6 / state.scale, 0, Math.PI * 2);
            ctx.fillStyle = "#FFE600";
            ctx.fill();

            ctx.beginPath();
            ctx.arc(dx, dy, (targetInst ? 8 : 5) / state.scale, 0, Math.PI * 2);
            ctx.fillStyle = targetInst ? "#10b981" : "rgba(255, 230, 0, 0.85)";
            ctx.fill();
            ctx.restore();
        }

        // 2e. Top-Layer Proximity Hover Spotlight Focus
        // Renders an unmistakable luminous halo, high-contrast corner reticles, and crisp tag badge whenever cursor is near any tag or symbol
        if (state.hoveredBalloonNumber) {
            const hoveredChar = chars.find(c => c.balloon_number === state.hoveredBalloonNumber);
            if (hoveredChar && hoveredChar.bounding_box && hoveredChar.bounding_box.length === 4) {
                const [hx, hy, hw, hh] = hoveredChar.bounding_box;
                const isTag = isTagCharacteristic(hoveredChar);
                const cat = resolvePidType(hoveredChar);
                const pureTag = extractPureTag(hoveredChar);
                const isConnectSource = state.selectedTagForConnect && state.selectedTagForConnect.balloon_number === hoveredChar.balloon_number;

                ctx.save();
                // 1. Soft radial luminous glow halo
                ctx.shadowColor = isTag ? "#FFE600" : (isConnectSource ? "#00f2fe" : "#00f2fe");
                ctx.shadowBlur = 24 / state.scale;

                // 2. High-visibility animated bounding box fill & border
                ctx.lineWidth = 3.6 / state.scale;
                ctx.strokeStyle = isTag ? "#FFE600" : "#00f2fe";
                ctx.fillStyle = isTag ? "rgba(255, 230, 0, 0.40)" : "rgba(0, 242, 254, 0.32)";
                ctx.fillRect(hx, hy, hw, hh);
                ctx.strokeRect(hx, hy, hw, hh);

                // 3. Crisp white corner reticle brackets for clear visual emphasis
                const cornerLen = Math.max(6 / state.scale, Math.min(14 / state.scale, Math.min(hw, hh) / 2.5));
                ctx.lineWidth = 4.0 / state.scale;
                ctx.strokeStyle = "#ffffff";
                // Top-left
                ctx.beginPath();
                ctx.moveTo(hx, hy + cornerLen); ctx.lineTo(hx, hy); ctx.lineTo(hx + cornerLen, hy);
                ctx.stroke();
                // Top-right
                ctx.beginPath();
                ctx.moveTo(hx + hw - cornerLen, hy); ctx.lineTo(hx + hw, hy); ctx.lineTo(hx + hw, hy + cornerLen);
                ctx.stroke();
                // Bottom-left
                ctx.beginPath();
                ctx.moveTo(hx, hy + hh - cornerLen); ctx.lineTo(hx, hy + hh); ctx.lineTo(hx + cornerLen, hy + hh);
                ctx.stroke();
                // Bottom-right
                ctx.beginPath();
                ctx.moveTo(hx + hw - cornerLen, hy + hh); ctx.lineTo(hx + hw, hy + hh); ctx.lineTo(hx + hw, hy + hh - cornerLen);
                ctx.stroke();

                // 4. Floating Header Pill above the box
                let badgeTitle = "";
                if (isConnectSource) {
                    badgeTitle = `🏷️ STEP 1 TAG: ${pureTag || '#' + hoveredChar.balloon_number}`;
                } else if (isTag) {
                    badgeTitle = `🏷️ TAG: ${pureTag || '#' + hoveredChar.balloon_number}`;
                } else {
                    badgeTitle = `⚙️ ${cat} #${hoveredChar.balloon_number}`;
                }

                ctx.font = `bold ${Math.max(10, Math.round(13 / state.scale))}px 'JetBrains Mono', monospace`;
                const textMetrics = ctx.measureText(badgeTitle);
                const padH = 8 / state.scale;
                const pillW = textMetrics.width + padH * 2;
                const pillH = 24 / state.scale;
                const pillX = hx;
                const pillY = Math.max(4 / state.scale, hy - pillH - (4 / state.scale));

                ctx.fillStyle = "rgba(5, 7, 15, 0.98)";
                ctx.fillRect(pillX, pillY, pillW, pillH);
                ctx.strokeStyle = isTag ? "#FFE600" : "#00f2fe";
                ctx.lineWidth = 2.0 / state.scale;
                ctx.strokeRect(pillX, pillY, pillW, pillH);

                ctx.fillStyle = isTag ? "#FFE600" : "#00f2fe";
                ctx.textAlign = "left";
                ctx.textBaseline = "middle";
                ctx.fillText(badgeTitle, pillX + padH, pillY + pillH / 2);

                ctx.restore();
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

function ensureTooltipTemplate() {
    if (!dom.tooltip) return;
    if (!document.getElementById("tooltip-balloon-pill")) {
        dom.tooltip.innerHTML = `
            <div class="tooltip-header">
                <span id="tooltip-balloon-pill" class="tooltip-balloon-pill">①</span>
                <span id="tooltip-type-pill" class="type-badge">VALVE</span>
                <span id="tooltip-conf-pill" class="conf-badge">99%</span>
            </div>
            <div id="tooltip-callout" class="tooltip-callout"></div>
            <div class="tooltip-meta">
                <span>Tag / Spec: <strong id="tooltip-limits"></strong></span>
            </div>
        `;
    }
}

function showTooltip(char, screenX, screenY) {
    if (!dom.tooltip || !dom.viewport || !char) return;
    ensureTooltipTemplate();
    dom.tooltip.classList.remove("hidden");
    const rect = dom.viewport.getBoundingClientRect();

    let left = screenX - rect.left + 15;
    let top = screenY - rect.top + 15;

    // Prevent overflow
    if (left + 260 > rect.width) left = screenX - rect.left - 270;
    if (top + 120 > rect.height) top = screenY - rect.top - 130;

    dom.tooltip.style.left = `${left}px`;
    dom.tooltip.style.top = `${top}px`;

    const isTag = isTagCharacteristic(char);
    const cat = resolvePidType(char);
    const pureTag = extractPureTag(char);

    const balloonPill = document.getElementById("tooltip-balloon-pill");
    if (balloonPill) {
        balloonPill.textContent = isTag ? `🏷️ #${char.balloon_number}` : `① #${char.balloon_number}`;
        balloonPill.style.background = isTag ? "rgba(255, 230, 0, 0.2)" : "rgba(0, 242, 254, 0.2)";
        balloonPill.style.borderColor = isTag ? "#FFE600" : "#00f2fe";
        balloonPill.style.color = isTag ? "#FFE600" : "#00f2fe";
    }
    
    const typePill = document.getElementById("tooltip-type-pill");
    if (typePill) {
        typePill.textContent = isTag ? "TAG" : cat;
        const col = CATEGORY_COLORS[cat] || CATEGORY_COLORS["OTHER"];
        typePill.style.backgroundColor = isTag ? "rgba(255, 230, 0, 0.15)" : col.bg;
        typePill.style.color = isTag ? "#FFE600" : col.text;
    }

    const confPill = document.getElementById("tooltip-conf-pill");
    if (confPill) {
        confPill.textContent = `${Math.round((char.confidence || 1.0) * 100)}%`;
    }

    const calloutEl = document.getElementById("tooltip-callout");
    if (calloutEl) {
        calloutEl.textContent = pureTag || char.cleaned_text || char.raw_ocr_text || cat;
    }

    const limitsEl = document.getElementById("tooltip-limits");
    if (limitsEl) {
        if (isTag) {
            limitsEl.textContent = `Tag Identifier: "${pureTag || char.cleaned_text || ''}"`;
        } else {
            const isObj = char.is_object || ["VALVE", "EQUIPMENT", "INSTRUMENT", "OBJECT", "TANK", "PUMP", "MOTOR", "REACTOR"].includes(cat);
            if (isObj || (char.min_limit === null && char.max_limit === null)) {
                limitsEl.textContent = isObj ? `P&ID Object: ${char.cleaned_text || cat}` : "Text Callout";
            } else {
                const minL = char.min_limit !== null ? char.min_limit : "-";
                const maxL = char.max_limit !== null ? char.max_limit : "-";
                const units = char.units || "mm";
                limitsEl.textContent = `${minL} ~ ${maxL} ${units}`;
            }
        }
    }
}

function hideTooltip() {
    dom.tooltip.classList.add("hidden");
}

/* ==========================================================================
   Data Fetching & Document Lifecycle
   ========================================================================== */
async function fetchDocumentsList() {
    try {
        const res = await fetch(`${API_BASE}/api/documents`);
        if (!res.ok) throw new Error("Failed to fetch documents");
        const data = await res.json();
        state.documents = data.documents || [];

        renderDocumentSelect();

        // Select Mam's_PID if available, or first processed document
        if (state.documents.length > 0) {
            const preferredDoc = state.documents.find(d => d.id === "Mam's_PID" && d.processed) ||
                                 state.documents.find(d => d.id === "Mam's_PID") ||
                                 state.documents.find(d => d.processed) ||
                                 state.documents[0];
            dom.docSelect.value = preferredDoc.id;
            loadDocument(preferredDoc.id);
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
    window.currentLoadedDocId = docId;
    state.currentDocId = docId;
    state.selectedBalloonNumber = null;
    state.hoveredBalloonNumber = null;

    showViewportLoading("Loading Inspection Report...");

    try {
        const res = await fetch(`${API_BASE}/api/document/${docId}`);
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
        if (dom.metaDocName) dom.metaDocName.textContent = data.drawing_file || docId;
        const curPage = Number(data.current_page || page || 1);
        const pKey = String(curPage);
        const pDims = (data.page_dimensions && data.page_dimensions[pKey]) ? data.page_dimensions[pKey] : data.image_dimensions;
        if (pDims) {
            if (dom.metaDocRes) dom.metaDocRes.textContent = `${pDims.width} x ${pDims.height}`;
            state.imageWidth = pDims.width;
            state.imageHeight = pDims.height;
        }
        if (dom.metaDocCount) dom.metaDocCount.textContent = data.total_characteristics || 0;
        if (dom.tabFaiCount) dom.tabFaiCount.textContent = data.total_characteristics || 0;

        // Multi-page state & UI update
        const totalPages = Number(data.total_pages || 1);
        state.totalPages = totalPages;
        state.isMultipage = totalPages > 1;
        state.processedPages = data.processed_pages || [1];
        state.currentPage = Number(data.current_page || state.processedPages[0] || 1);
        if (dom.scopeCurPageNum) dom.scopeCurPageNum.textContent = state.currentPage;

        if (dom.pageNavWrapper) {
            if (state.isMultipage) {
                dom.pageNavWrapper.classList.remove("hidden");
                if (dom.totalPagesCount) dom.totalPagesCount.textContent = totalPages;
                if (dom.pageSelect) {
                    dom.pageSelect.innerHTML = "";
                    for (let i = 1; i <= totalPages; i++) {
                        const opt = document.createElement("option");
                        opt.value = i;
                        const isProcessed = state.processedPages.includes(i);
                        opt.textContent = `Page ${i}${isProcessed ? ' ✓' : ''}`;
                        dom.pageSelect.appendChild(opt);
                    }
                    dom.pageSelect.value = state.currentPage;
                }
                if (dom.prevPageBtn) dom.prevPageBtn.disabled = (state.currentPage <= 1);
                if (dom.nextPageBtn) dom.nextPageBtn.disabled = (state.currentPage >= totalPages);
            } else {
                dom.pageNavWrapper.classList.add("hidden");
            }
        }

        // Load active image layer
        await loadCurrentLayerImage();

        // Render UI panels
        updateSummaryMetrics();
        renderFaiTable();
        renderInspector();
        await loadCustomMappings();
        fitCanvasToScreen();
        fetchPIDAssociations();
        renderTagMappingSection();
    } catch (err) {
        console.error("Failed to load document:", err);
        alert(`Error loading document '${docId}': ${err.message}`);
    } finally {
        hideViewportLoading();
    }
}

async function switchPage(newPageNum) {
    if (!state.currentDocId) return;
    const targetPage = Number(newPageNum);
    if (isNaN(targetPage) || targetPage < 1 || targetPage > state.totalPages) return;

    state.currentPage = targetPage;
    if (dom.pageSelect) dom.pageSelect.value = targetPage;
    if (dom.prevPageBtn) dom.prevPageBtn.disabled = (targetPage <= 1);
    if (dom.nextPageBtn) dom.nextPageBtn.disabled = (targetPage >= state.totalPages);
    if (dom.scopeCurPageNum) dom.scopeCurPageNum.textContent = targetPage;

    state.selectedBalloonNumber = null;
    state.hoveredBalloonNumber = null;

    showViewportLoading(`Rendering Sheet ${targetPage} (${state.activeLayer})...`);
    await loadCurrentLayerImage();
    updateSummaryMetrics();
    renderFaiTable();
    fetchPIDAssociations();
    drawCanvas();
    hideViewportLoading();
}

/* ==========================================================================
   Highlight & Spotlight Focus Utilities
   ========================================================================== */
function isHighlightActive() {
    return (
        state.typeFilter !== "ALL" ||
        state.statusFilter !== "ALL" ||
        Boolean(state.searchQuery && state.searchQuery.trim()) ||
        Boolean(state.bomFilter) ||
        state.qaHighlightItem !== null
    );
}

function updateHighlightHUD(customText = null) {
    if (!dom.canvasHighlightHud) return;

    if (customText) {
        dom.highlightHudText.textContent = customText;
        dom.canvasHighlightHud.classList.remove("hidden");
        return;
    }

    if (!isHighlightActive()) {
        dom.canvasHighlightHud.classList.add("hidden");
        return;
    }

    const chars = getFilteredCharacteristics(true);
    let label = "";

    if (state.bomFilter) {
        label = `BOM: ${state.bomFilter} (${chars.length} on sheet)`;
    } else if (state.typeFilter !== "ALL") {
        const typeLabels = {
            "VALVE": "Valves",
            "BALL_VALVE": "Ball Valves",
            "CHECK_VALVE": "Check Valves",
            "CONTROL_VALVE": "Control Valves",
            "RELIEF_VALVE": "Safety / Relief Valves",
            "GATE_VALVE": "Gate Valves",
            "GLOBE_VALVE": "Globe Valves",
            "BUTTERFLY_VALVE": "Butterfly Valves",
            "MOTOR_VALVE": "Motorized Valves",
            "INSTRUMENT": "Instruments",
            "MOTOR": "Motors & Equipment",
            "LINE": "Lines & Piping",
            "NOTE": "Notes & Specs"
        };
        const tName = typeLabels[state.typeFilter] || state.typeFilter;
        label = `${tName} (${chars.length} on sheet)`;
    } else if (state.statusFilter !== "ALL") {
        label = `Status: ${state.statusFilter} (${chars.length} items)`;
    } else if (state.searchQuery) {
        label = `Search: "${state.searchQuery}" (${chars.length} matches)`;
    } else if (state.selectedBalloonNumber !== null) {
        label = `Item #${state.selectedBalloonNumber}`;
    }

    dom.highlightHudText.textContent = `Highlighting: ${label}`;
    dom.canvasHighlightHud.classList.remove("hidden");
}

function clearAllHighlights() {
    state.typeFilter = "ALL";
    state.statusFilter = "ALL";
    state.searchQuery = "";
    state.bomFilter = null;
    state.selectedBalloonNumber = null;
    state.qaHighlightItem = null;

    if (dom.globalSearch) dom.globalSearch.value = "";
    if (dom.clearSearchBtn) dom.clearSearchBtn.classList.add("hidden");
    if (dom.searchMatchCount) dom.searchMatchCount.classList.add("hidden");

    dom.typePills.forEach(p => p.classList.toggle("active", p.dataset.filter === "ALL"));
    dom.statusPills.forEach(p => p.classList.toggle("active", p.dataset.status === "ALL"));
    document.querySelectorAll(".bom-row").forEach(r => r.classList.remove("active"));
    document.querySelectorAll(".fai-table tbody tr").forEach(r => r.classList.remove("selected"));

    updateHighlightHUD();
    renderFaiTable();
    drawCanvas();
}

function fitHighlightedItems() {
    const chars = getFilteredCharacteristics(true);
    if (!chars || chars.length === 0 || !dom.canvas) return;

    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (let c of chars) {
        if (c.bounding_box && c.bounding_box.length === 4) {
            const [x, y, w, h] = c.bounding_box;
            minX = Math.min(minX, x);
            minY = Math.min(minY, y);
            maxX = Math.max(maxX, x + w);
            maxY = Math.max(maxY, y + h);
        } else if (c.balloon_center) {
            minX = Math.min(minX, c.balloon_center.x - 30);
            minY = Math.min(minY, c.balloon_center.y - 30);
            maxX = Math.max(maxX, c.balloon_center.x + 30);
            maxY = Math.max(maxY, c.balloon_center.y + 30);
        }
    }

    if (!isFinite(minX) || !isFinite(minY)) return;

    const rect = dom.canvas.getBoundingClientRect();
    const pad = 70;
    const boxW = Math.max(100, maxX - minX);
    const boxH = Math.max(100, maxY - minY);

    const scaleX = (rect.width - pad * 2) / boxW;
    const scaleY = (rect.height - pad * 2) / boxH;
    state.scale = Math.max(0.35, Math.min(2.5, Math.min(scaleX, scaleY)));

    const centerX = (minX + maxX) / 2;
    const centerY = (minY + maxY) / 2;
    state.panX = (rect.width / 2) - (centerX * state.scale);
    state.panY = (rect.height / 2) - (centerY * state.scale);

    updateZoomDisplay();
}

async function loadCleanDrawingImage() {
    if (!state.currentDocId) return;
    const key = `${state.currentDocId}_p${state.currentPage}_grayscale`;
    if (state.imageLayersCache[key]) {
        state.cleanDrawingImage = state.imageLayersCache[key];
        return;
    }
    const pageParam = state.isMultipage ? `?page=${state.currentPage}` : "";
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => {
        state.imageLayersCache[key] = img;
        state.cleanDrawingImage = img;
        if (isHighlightActive()) drawCanvas();
    };
    img.onerror = () => {
        state.cleanDrawingImage = state.currentImage;
    };
    img.src = `${API_BASE}/api/layer/${state.currentDocId}/grayscale${pageParam}`;
}

async function loadCurrentLayerImage() {
    if (!state.currentDocId) return;

    const pageParam = state.isMultipage ? `?page=${state.currentPage}` : "";
    showViewportLoading(`Rendering ${state.activeLayer}${state.isMultipage ? ` (Sheet ${state.currentPage})` : ''}...`);

    // Load clean master drawing in parallel for clean highlight rendering
    loadCleanDrawingImage();

    const layerUrl = `${API_BASE}/api/layer/${state.currentDocId}/${state.activeLayer}${pageParam}`;
    const cacheKey = `${state.currentDocId}_p${state.currentPage}_${state.activeLayer}`;

    if (state.imageLayersCache[cacheKey]) {
        state.currentImage = state.imageLayersCache[cacheKey];
        state.imageLoaded = true;
        state.imageWidth = state.currentImage.naturalWidth;
        state.imageHeight = state.currentImage.naturalHeight;
        hideViewportLoading();
        drawCanvas();
        return;
    }

    return new Promise((resolve) => {
        const img = new Image();
        img.crossOrigin = "anonymous";
        img.onload = () => {
            state.imageLayersCache[cacheKey] = img;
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
function getFilteredCharacteristics(forCanvas = false) {
    if (!state.reportData || !state.reportData.characteristics) return [];

    const activePage = Number(state.currentPage || 1);

    return state.reportData.characteristics.filter(c => {
        const charPage = Number(c.page_number || c.sheet || 1);

        // 1. Page isolation:
        // On canvas: strictly show ONLY characteristics for the currently viewed sheet
        if (forCanvas) {
            if (charPage !== activePage) return false;
        } else {
            // In FAI table & search: if sheet scope is set to "current", show only active page items
            if (state.sheetScope === "current" && charPage !== activePage) {
                return false;
            }
        }

        // QA Highlight Item filter
        if (state.qaHighlightItem && forCanvas) {
            if (c.balloon_number !== state.qaHighlightItem.id) return false;
        }

        // BOM Component Filter
        if (state.bomFilter) {
            const bQuery = state.bomFilter.toUpperCase();
            const isa = String(c.isa_code || "").toUpperCase();
            const sub = String(c.sub_type || "").toUpperCase();
            const txt = String(c.cleaned_text || c.raw_ocr_text || "").toUpperCase();
            const pType = classifyPidItem(c);
            const vType = getValveType(c);

            const match = (
                isa === bQuery ||
                sub === bQuery ||
                pType === bQuery ||
                vType === bQuery ||
                txt.includes(bQuery)
            );
            if (!match) return false;
        }

        // P&ID Type and Valve Sub-type filter
        if (state.typeFilter !== "ALL") {
            const pType = classifyPidItem(c);
            const vType = getValveType(c);

            if (state.typeFilter === "VALVE") {
                if (pType !== "VALVE") return false;
            } else if (["BALL_VALVE", "CHECK_VALVE", "CONTROL_VALVE", "RELIEF_VALVE", "GATE_VALVE", "GLOBE_VALVE", "BUTTERFLY_VALVE", "MOTOR_VALVE"].includes(state.typeFilter)) {
                if (vType !== state.typeFilter) return false;
            } else if (state.typeFilter === "INSTRUMENT") {
                if (pType !== "INSTRUMENT") return false;
            } else if (state.typeFilter === "MOTOR") {
                if (pType !== "MOTOR") return false;
            } else if (state.typeFilter === "LINE") {
                if (pType !== "LINE") return false;
            } else if (state.typeFilter === "NOTE") {
                if (pType !== "NOTE") return false;
            }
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

        const cat = resolvePidType(c);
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

        const isObjRow = c.is_object || ["VALVE", "EQUIPMENT", "INSTRUMENT", "OBJECT", "TANK", "PUMP", "MOTOR", "REACTOR"].includes(cat);
        const limitsDisplay = isObjRow ? "P&ID Object" : (minL !== "-" || maxL !== "-" ? `${minL} ~ ${maxL}` : "-");
        const pageBadge = state.isMultipage ? `<span class="page-badge" style="font-size:0.65rem; padding:1px 4px; border-radius:3px; background:rgba(0,242,254,0.15); color:#00f2fe; margin-left:4px;" title="Sheet ${c.page_number || c.sheet || 1}">P${c.page_number || c.sheet || 1}</span>` : '';

        tr.innerHTML = `
            <td class="col-balloon"><span class="balloon-badge">${bNum}</span>${pageBadge}</td>
            <td class="col-type"><span class="type-badge" style="background:${col.bg}; color:${col.text}; border:1px solid ${col.stroke}">${cat}</span></td>
            <td class="col-callout callout-cell">${escapeHtml(c.cleaned_text || c.raw_ocr_text || "-")}</td>
            <td class="col-nominal nominal-cell">${isObjRow ? cat : nom}</td>
            <td class="col-tol tol-cell">${tolStr}</td>
            <td class="col-limits limits-cell">${limitsDisplay}</td>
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

        // Row hover highlight on canvas
        tr.addEventListener("mouseenter", () => {
            if (state.hoveredBalloonNumber !== bNum) {
                state.hoveredBalloonNumber = bNum;
                drawCanvas();
            }
        });
        tr.addEventListener("mouseleave", () => {
            if (state.hoveredBalloonNumber === bNum) {
                state.hoveredBalloonNumber = null;
                drawCanvas();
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

function classifyPidItem(c) {
    const cat = String(c.characteristic_type || "").toUpperCase();
    const sub = String(c.sub_type || "").toUpperCase();
    const text = String(c.cleaned_text || c.raw_ocr_text || "").toUpperCase();

    if (cat === "VALVE" || [
        "BALL_VALVE", "CHECK_VALVE", "CONTROL_VALVE", "RELIEF_VALVE",
        "GATE_VALVE", "GLOBE_VALVE", "BUTTERFLY_VALVE", "MOTOR_VALVE"
    ].includes(sub) || /\b(VALVE|BAV|BFV|NRV|CKV|PSV|PRV|GLV|GAV|MOV|SOV|CV|FCV|PCV|TCV|LCV|XV|DBV|NV|BV)\b/.test(text)) {
        return "VALVE";
    }
    if (cat === "INSTRUMENT" || /\b(TRANSMITTER|INDICATOR|GAUGE|SWITCH|SENSOR|ORIFICE|PIT|TIT|FIT|LIT|AIT|PT|TT|FT|LT|AT|PI|TI|FI|LI|PG|TG|PSH|PSL|TSH|LSH|LSL|RO)\b/.test(text)) {
        return "INSTRUMENT";
    }
    if (["MOTOR", "EQUIPMENT", "PUMP", "TANK"].includes(cat) || /\b(MOTOR|PUMP|TANK|VESSEL|COMPRESSOR|BLOWER|HEX|HEAT EXCHANGER|PMP|TK|CMP)\b/.test(text)) {
        return "MOTOR";
    }
    if (cat === "LINE" || /\b(?:\d+(?:\/\d+)?["\']\s*(?:-[A-Z0-9]+|SCH|CS|SS|UPVC|PVC|HDPE)?|DN\d+)\b/i.test(text)) {
        return "LINE";
    }
    return "NOTE";
}

function getValveType(c) {
    const sub = String(c.sub_type || "").toUpperCase();
    const text = String(c.cleaned_text || c.raw_ocr_text || "").toUpperCase();
    if (sub === "BALL_VALVE" || /\b(BALL\s*VALVE|BAV|BV)\b/.test(text)) return "BALL_VALVE";
    if (sub === "CHECK_VALVE" || /\b(CHECK\s*VALVE|NON-RETURN|NRV|CKV)\b/.test(text)) return "CHECK_VALVE";
    if (sub === "CONTROL_VALVE" || /\b(CONTROL\s*VALVE|CV|FCV|PCV|TCV|LCV|XV)\b/.test(text)) return "CONTROL_VALVE";
    if (sub === "RELIEF_VALVE" || /\b(RELIEF|SAFETY|PSV|PRV)\b/.test(text)) return "RELIEF_VALVE";
    if (sub === "GATE_VALVE" || /\b(GATE\s*VALVE|GAV)\b/.test(text)) return "GATE_VALVE";
    if (sub === "GLOBE_VALVE" || /\b(GLOBE\s*VALVE|GLV)\b/.test(text)) return "GLOBE_VALVE";
    if (sub === "BUTTERFLY_VALVE" || /\b(BUTTERFLY|BFV)\b/.test(text)) return "BUTTERFLY_VALVE";
    if (sub === "MOTOR_VALVE" || /\b(MOTOR\s*VALVE|SOLENOID|MOV|SOV)\b/.test(text)) return "MOTOR_VALVE";
    return "VALVE";
}

function resolvePidType(c) {
    if (!c) return "NOTE";
    const rawCat = String(c.characteristic_type || "").toUpperCase();
    const legacyCAD = ["LINEAR", "DIAMETER", "RADIUS", "GDT", "THREAD", "ANGLE", "CHAMFER", "SURFACE_FINISH", "OTHER", "UNKNOWN"];
    const pType = classifyPidItem(c);
    const vType = getValveType(c);

    if (c.sub_type && c.sub_type !== "UNKNOWN") {
        return c.sub_type;
    }
    if (pType === "VALVE" && vType !== "VALVE") {
        return vType;
    }
    if (rawCat && !legacyCAD.includes(rawCat)) {
        return rawCat;
    }
    return pType;
}

function updateFilterPillCounts() {
    if (!state.reportData || !state.reportData.characteristics) return;
    const activePage = Number(state.currentPage || 1);
    const all = state.reportData.characteristics.filter(c => {
        if (state.sheetScope === "current") {
            return Number(c.page_number || c.sheet || 1) === activePage;
        }
        return true;
    });

    const elAll = document.getElementById("count-all");
    if (elAll) elAll.textContent = all.length;

    let valveCount = 0;
    let instCount = 0;
    let motorCount = 0;
    let lineCount = 0;
    let noteCount = 0;

    let ballCount = 0;
    let checkCount = 0;
    let ctrlCount = 0;
    let reliefCount = 0;
    let gateCount = 0;
    let globeCount = 0;
    let bfvCount = 0;
    let movCount = 0;

    all.forEach(c => {
        const pType = classifyPidItem(c);
        if (pType === "VALVE") {
            valveCount++;
            const vType = getValveType(c);
            if (vType === "BALL_VALVE") ballCount++;
            else if (vType === "CHECK_VALVE") checkCount++;
            else if (vType === "CONTROL_VALVE") ctrlCount++;
            else if (vType === "RELIEF_VALVE") reliefCount++;
            else if (vType === "GATE_VALVE") gateCount++;
            else if (vType === "GLOBE_VALVE") globeCount++;
            else if (vType === "BUTTERFLY_VALVE") bfvCount++;
            else if (vType === "MOTOR_VALVE") movCount++;
        } else if (pType === "INSTRUMENT") {
            instCount++;
        } else if (pType === "MOTOR") {
            motorCount++;
        } else if (pType === "LINE") {
            lineCount++;
        } else {
            noteCount++;
        }
    });

    const setTxt = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    setTxt("count-valves", valveCount);
    setTxt("count-instruments", instCount);
    setTxt("count-motors", motorCount);
    setTxt("count-lines", lineCount);
    setTxt("count-notes", noteCount);

    setTxt("count-ball-valve", ballCount);
    setTxt("count-check-valve", checkCount);
    setTxt("count-control-valve", ctrlCount);
    setTxt("count-relief-valve", reliefCount);
    setTxt("count-gate-valve", gateCount);
    setTxt("count-globe-valve", globeCount);
    setTxt("count-butterfly-valve", bfvCount);
    setTxt("count-motor-valve", movCount);

    let passCount = 0;
    let failCount = 0;
    all.forEach(c => {
        const m = state.measurements[c.balloon_number] || {};
        const s = m.status || c.status;
        if (s === "PASS") passCount++;
        if (s === "FAIL") failCount++;
    });

    const elPass = document.getElementById("count-pass");
    if (elPass) elPass.textContent = passCount;
    const elFail = document.getElementById("count-fail");
    if (elFail) elFail.textContent = failCount;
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

async function selectCharacteristic(bNum, panToCenter = false) {
    state.selectedBalloonNumber = bNum;
    if (dom.tabSelectedBadge) dom.tabSelectedBadge.textContent = `#${bNum}`;

    // Highlight row in table and scroll into view
    document.querySelectorAll(".fai-table tbody tr").forEach(r => r.classList.remove("selected"));
    const row = document.getElementById(`fai-row-${bNum}`);
    if (row) {
        row.classList.add("selected");
        row.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }

    if (state.reportData && state.reportData.characteristics) {
        const char = state.reportData.characteristics.find(c => c.balloon_number === bNum);
        if (char) {
            const charPage = char.page_number || char.sheet || 1;
            if (state.isMultipage && charPage !== state.currentPage) {
                await switchPage(charPage);
            }

            // Pan canvas to center on balloon
            if (panToCenter && char.balloon_center) {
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
    }

    updateHighlightHUD();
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

    if (dom.metricTotal) dom.metricTotal.textContent = total;
    if (dom.metricPassed) dom.metricPassed.textContent = passed;
    if (dom.metricFailed) dom.metricFailed.textContent = failed;
    if (dom.metricPending) dom.metricPending.textContent = pending;

    if (dom.progressBar) dom.progressBar.style.width = `${progressPct}%`;
    if (dom.progressText) dom.progressText.textContent = `${progressPct}%`;
}

/* GD&T Inspector removed */
function renderInspector() {
    // No-op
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
    if (dom.addInputCategory) dom.addInputCategory.value = "VALVE";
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
    const category = dom.addInputCategory.value || "VALVE";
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
    let downloadUrl = `${API_BASE}/api/download/${state.currentDocId}/${fileType}`;
    if (state.isMultipage && (fileType === "ballooned_png" || fileType === "original_png")) {
        downloadUrl += `?page=${state.currentPage}`;
    }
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
        const res1 = await fetch(`${API_BASE}/api/measurements/${state.currentDocId}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ measurements: measurementsList })
        });
        if (!res1.ok) throw new Error("Failed to save measurements");

        // 2. Save characteristics (additions, moves, deletions)
        if (state.reportData && state.reportData.characteristics) {
            const res2 = await fetch(`${API_BASE}/api/characteristics/${state.currentDocId}`, {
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
    const pagesSpec = (dom.uploadPagesInput && dom.uploadPagesInput.value.trim()) || "all";
    const formData = new FormData();
    formData.append("file", file);
    formData.append("use_yolo", useYolo);
    formData.append("pages", pagesSpec);

    let elapsedSeconds = 0;
    const timerElem = dom.pipelineStepper.querySelector(".pipeline-title");
    const origTitle = "Executing Downstream AI Pipeline";
    const timerInterval = setInterval(() => {
        elapsedSeconds++;
        if (timerElem) {
            let statusSuffix = "";
            if (elapsedSeconds > 180) {
                statusSuffix = " - Multi-page OCR & symbol detection in progress...";
            } else if (elapsedSeconds > 45) {
                statusSuffix = " - Analyzing high-resolution P&ID diagram...";
            }
            timerElem.textContent = `${origTitle} (${elapsedSeconds}s elapsed${statusSuffix})`;
        }
        if (elapsedSeconds === 3) animatePipelineStep(2);
        else if (elapsedSeconds === 12) animatePipelineStep(3);
        else if (elapsedSeconds === 24) animatePipelineStep(4);
        else if (elapsedSeconds === 40) animatePipelineStep(5);
    }, 1000);

    try {
        const res = await fetch(`${API_BASE}/api/upload`, {
            method: "POST",
            body: formData
        });

        clearInterval(timerInterval);
        if (timerElem) timerElem.textContent = origTitle;

        if (!res.ok) throw new Error(await res.text());

        const report = await res.json();
        dom.uploadModal.classList.add("hidden");

        // Refresh documents and switch
        await fetchDocumentsList();
        dom.docSelect.value = report.doc_id;
        await loadDocument(report.doc_id);
    } catch (err) {
        clearInterval(timerInterval);
        if (timerElem) timerElem.textContent = origTitle;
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

function openProcessPagesModal() {
    if (!state.currentDocId) {
        alert("Please select a document first.");
        return;
    }
    if (dom.processModalDocTitle) dom.processModalDocTitle.textContent = state.currentDocId;
    if (dom.processModalPageInfo) {
        dom.processModalPageInfo.textContent = `Total Sheets: ${state.totalPages || 1} | Active Sheet: ${state.currentPage || 1}`;
    }
    if (dom.processAllCount) dom.processAllCount.textContent = state.totalPages || 1;
    if (dom.processCurrentPageNum) dom.processCurrentPageNum.textContent = state.currentPage || 1;
    if (dom.processModalToggleYolo) dom.processModalToggleYolo.checked = (state.useYolo !== false);
    if (dom.processModalYoloLabel) {
        dom.processModalYoloLabel.textContent = (state.useYolo !== false) ? "CAD YOLO Model: ON" : "CAD YOLO Model: OFF";
        dom.processModalYoloLabel.style.color = (state.useYolo !== false) ? "var(--accent-cyan)" : "var(--text-secondary)";
    }
    if (dom.processPagesModal) dom.processPagesModal.classList.remove("hidden");
}

function closeProcessPagesModal() {
    if (dom.processPagesModal) dom.processPagesModal.classList.add("hidden");
}

async function executeProcessFromModal() {
    if (!state.currentDocId) return;

    let pageSpec = "all";
    if (dom.scopeCurrentPage && dom.scopeCurrentPage.checked) {
        pageSpec = `${state.currentPage || 1}`;
    } else if (dom.scopeCustomPages && dom.scopeCustomPages.checked) {
        pageSpec = (dom.customPagesInput && dom.customPagesInput.value.trim()) || "all";
    }

    const useYolo = dom.processModalToggleYolo ? dom.processModalToggleYolo.checked : (state.useYolo !== false);
    closeProcessPagesModal();

    showViewportLoading(`Running Optimus P&ID & Auto-Ballooning on ${state.currentDocId} (Pages: ${pageSpec}, YOLO: ${useYolo ? 'ON' : 'OFF'})...`);

    try {
        const res = await fetch(`${API_BASE}/api/process/${state.currentDocId}?use_yolo=${useYolo}&pages=${encodeURIComponent(pageSpec)}`, { method: "POST" });
        if (!res.ok) throw new Error(await res.text());
        await fetchDocumentsList();
        await loadDocument(state.currentDocId);
    } catch (err) {
        console.error("Process error:", err);
        alert(`Processing failed: ${err.message}`);
    } finally {
        hideViewportLoading();
    }
}

async function processDocument(docId, pages = "all") {
    const useYolo = state.useYolo !== false;
    showViewportLoading(`Running AI Pipeline on ${docId} (Pages: ${pages}, YOLO: ${useYolo ? 'ON' : 'OFF'})...`);
    try {
        const res = await fetch(`${API_BASE}/api/process/${docId}?use_yolo=${useYolo}&pages=${encodeURIComponent(pages)}`, { method: "POST" });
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

/* ==========================================================================
   P&ID Component-Tag Association, BOM & QA Diagnostics Engine
   ========================================================================== */
async function fetchPIDAssociations() {
    if (!state.currentDocId) return;
    try {
        const pageParam = state.isMultipage ? `page=${state.currentPage}&` : "";
        const url = `${API_BASE}/api/pid/association/${state.currentDocId}?${pageParam}max_distance=${state.maxDistance}&filter_mode=${state.tagFilterMode}`;
        const res = await fetch(url);
        if (!res.ok) return;
        const data = await res.json();
        state.associationData = data;

        // Update tab badges
        if (dom.tabBomCount) {
            dom.tabBomCount.textContent = (data.metrics && data.metrics.matched_count) ? data.metrics.matched_count : 0;
        }
        if (dom.tabOrphanCount) {
            dom.tabOrphanCount.textContent = (data.metrics && data.metrics.orphan_tag_count) ? data.metrics.orphan_tag_count : 0;
        }

        renderBomTable();
        renderQaDiagnostics();
        drawCanvas();
    } catch (err) {
        console.warn("P&ID Association fetch error:", err);
    }
}

function renderBomTable(filterText = "") {
    if (!dom.bomTableBody) return;
    if (!state.associationData || !state.associationData.bom_inventory) {
        dom.bomTableBody.innerHTML = `<tr><td colspan="6" class="empty-table-cell">No BOM data available for this document.</td></tr>`;
        return;
    }

    const inventory = state.associationData.bom_inventory;
    const metrics = state.associationData.metrics || {};

    // Update KPI cards
    if (dom.bomKpiTagged) dom.bomKpiTagged.textContent = metrics.matched_count || 0;
    if (dom.bomKpiRate) dom.bomKpiRate.textContent = `${metrics.association_rate_pct || 0}%`;

    let valveCount = 0;
    let instEquipCount = 0;
    Object.values(inventory).forEach(item => {
        if (item.category === "VALVE") valveCount += item.count;
        else instEquipCount += item.count;
    });
    if (dom.bomKpiValves) dom.bomKpiValves.textContent = valveCount;
    if (dom.bomKpiInst) dom.bomKpiInst.textContent = instEquipCount;

    // Filter items
    const query = (filterText || "").toLowerCase().trim();
    const entries = Object.entries(inventory).filter(([key, item]) => {
        if (!query) return true;
        const matchName = (item.canonical_name || "").toLowerCase().includes(query);
        const matchCode = (item.isa_code || "").toLowerCase().includes(query);
        const matchCategory = (item.category || "").toLowerCase().includes(query);
        const matchTags = (item.tags || []).some(t => t.toLowerCase().includes(query));
        return matchName || matchCode || matchCategory || matchTags;
    });

    if (entries.length === 0) {
        dom.bomTableBody.innerHTML = `<tr><td colspan="6" class="empty-table-cell">No components matching '${filterText}'.</td></tr>`;
        return;
    }

    // Sort descending by count
    entries.sort((a, b) => b[1].count - a[1].count);

    let html = "";
    entries.forEach(([key, item], idx) => {
        const catCol = CATEGORY_COLORS[item.category] || CATEGORY_COLORS["OTHER"];
        const tagPills = (item.tags || []).map(t => `<span class="bom-tag-pill">${escapeHtml(t)}</span>`).join("");

        html += `
            <tr class="bom-row" data-code="${item.isa_code}">
                <td style="color: var(--text-muted); font-family: var(--font-mono);">${idx + 1}</td>
                <td>
                    <strong style="color: #fff; font-size: 0.82rem; display: block;">${escapeHtml(item.canonical_name)}</strong>
                    <span style="font-size: 0.68rem; color: var(--text-muted);">${escapeHtml(item.description || '')}</span>
                </td>
                <td><span class="type-badge" style="background: rgba(255,255,255,0.08); color: #e2e8f0;">${escapeHtml(item.isa_code)}</span></td>
                <td><span class="type-badge" style="background: ${catCol.bg}; color: ${catCol.text};">${escapeHtml(item.category)}</span></td>
                <td style="text-align: center;"><span class="bom-qty-pill">${item.count}</span></td>
                <td>
                    <div class="bom-tags-badge-list">
                        ${tagPills || '<span style="color: var(--text-muted); font-size: 0.70rem;">Untagged</span>'}
                    </div>
                </td>
            </tr>
        `;
    });

    dom.bomTableBody.innerHTML = html;

    // Attach click listeners to BOM rows to highlight component instances on canvas
    dom.bomTableBody.querySelectorAll(".bom-row").forEach(row => {
        row.addEventListener("click", () => {
            const code = row.dataset.code;
            if (state.bomFilter === code) {
                state.bomFilter = null;
                row.classList.remove("active");
            } else {
                state.bomFilter = code;
                state.typeFilter = "ALL";
                state.selectedBalloonNumber = null;
                state.qaHighlightItem = null;
                dom.bomTableBody.querySelectorAll(".bom-row").forEach(r => r.classList.remove("active"));
                row.classList.add("active");
                dom.typePills.forEach(p => p.classList.toggle("active", p.dataset.filter === "ALL"));
            }
            updateHighlightHUD();
            renderFaiTable();
            drawCanvas();
            if (state.bomFilter) {
                fitHighlightedItems();
            }
        });
    });
}

function renderQaDiagnostics() {
    if (!state.associationData) return;

    const orphans = state.associationData.orphan_tags || [];
    const untagged = state.associationData.untagged_symbols || [];

    if (dom.qaOrphanTagsCount) dom.qaOrphanTagsCount.textContent = orphans.length;
    if (dom.qaUntaggedSymbolsCount) dom.qaUntaggedSymbolsCount.textContent = untagged.length;

    // Render Orphan Tags List
    if (dom.qaOrphanTagsList) {
        if (orphans.length === 0) {
            dom.qaOrphanTagsList.innerHTML = `<div class="empty-qa-msg">✓ No orphan tags found. All tags successfully associated!</div>`;
        } else {
            let html = "";
            orphans.forEach(o => {
                const cx = o.center ? o.center.x || o.center[0] : (o.bbox[0] + o.bbox[2] / 2);
                const cy = o.center ? o.center.y || o.center[1] : (o.bbox[1] + o.bbox[3] / 2);
                const desc = o.text || 'Unparsed Tag';
                html += `
                    <div class="qa-item-card" onclick="panAndZoomTo(${cx}, ${cy}, 2.0, '${escapeHtml(desc)}')">
                        <div>
                            <div class="qa-item-title">${escapeHtml(o.text || 'Unparsed Text')}</div>
                            <div class="qa-item-sub">ISA Code: ${escapeHtml(o.isa_code || 'N/A')} • ${escapeHtml(o.canonical_name || 'Callout')}</div>
                        </div>
                        <button class="qa-item-btn" title="Locate on drawing">Locate ➔</button>
                    </div>
                `;
            });
            dom.qaOrphanTagsList.innerHTML = html;
        }
    }

    // Render Untagged Symbols List
    if (dom.qaUntaggedSymbolsList) {
        if (untagged.length === 0) {
            dom.qaUntaggedSymbolsList.innerHTML = `<div class="empty-qa-msg">✓ No untagged symbols found. All symbols successfully identified!</div>`;
        } else {
            let html = "";
            untagged.forEach(u => {
                const cx = u.center ? u.center.x || u.center[0] : (u.bbox[0] + u.bbox[2] / 2);
                const cy = u.center ? u.center.y || u.center[1] : (u.bbox[1] + u.bbox[3] / 2);
                const confPct = Math.round((u.confidence || 0.8) * 100);
                const desc = `${u.symbol_type} #${u.id}`;
                html += `
                    <div class="qa-item-card" onclick="panAndZoomTo(${cx}, ${cy}, 2.0, '${escapeHtml(desc)}')">
                        <div>
                            <div class="qa-item-title">${escapeHtml(u.symbol_type)} #${u.id}</div>
                            <div class="qa-item-sub">Confidence: ${confPct}% • Unmatched to nearby tag</div>
                        </div>
                        <button class="qa-item-btn" title="Locate on drawing">Locate ➔</button>
                    </div>
                `;
            });
            dom.qaUntaggedSymbolsList.innerHTML = html;
        }
    }
}

function panAndZoomTo(x, y, targetScale = 1.8, label = null) {
    if (!dom.canvas) return;
    const rect = dom.canvas.getBoundingClientRect();
    state.scale = targetScale;
    state.panX = (rect.width / 2) - (x * state.scale);
    state.panY = (rect.height / 2) - (y * state.scale);
    updateZoomDisplay();
    if (label) {
        updateHighlightHUD(`Focused: ${label}`);
    }
    drawCanvas();
}

/* ==========================================================================
   P&ID Component-Tag Mapping & Assignment Implementation
   ========================================================================== */

function toggleConnectMode(enabled) {
    state.connectMode = enabled;
    state.connectStep = 1;
    state.selectedTagForConnect = null;
    state.connectMousePos = null;

    if (dom.btnToggleConnectMode) {
        dom.btnToggleConnectMode.classList.toggle("active", enabled);
    }
    if (dom.connectModeLabel) {
        dom.connectModeLabel.textContent = enabled ? "Connector: ON" : "Connector: OFF";
    }
    if (dom.connectModeBanner) {
        dom.connectModeBanner.classList.toggle("hidden", !enabled);
    }
    if (enabled) {
        updateConnectBanner("<strong>Step 1:</strong> Click any Tag containing the serial number on canvas.", "banner-step1");
    }
    if (dom.viewport) {
        dom.viewport.style.cursor = enabled ? "crosshair" : "grab";
    }
    drawCanvas();
}

async function loadCustomMappings() {
    if (!state.currentDocId) return;
    try {
        const res = await fetch(`${API_BASE}/api/pid/mapping/${state.currentDocId}`);
        if (res.ok) {
            const data = await res.json();
            state.customMappings = data.mappings || {};
        }
    } catch (err) {
        console.warn("Failed to load mappings:", err);
    }
}

async function saveCustomMappingsToServer() {
    if (!state.currentDocId) return;
    try {
        const res = await fetch(`${API_BASE}/api/pid/mapping/${state.currentDocId}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ mappings: state.customMappings })
        });
        if (res.ok) {
            console.log("Custom mappings persisted to server.");
        }
    } catch (err) {
        console.warn("Failed to save mappings:", err);
    }
}

async function assignCustomMapping(symbolId, tagText, tagId = null, canonicalName = null) {
    if (!state.currentDocId || !symbolId) return;
    const cleanTag = extractPureTag(tagText);
    if (!cleanTag) return;

    let baseName = canonicalName || "VALVE";
    baseName = baseName.replace(/\s*\(.*\)$/, "").trim() || "VALVE";

    state.customMappings[symbolId] = {
        symbol_id: symbolId,
        tag_text: cleanTag,
        tag_id: tagId || null,
        canonical_name: baseName,
        manual: true
    };

    // Update in-memory characteristic and immediate association vector
    if (state.reportData && state.reportData.characteristics) {
        const symChar = state.reportData.characteristics.find(c => c.balloon_number === symbolId);
        let tagChar = tagId ? state.reportData.characteristics.find(c => c.balloon_number === tagId) : null;
        if (!tagChar && cleanTag) {
            tagChar = state.reportData.characteristics.find(c => extractPureTag(c).toLowerCase() === cleanTag.toLowerCase());
        }

        if (symChar) {
            symChar.assigned_tag = cleanTag;
            symChar.associated_tag = cleanTag;
            symChar.cleaned_text = `${baseName}: ${cleanTag}`;

            if (tagChar) {
                const sx = symChar.balloon_center ? symChar.balloon_center.x : (symChar.bounding_box[0] + symChar.bounding_box[2] / 2);
                const sy = symChar.balloon_center ? symChar.balloon_center.y : (symChar.bounding_box[1] + symChar.bounding_box[3] / 2);
                const tx = tagChar.balloon_center ? tagChar.balloon_center.x : (tagChar.bounding_box[0] + tagChar.bounding_box[2] / 2);
                const ty = tagChar.balloon_center ? tagChar.balloon_center.y : (tagChar.bounding_box[1] + tagChar.bounding_box[3] / 2);

                if (!state.associationData) state.associationData = { associations: [] };
                if (!state.associationData.associations) state.associationData.associations = [];

                state.associationData.associations = state.associationData.associations.filter(a => a.symbol_id !== symbolId);
                state.associationData.associations.push({
                    association_id: `manual_${symbolId}_${tagChar.balloon_number}`,
                    symbol_id: symbolId,
                    tag_id: tagChar.balloon_number,
                    tag_text: cleanTag,
                    canonical_name: baseName,
                    symbol_center: { x: sx, y: sy },
                    tag_center: { x: tx, y: ty },
                    manual: true
                });
            }
        }
    }

    renderFaiTable();
    renderTagMappingSection();
    await saveCustomMappingsToServer();
    drawCanvas();
}

async function unlinkCustomMapping(symbolId) {
    if (!state.currentDocId || !symbolId) return;
    delete state.customMappings[symbolId];

    // Remove from in-memory characteristic
    if (state.reportData && state.reportData.characteristics) {
        const symChar = state.reportData.characteristics.find(c => c.balloon_number === symbolId);
        if (symChar) {
            delete symChar.assigned_tag;
            delete symChar.associated_tag;
            symChar.cleaned_text = symChar.raw_ocr_text || symChar.characteristic_type || "";
        }
    }

    renderFaiTable();
    renderTagMappingSection();
    await saveCustomMappingsToServer();
    drawCanvas();
}

async function clearAllCustomMappings() {
    if (!state.currentDocId) return;
    const count = Object.keys(state.customMappings || {}).length;
    if (count === 0) {
        alert("No mapped tags to clear.");
        return;
    }
    if (!confirm(`Are you sure you want to clear all ${count} manual mapping(s)?`)) return;

    // Reset local customMappings
    state.customMappings = {};

    // Remove assigned_tag / associated_tag from in-memory characteristics
    if (state.reportData && state.reportData.characteristics) {
        state.reportData.characteristics.forEach(c => {
            delete c.assigned_tag;
            delete c.associated_tag;
            if (c.cleaned_text && c.cleaned_text.includes(":")) {
                c.cleaned_text = c.raw_ocr_text || c.characteristic_type || "";
            }
        });
    }

    renderFaiTable();
    renderTagMappingSection();
    await saveCustomMappingsToServer();
    drawCanvas();
}

function renderTagMappingSection() {
    if (!dom.mappingListContainer) return;
    if (!state.reportData || !state.reportData.characteristics) {
        dom.mappingListContainer.innerHTML = `<div class="empty-mapping-msg">No drawing loaded.</div>`;
        return;
    }

    const chars = state.reportData.characteristics || [];

    // Filter to ONLY user-mapped items from state.customMappings
    const manualEntries = Object.entries(state.customMappings || {}).filter(([sId, m]) => {
        const pureT = extractPureTag(m && m.tag_text);
        return pureT.length > 0;
    });

    // Update KPI counts
    const mappedCount = manualEntries.length;
    if (dom.countMapMapped) dom.countMapMapped.textContent = mappedCount;
    if (dom.countMapAll) dom.countMapAll.textContent = mappedCount;
    if (dom.tabMappingCount) dom.tabMappingCount.textContent = mappedCount;

    if (mappedCount === 0) {
        dom.mappingListContainer.innerHTML = `
            <div class="empty-mapping-msg" style="padding: 36px 20px; text-align: center; color: var(--text-muted); line-height: 1.6;">
                <div style="font-size: 2.2rem; margin-bottom: 12px;">🔗</div>
                <strong style="color: #fff; font-size: 1.05rem; display: block; margin-bottom: 8px;">No Component Tags Mapped Yet</strong>
                <p style="font-size: 0.85rem; max-width: 320px; margin: 0 auto 16px auto; color: var(--text-secondary);">
                    Use the <strong>Connector</strong> tool to map tags with serial numbers to their instruments. Only items you map will appear here.
                </p>
                <button class="btn btn-outline btn-sm" onclick="toggleConnectMode(true)" style="border-color: #00f2fe; color: #00f2fe; font-weight: 600;">
                    🔗 Turn ON Connector Mode
                </button>
            </div>
        `;
        return;
    }

    // Apply search filter if query is entered
    const query = (state.mappingSearch || "").trim().toLowerCase();
    const filteredEntries = manualEntries.filter(([sIdStr, m]) => {
        if (!query) return true;
        const sId = parseInt(sIdStr, 10);
        const symChar = chars.find(c => c.balloon_number === sId);
        const symType = symChar ? (symChar.characteristic_type || "").toLowerCase() : "";
        const tagVal = extractPureTag(m.tag_text).toLowerCase();
        return symType.includes(query) || tagVal.includes(query) || sIdStr.includes(query);
    });

    if (filteredEntries.length === 0) {
        dom.mappingListContainer.innerHTML = `<div class="empty-mapping-msg">No mapped components matching '${escapeHtml(state.mappingSearch)}'.</div>`;
        return;
    }

    let cardsHtml = "";
    filteredEntries.forEach(([sIdStr, m]) => {
        const sId = parseInt(sIdStr, 10);
        const symChar = chars.find(c => c.balloon_number === sId);
        let cat = symChar ? resolvePidType(symChar) : (m.canonical_name || "INSTRUMENT");
        cat = cat.replace(/\s*\(.*\)$/, "").trim() || "INSTRUMENT";
        const sheetNum = symChar ? (symChar.page_number || symChar.sheet || state.currentPage) : state.currentPage;
        const displayTag = extractPureTag(m.tag_text);

        let cx = 0, cy = 0;
        if (symChar) {
            if (symChar.balloon_center) {
                cx = symChar.balloon_center.x;
                cy = symChar.balloon_center.y;
            } else if (symChar.bounding_box && symChar.bounding_box.length === 4) {
                cx = symChar.bounding_box[0] + symChar.bounding_box[2] / 2;
                cy = symChar.bounding_box[1] + symChar.bounding_box[3] / 2;
            }
        }

        cardsHtml += `
            <div class="mapping-card mapped-card" data-balloon="${sId}">
                <div class="mapping-card-header">
                    <div class="mapping-sym-info">
                        <span class="mapping-sym-badge">#${sId}</span>
                        <strong class="mapping-sym-name">${escapeHtml(cat)}</strong>
                        <span style="font-size: 0.68rem; color: var(--text-muted); font-family: var(--font-mono);">Sheet ${sheetNum}</span>
                    </div>
                    <span class="mapping-status-badge badge-connected">
                        ● ${escapeHtml(displayTag)}
                    </span>
                </div>
                <div class="mapping-card-body">
                    <div style="display: flex; align-items: center; gap: 8px; width: 100%;">
                        <input type="text" class="input-assign-tag" id="input-tag-${sId}" value="${escapeHtml(displayTag)}" placeholder="Tag name..." style="flex: 1;">
                        <button class="btn-assign-action" onclick="handleAssignTagClick(${sId})" title="Update tag value">Update</button>
                    </div>
                    <div class="mapping-card-actions" style="margin-top: 8px; justify-content: flex-end; gap: 6px;">
                        <button class="btn-unlink-action" onclick="unlinkCustomMapping(${sId})" title="Unlink and remove this mapping" style="background: rgba(239, 68, 68, 0.15); color: #ef4444; border: 1px solid rgba(239, 68, 68, 0.3); padding: 4px 10px; border-radius: 4px; font-size: 0.76rem; cursor: pointer; display: flex; align-items: center; gap: 4px;">
                            ✕ Unlink
                        </button>
                        <button class="btn-locate-action" onclick="panAndZoomTo(${cx}, ${cy}, 2.2, '${escapeHtml(cat)} #${sId}')" title="Locate on canvas" style="padding: 4px 10px; border-radius: 4px; font-size: 0.76rem; cursor: pointer;">
                            🔍 Locate
                        </button>
                    </div>
                </div>
            </div>
        `;
    });

    dom.mappingListContainer.innerHTML = cardsHtml;
}

function handleAssignTagClick(symbolId) {
    const input = document.getElementById(`input-tag-${symbolId}`);
    if (!input || !input.value.trim()) {
        alert("Please enter or select a tag value to assign.");
        return;
    }
    assignCustomMapping(symbolId, input.value.trim());
}

// Attach to window for inline onclick handlers
window.panAndZoomTo = panAndZoomTo;
window.handleAssignTagClick = handleAssignTagClick;
window.unlinkCustomMapping = unlinkCustomMapping;
window.clearAllCustomMappings = clearAllCustomMappings;
window.toggleConnectMode = toggleConnectMode;
window.loadDocument = loadDocument;


