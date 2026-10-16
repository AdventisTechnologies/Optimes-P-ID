# Builder script to assemble frontend/assets/index-BjpYy6M3.js
js_code = r'''(function () {
  let e = document.createElement("link").relList;
  if (e && e.supports && e.supports("modulepreload")) return;
  for (let t of document.querySelectorAll('link[rel="modulepreload"]')) n(t);
  new MutationObserver(e => {
    for (let t of e)
      if (t.type === "childList")
        for (let e of t.addedNodes)
          e.tagName === "LINK" && e.rel === "modulepreload" && n(e);
  }).observe(document, { childList: !0, subtree: !0 });
  function t(e) {
    let t = {};
    return e.integrity && (t.integrity = e.integrity),
      e.referrerPolicy && (t.referrerPolicy = e.referrerPolicy),
      t.credentials = e.crossOrigin === "use-credentials" ? "include" : e.crossOrigin === "anonymous" ? "omit" : "same-origin",
      t;
  }
  function n(e) {
    if (e.ep) return;
    e.ep = !0;
    let r = t(e);
    fetch(e.href, r);
  }
})();

// Base API URL
var e = window.location.port === "8008" ? "" : "http://127.0.0.1:8008";

// Global State
var t = {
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
  activeModule: "instrumentation",
  activeTool: "cursor",
  activeLayer: "auto_ballooned",
  layers: {
    ballooning: !0,
    ocrBox: !1,
    bw: !1,
    grayscale: !1,
    text: !1,
    lines: !1,
    arrows: !1,
    contra: !1,
    yolo: !1
  },
  categoryFilters: {
    valve: !0,
    motor: !0,
    instrument: !0,
    piping: !0,
    "control-valve": !0,
    notes: !0
  },
  subTypeFilter: {
    valve: "all",
    motor: "all",
    instrument: "all",
    piping: "all",
    notes: "all"
  },
  selectedElementId: null,
  hoveredElementId: null,
  confidenceThreshold: 90,
  searchQuery: "",
  isDraggingBalloon: !1,
  draggedBalloonNum: null,
  draggedChar: null,
  mapModeActive: !1,
  connectStep: 1,
  selectedTagForConnect: null,
  connectMousePos: null,
  linkValidated: !1,
  isMappingTopMinimized: !1,
  zoom: 1,
  panX: 0,
  panY: 0,
  isDragging: !1,
  dragStartX: 0,
  dragStartY: 0,
  imageWidth: 3300,
  imageHeight: 2550,
  isFilterMinimized: !1,
  overallViewActive: !0,
  importDocId: null,
  importDocName: "",
  importTotalPages: 1,
  selectedPages: new Set([1]),
  useYoloOnImport: !0,
  isImporting: !1
};

// Exact OCR Category Colors matching ballooning_engine.py
var n = {
  VALVE: { stroke: "#FFA500", fill: "rgba(255, 165, 0, 0.22)", text: "#FFA500" },          // Bright Orange (0, 165, 255 BGR)
  BALL_VALVE: { stroke: "#FF8C00", fill: "rgba(255, 140, 0, 0.22)", text: "#FF8C00" },     // Deep Orange (0, 140, 255 BGR)
  CHECK_VALVE: { stroke: "#78C832", fill: "rgba(120, 200, 50, 0.22)", text: "#78C832" },   // Mint Green (50, 200, 120 BGR)
  CONTROL_VALVE: { stroke: "#C832B4", fill: "rgba(200, 50, 180, 0.22)", text: "#C832B4" }, // Violet (180, 50, 200 BGR)
  RELIEF_VALVE: { stroke: "#F03232", fill: "rgba(240, 50, 50, 0.22)", text: "#F03232" },   // Crimson Red (50, 50, 240 BGR)
  GATE_VALVE: { stroke: "#14B4DC", fill: "rgba(20, 180, 220, 0.22)", text: "#14B4DC" },     // Cyan (220, 180, 20 BGR)
  GLOBE_VALVE: { stroke: "#0EA5E9", fill: "rgba(14, 165, 233, 0.22)", text: "#0EA5E9" },   // Sky Blue (233, 165, 14 BGR)
  BUTTERFLY_VALVE: { stroke: "#C81EC8", fill: "rgba(200, 30, 200, 0.22)", text: "#C81EC8" }, // Bright Magenta (200, 30, 200 BGR)
  MOTOR_VALVE: { stroke: "#6364F0", fill: "rgba(99, 100, 240, 0.22)", text: "#6364F0" },   // Indigo (240, 100, 99 BGR)
  INSTRUMENT: { stroke: "#FFD700", fill: "rgba(255, 215, 0, 0.22)", text: "#FFD700" },     // Amber Yellow (0, 215, 255 BGR)
  MOTOR: { stroke: "#1464DC", fill: "rgba(20, 100, 220, 0.22)", text: "#1464DC" },         // Royal Blue (220, 100, 20 BGR)
  EQUIPMENT: { stroke: "#F07828", fill: "rgba(240, 120, 40, 0.22)", text: "#F07828" },     // Amber (40, 120, 240 BGR)
  PUMP: { stroke: "#F07828", fill: "rgba(240, 120, 40, 0.22)", text: "#F07828" },          // Amber (40, 120, 240 BGR)
  TANK: { stroke: "#F07828", fill: "rgba(240, 120, 40, 0.22)", text: "#F07828" },          // Amber (40, 120, 240 BGR)
  LINE: { stroke: "#14B8A6", fill: "rgba(20, 184, 166, 0.22)", text: "#14B8A6" },          // Teal (166, 184, 20 BGR)
  PIPING: { stroke: "#14B8A6", fill: "rgba(20, 184, 166, 0.22)", text: "#14B8A6" },        // Teal
  NOTE: { stroke: "#828282", fill: "rgba(130, 130, 130, 0.22)", text: "#828282" },          // Slate Gray (130, 130, 130 BGR)
  TAG: { stroke: "#8B5CF6", fill: "rgba(139, 92, 246, 0.22)", text: "#8B5CF6" },            // Purple / Tag
  VALVE_TAG: { stroke: "#8B5CF6", fill: "rgba(139, 92, 246, 0.22)", text: "#8B5CF6" },
  OTHER: { stroke: "#64748B", fill: "rgba(100, 116, 139, 0.22)", text: "#64748B" }
};

// Color resolver function
function getItemOcrColor(item) {
  if (!item) return n.OTHER;
  let ctype = String(item.characteristic_type || "OTHER").toUpperCase();
  let raw = String(item.raw_ocr_text || item.cleaned_text || item.assigned_tag || "").toUpperCase();

  if (ctype.includes("CONTROL_VALVE") || /PCV|FCV|LCV|TCV|\bCV\b|CONTROL/.test(raw)) return n.CONTROL_VALVE;
  if (ctype.includes("BALL_VALVE") || /\bBV\b|\bBAV\b|BALL/.test(raw)) return n.BALL_VALVE;
  if (ctype.includes("BUTTERFLY_VALVE") || /\bBFV\b|BUTTERFLY/.test(raw)) return n.BUTTERFLY_VALVE;
  if (ctype.includes("CHECK_VALVE") || /\bNRV\b|\bCKV\b|CHECK/.test(raw)) return n.CHECK_VALVE;
  if (ctype.includes("RELIEF_VALVE") || /\bPSV\b|\bPRV\b|RELIEF|SAFETY/.test(raw)) return n.RELIEF_VALVE;
  if (ctype.includes("GATE_VALVE") || /\bGV\b|\bGAV\b|GATE/.test(raw)) return n.GATE_VALVE;
  if (ctype.includes("GLOBE_VALVE") || /\bGLV\b|GLOBE/.test(raw)) return n.GLOBE_VALVE;
  if (ctype.includes("MOTOR_VALVE") || /\bSOV\b|\bMOV\b/.test(raw)) return n.MOTOR_VALVE;
  if (ctype.includes("VALVE")) return n.VALVE;
  if (ctype.includes("INSTRUMENT") || /^(?:PT|FT|LT|TT|PI|TI|PIT|FIT|LIT|TIT)\b/.test(raw)) return n.INSTRUMENT;
  if (ctype.includes("MOTOR")) return n.MOTOR;
  if (ctype.includes("PUMP")) return n.PUMP;
  if (ctype.includes("TANK") || ctype.includes("VESSEL")) return n.TANK;
  if (ctype.includes("EQUIPMENT")) return n.EQUIPMENT;
  if (ctype.includes("LINE") || ctype.includes("PIPING")) return n.LINE;
  if (ctype.includes("TAG") || ctype.includes("VALVE_TAG")) return n.TAG;
  if (ctype.includes("NOTE")) return n.NOTE;
  return n[ctype] || n.OTHER;
}

var r = {};

function i() {
  r = {
    navImportBtn: document.getElementById("nav-import-btn"),
    navExportBtn: document.getElementById("nav-export-btn"),
    exportDropdownWrapper: document.getElementById("export-dropdown-wrapper"),
    exportMenu: document.getElementById("export-menu"),
    docSelectorBtn: document.getElementById("doc-selector-btn"),
    docMenu: document.getElementById("doc-menu"),
    docMenuList: document.getElementById("doc-menu-list"),
    currentDocName: document.getElementById("current-doc-name"),
    systemStatusText: document.getElementById("system-status-text"),
    globalSearchInput: document.getElementById("global-search-input"),
    clearSearchBtn: document.getElementById("clear-search-btn"),
    searchMatchCount: document.getElementById("search-match-count"),
    exportPdfOpt: document.getElementById("export-pdf-opt"),
    exportJsonOpt: document.getElementById("export-json-opt"),
    exportCsvOpt: document.getElementById("export-csv-opt"),
    exportZipOpt: document.getElementById("export-zip-opt"),
    exportInstJsonOpt: document.getElementById("export-inst-json-opt"),
    exportInstCsvOpt: document.getElementById("export-inst-csv-opt"),
    exportBomJsonOpt: document.getElementById("export-bom-json-opt"),
    exportBomCsvOpt: document.getElementById("export-bom-csv-opt"),
    exportActiveDocBadge: document.getElementById("export-active-doc-badge"),
    changeViewBtn: document.getElementById("change-view-btn"),
    changeViewMenu: document.getElementById("change-view-menu"),
    changeViewWrapper: document.getElementById("change-view-wrapper"),
    prevPageBtn: document.getElementById("prev-page-btn"),
    nextPageBtn: document.getElementById("next-page-btn"),
    currentPageText: document.getElementById("current-page-text"),
    canvasStage: document.getElementById("canvas-stage"),
    canvasTransformWrapper: document.getElementById("canvas-transform-wrapper"),
    pidBaseDiagram: document.getElementById("pid-base-diagram"),
    annotationsSvgLayer: document.getElementById("annotations-svg-layer"),
    toolCursor: document.getElementById("tool-cursor"),
    toolHand: document.getElementById("tool-hand"),
    toolFit: document.getElementById("tool-fit"),
    toolZoomIn: document.getElementById("tool-zoom-in"),
    toolZoomOut: document.getElementById("tool-zoom-out"),
    zoomLevelText: document.getElementById("zoom-level-text"),
    minimapContainer: document.getElementById("minimap-container"),
    minimapImage: document.getElementById("minimap-image"),
    minimapViewport: document.getElementById("minimap-viewport"),
    svgLinesGroup: document.getElementById("svg-lines-group"),
    svgArrowsGroup: document.getElementById("svg-arrows-group"),
    svgOcrGroup: document.getElementById("svg-ocr-group"),
    svgYoloGroup: document.getElementById("svg-yolo-group"),
    svgConnectorLines: document.getElementById("svg-connector-lines"),
    svgBalloonsGroup: document.getElementById("svg-balloons-group"),
    svgInteractiveNodes: document.getElementById("svg-interactive-nodes"),
    svgRubberbandGroup: document.getElementById("svg-rubberband-group"),
    svgSpotlightGroup: document.getElementById("svg-spotlight-group"),
    connectorHudBanner: document.getElementById("connector-hud-banner"),
    connectorBannerText: document.getElementById("connector-banner-text"),
    connectorCancelBtn: document.getElementById("connector-cancel-btn"),
    moduleTitleBtn: document.getElementById("module-title-btn"),
    currentModuleTitle: document.getElementById("current-module-title"),
    moduleDropdownMenu: document.getElementById("module-dropdown-menu"),
    moduleDropdownWrapper: document.getElementById("module-dropdown-wrapper"),
    moduleViewInstrumentation: document.getElementById("module-view-instrumentation"),
    moduleViewMapping: document.getElementById("module-view-mapping"),
    moduleViewBom: document.getElementById("module-view-bom"),
    moduleViewEditing: document.getElementById("module-view-editing"),
    instTopCard: document.getElementById("inst-top-card"),
    instFilterToggleBtn: document.getElementById("inst-filter-toggle-btn"),
    instToggleIcon: document.getElementById("inst-toggle-icon"),
    overallViewToggleBtn: document.getElementById("overall-view-toggle-btn"),
    overallToggleImg: document.getElementById("overall-toggle-img"),
    instTableBody: document.getElementById("inst-table-body"),
    countValve: document.getElementById("count-valve"),
    countMotor: document.getElementById("count-motor"),
    countInstrument: document.getElementById("count-instrument"),
    countPiping: document.getElementById("count-piping"),
    countControlValve: document.getElementById("count-control-valve"),
    countNotes: document.getElementById("count-notes"),
    mappingTopCard: document.getElementById("mapping-top-card"),
    mappingFilterToggleBtn: document.getElementById("mapping-filter-toggle-btn"),
    mappingToggleIcon: document.getElementById("mapping-toggle-icon"),
    mapModeToggleBtn: document.getElementById("map-mode-toggle-btn"),
    mapModeImg: document.getElementById("map-mode-img"),
    linkFeatureBar: document.getElementById("link-feature-bar"),
    linkInputSource: document.getElementById("link-input-source"),
    linkInputTarget: document.getElementById("link-input-target"),
    linkActionBtn: document.getElementById("link-action-btn"),
    linkLocateBtn: document.getElementById("link-locate-btn"),
    linkValidationIndicator: document.getElementById("link-validation-indicator"),
    linkValIcon: document.getElementById("link-val-icon"),
    mappingSearchInput: document.getElementById("mapping-search-input"),
    mappingSearchBtn: document.getElementById("mapping-search-btn"),
    mappingItemsList: document.getElementById("mapping-items-list"),
    bomCountValve: document.getElementById("bom-count-valve"),
    bomCountMotor: document.getElementById("bom-count-motor"),
    bomCountInstrument: document.getElementById("bom-count-instrument"),
    bomCountPiping: document.getElementById("bom-count-piping"),
    bomCountControlValve: document.getElementById("bom-count-control-valve"),
    bomCountNotes: document.getElementById("bom-count-notes"),
    bomCategoryModal: document.getElementById("bom-category-modal"),
    bomModalTitle: document.getElementById("bom-modal-title"),
    bomModalCountBadge: document.getElementById("bom-modal-count-badge"),
    bomModalSearchInput: document.getElementById("bom-modal-search-input"),
    bomModalExportBtn: document.getElementById("bom-modal-export-btn"),
    bomModalCloseBtn: document.getElementById("bom-modal-close-btn"),
    bomModalTableBody: document.getElementById("bom-modal-table-body"),
    bomTotalCount: document.getElementById("bom-total-count"),
    bomLinesCount: document.getElementById("bom-lines-count"),
    bomValvesCount: document.getElementById("bom-valves-count"),
    bomVerifiedPct: document.getElementById("bom-verified-pct"),
    bomTableBody: document.getElementById("bom-table-body"),
    bomExportCsvBtn: document.getElementById("bom-export-csv-btn"),
    editToolAddTag: document.getElementById("edit-tool-add-tag"),
    editToolBox: document.getElementById("edit-tool-box"),
    editToolRelink: document.getElementById("edit-tool-relink"),
    editToolReOcr: document.getElementById("edit-tool-re-ocr"),
    confThresholdSlider: document.getElementById("conf-threshold-slider"),
    confThresholdVal: document.getElementById("conf-threshold-val"),
    inspectTagId: document.getElementById("inspect-tag-id"),
    inspectCategory: document.getElementById("inspect-category"),
    inspectDiameter: document.getElementById("inspect-diameter"),
    inspectConfidence: document.getElementById("inspect-confidence"),
    inspectCoordX: document.getElementById("inspect-coord-x"),
    inspectCoordY: document.getElementById("inspect-coord-y"),
    inspectMeasuredVal: document.getElementById("inspect-measured-val"),
    inspectStatus: document.getElementById("inspect-status"),
    inspectSaveBtn: document.getElementById("inspect-save-btn"),
    inspectDeleteBtn: document.getElementById("inspect-delete-btn"),
    importModalOverlay: document.getElementById("import-modal-overlay"),
    importModalCloseBtn: document.getElementById("import-modal-close-btn"),
    importFinishBtn: document.getElementById("import-finish-btn"),
    thumbnailsGrid: document.getElementById("thumbnails-grid"),
    selectedPagesCount: document.getElementById("selected-pages-count"),
    customFileInput: document.getElementById("custom-file-input"),
    importUploadDropzone: document.getElementById("import-upload-dropzone"),
    importYoloToggle: document.getElementById("import-yolo-toggle"),
    modalDocName: document.getElementById("modal-doc-name"),
    importSelectAllBtn: document.getElementById("import-select-all-btn"),
    importDocIdInput: document.getElementById("import-doc-id-input"),
    importRevisionInput: document.getElementById("import-revision-input"),
    importScanningSidePanel: document.getElementById("import-scanning-side-panel"),
    scanningPageText: document.getElementById("scanning-page-text"),
    scanningElapsedTime: document.getElementById("scanning-elapsed-time"),
    toastContainer: document.getElementById("toast-container")
  };
}

async function a() {
  i(), m(), _(), E(), le(), se("instrumentation", true), ce(), ue(), de(), fe(), await s(), await c(), setInterval(s, 15000);
}

function o(text, isError = !1) {
  if (!r.toastContainer) return;
  let toast = document.createElement("div");
  toast.className = "toast";
  if (isError) toast.style.borderLeftColor = "var(--color-danger)";
  toast.textContent = text;
  r.toastContainer.appendChild(toast);
  setTimeout(() => {
    toast.parentElement && toast.remove();
  }, 3200);
}

async function s() {
  try {
    let res = await fetch(`${e}/api/health`);
    if (res.ok) {
      r.systemStatusText && (r.systemStatusText.textContent = "AI Digitizer Online");
    } else {
      r.systemStatusText && (r.systemStatusText.textContent = "Backend Offline");
    }
  } catch {
    r.systemStatusText && (r.systemStatusText.textContent = "Connecting...");
  }
}

async function c(f = null) {
  try {
    let res = await fetch(`${e}/api/documents`);
    if (!res.ok) throw Error("Failed to load documents list");
    t.documents = (await res.json()).documents || [];
    l();
    let doc = f
      ? t.documents.find(e => e.id === f)
      : t.currentDocId
      ? t.documents.find(e => e.id === t.currentDocId)
      : null;
    if (!doc) doc = t.documents.find(e => e.processed) || t.documents.find(e => e.id === "Mam's_PID") || t.documents[0];
    if (doc) {
      await u(doc.id, 1);
    } else {
      o("No P&ID drawings found in workspace.", !0);
    }
  } catch (err) {
    console.error("fetchDocumentsList error:", err);
    o("Could not retrieve documents from backend.", !0);
  }
}

function l() {
  if (!r.docMenuList) return;
  r.docMenuList.innerHTML = "";
  t.documents.forEach(doc => {
    let btn = document.createElement("button");
    btn.className = `doc-opt ${doc.id === t.currentDocId ? "active" : ""}`;
    btn.setAttribute("data-id", doc.id);
    let pagesText = doc.total_pages ? `${doc.total_pages} Pages` : "1 Page";
    let stateText = doc.processed ? "Processed" : "Raw";
    btn.innerHTML = `
      <span class="doc-opt-name">${doc.filename || doc.id}</span>
      <span class="doc-opt-badge">${pagesText} (${stateText})</span>
    `;
    btn.addEventListener("click", async () => {
      r.docMenu.classList.add("hidden");
      if (!doc.processed) {
        o(`Document ${doc.id} is raw. Running analysis pipeline...`);
        pe(doc.id);
        return;
      }
      await u(doc.id, 1);
    });
    r.docMenuList.appendChild(btn);
  });
}

async function u(docId, page = 1) {
  try {
    o(`Loading ${docId} (Page ${page})...`);
    t.currentDocId = docId;
    t.currentPage = page;
    let res = await fetch(`${e}/api/document/${docId}?page=${page}`);
    if (!res.ok) throw Error(`Report not available for ${docId}`);
    let data = await res.json();
    t.reportData = data;
    t.currentDocName = data.drawing_file || `${docId}.pdf`;
    r.currentDocName && (r.currentDocName.textContent = t.currentDocName);
    r.modalDocName && (r.modalDocName.textContent = t.importDocName || t.currentDocName);
    t.totalPages = data.total_pages || 1;
    t.processedPages = data.processed_pages || [1];
    r.currentPageText && (r.currentPageText.textContent = `Page ${page} of ${t.totalPages}`);
    r.prevPageBtn && (r.prevPageBtn.disabled = page <= 1);
    r.nextPageBtn && (r.nextPageBtn.disabled = page >= t.totalPages);
    if (r.exportActiveDocBadge) {
      r.exportActiveDocBadge.textContent = `${t.currentDocName} · ${t.totalPages} Sheet${t.totalPages > 1 ? "s" : ""}`;
    }

    let pageKey = String(page);
    let dims = (data.page_dimensions && data.page_dimensions[pageKey]) 
      ? data.page_dimensions[pageKey] 
      : (data.image_dimensions || { width: 3300, height: 2550 });
    t.imageWidth = dims.width || 3300;
    t.imageHeight = dims.height || 2550;

    syncCanvasDimensions(t.imageWidth, t.imageHeight);

    f();
    p();

    try {
      let assocRes = await fetch(`${e}/api/pid/association/${docId}?page=${page}&max_distance=350&filter_mode=standard`);
      if (assocRes.ok) t.associationData = await assocRes.json();
    } catch (err) {
      console.warn("Association fetch warning:", err);
    }

    try {
      let mapRes = await fetch(`${e}/api/pid/mapping/${docId}`);
      if (mapRes.ok) t.customMappings = (await mapRes.json()).mappings || {};
    } catch (err) {
      console.warn("Mapping fetch warning:", err);
    }

    d();
    ee();
    R();
    Y();
    X();
    Z();
    $();
    l();
    setTimeout(() => { b(); }, 150);
    o(`Loaded ${t.currentDocName} (Page ${page}) successfully.`);
  } catch (err) {
    console.error("loadDocument error:", err);
    o(`Could not load document ${docId}: ${err.message}`, !0);
  }
}

function syncCanvasDimensions(w, h) {
  if (!w || !h || w <= 0 || h <= 0) return;
  t.imageWidth = w;
  t.imageHeight = h;
  if (r.canvasTransformWrapper) {
    r.canvasTransformWrapper.style.width = `${w}px`;
    r.canvasTransformWrapper.style.height = `${h}px`;
  }
  if (r.pidBaseDiagram) {
    r.pidBaseDiagram.style.width = `${w}px`;
    r.pidBaseDiagram.style.height = `${h}px`;
  }
  if (r.annotationsSvgLayer) {
    r.annotationsSvgLayer.setAttribute("viewBox", `0 0 ${w} ${h}`);
    r.annotationsSvgLayer.setAttribute("width", `${w}`);
    r.annotationsSvgLayer.setAttribute("height", `${h}`);
  }
}

function d() {
  if (!t.reportData || !t.reportData.characteristics) return;
  let chars = t.reportData.characteristics;
  let maps = t.customMappings || {};
  chars.forEach(item => {
    let key = String(item.balloon_number || item.id);
    if (maps[key]) {
      let m = maps[key];
      item.assigned_tag = m.tag_text;
      item.associated_tag = m.tag_text;
      item.linked_tag = m.tag_text;
      let baseType = (item.characteristic_type || "VALVE").replace(/\s*\(.*\)$/, "").trim();
      item.cleaned_text = `${baseType}: ${m.tag_text}`;
    }
  });
  t.cachedMergedCharacteristics = null;
  t.cachedFilteredCharacteristics = null;
}

// Requirement 1: The OCR view looks like the exact way of output_ocr_annotated.png
function f() {
  if (!t.currentDocId || !r.pidBaseDiagram) return;
  let docId = t.currentDocId;
  let page = t.currentPage;
  let active = t.activeLayer || "auto_ballooned";
  // If OCR view is active, load ocr_annotated layer from backend
  let targetLayer = (active === "ocr_annotated" || t.layers.ocrBox) ? "ocr_annotated" : active;
  let url = `${e}/api/layer/${docId}/${targetLayer}?page=${page}`;
  r.pidBaseDiagram.onload = () => {
    let nw = r.pidBaseDiagram.naturalWidth;
    let nh = r.pidBaseDiagram.naturalHeight;
    if (nw > 0 && nh > 0 && (t.imageWidth !== nw || t.imageHeight !== nh)) {
      se(nw, nh);
      b();
    }
  };
  r.pidBaseDiagram.src = url;
  if (r.pidBaseDiagram.complete && r.pidBaseDiagram.naturalWidth > 0) {
    let nw = r.pidBaseDiagram.naturalWidth;
    let nh = r.pidBaseDiagram.naturalHeight;
    if (t.imageWidth !== nw || t.imageHeight !== nh) {
      se(nw, nh);
      b();
    }
  }
  r.pidBaseDiagram.onerror = () => {
    if (targetLayer !== "grayscale") {
      r.pidBaseDiagram.src = `${e}/api/layer/${docId}/grayscale?page=${page}`;
    }
  };
}

function p() {
  if (!t.currentDocId || !r.minimapImage) return;
  let docId = t.currentDocId;
  let page = t.currentPage;
  r.minimapImage.src = `${e}/api/layer/${docId}/grayscale?page=${page}`;
  r.minimapImage.onerror = () => {
    r.minimapImage.src = "assets/minimap_sheet.png";
  };
}

function m() {
  r.navExportBtn && r.navExportBtn.addEventListener("click", ev => {
    ev.stopPropagation();
    r.exportMenu.classList.toggle("hidden");
    r.docMenu.classList.add("hidden");
    r.changeViewMenu.classList.add("hidden");
    r.moduleDropdownMenu.classList.add("hidden");
  });
  r.exportInstJsonOpt && r.exportInstJsonOpt.addEventListener("click", () => g("inst-json"));
  r.exportInstCsvOpt && r.exportInstCsvOpt.addEventListener("click", () => g("inst-csv"));
  r.exportBomJsonOpt && r.exportBomJsonOpt.addEventListener("click", () => g("bom-json"));
  r.exportBomCsvOpt && r.exportBomCsvOpt.addEventListener("click", () => g("bom-csv"));
  r.exportPdfOpt && r.exportPdfOpt.addEventListener("click", () => g("pdf"));
  r.exportJsonOpt && r.exportJsonOpt.addEventListener("click", () => g("all-json"));
  r.exportCsvOpt && r.exportCsvOpt.addEventListener("click", () => g("all-csv"));
  r.exportZipOpt && r.exportZipOpt.addEventListener("click", () => g("all-zip"));
  r.docSelectorBtn && r.docSelectorBtn.addEventListener("click", ev => {
    ev.stopPropagation();
    r.docMenu.classList.toggle("hidden");
    r.exportMenu.classList.add("hidden");
    r.changeViewMenu.classList.add("hidden");
    r.moduleDropdownMenu.classList.add("hidden");
  });
  r.navImportBtn && r.navImportBtn.addEventListener("click", () => pe());
  r.globalSearchInput && r.globalSearchInput.addEventListener("input", () => h(r.globalSearchInput.value.trim()));
  r.clearSearchBtn && r.clearSearchBtn.addEventListener("click", () => {
    r.globalSearchInput.value = "";
    h("");
  });
  window.addEventListener("click", () => {
    r.exportMenu && r.exportMenu.classList.add("hidden");
    r.docMenu && r.docMenu.classList.add("hidden");
    r.changeViewMenu && r.changeViewMenu.classList.add("hidden");
    r.moduleDropdownMenu && r.moduleDropdownMenu.classList.add("hidden");
    document.querySelectorAll(".sub-chip-menu").forEach(el => el.classList.add("hidden"));
  });
}

function h(query) {
  t.searchQuery = query.toLowerCase();
  if (query) {
    r.clearSearchBtn && r.clearSearchBtn.classList.remove("hidden");
    let count = F().length;
    r.searchMatchCount && (r.searchMatchCount.textContent = `${count} matches`, r.searchMatchCount.classList.remove("hidden"));
  } else {
    r.clearSearchBtn && r.clearSearchBtn.classList.add("hidden");
    r.searchMatchCount && r.searchMatchCount.classList.add("hidden");
  }
  R();
  Y();
}

function g(format) {
  r.exportMenu && r.exportMenu.classList.add("hidden");
  let docId = t.currentDocId || (t.documents[0] && t.documents[0].id) || "Mam's_PID";
  let docName = t.currentDocName || `${docId}.pdf`;
  let encDocId = encodeURIComponent(docId);

  if (format === "inst-json") {
    o(`Exporting Instrumentation Hierarchical JSON for ${docName} (All Sheets)...`);
    window.open(`${e}/api/export/${encDocId}/instrumentation/json`, "_blank");
  } else if (format === "inst-csv") {
    o(`Exporting Instrumentation Detection CSV for ${docName} (All Sheets)...`);
    window.open(`${e}/api/export/${encDocId}/instrumentation/csv`, "_blank");
  } else if (format === "bom-json") {
    o(`Exporting Bill of Materials Categorized JSON for ${docName} (All Sheets)...`);
    window.open(`${e}/api/export/${encDocId}/bom/json`, "_blank");
  } else if (format === "bom-csv") {
    o(`Exporting Bill of Materials CSV for ${docName} (All Sheets)...`);
    window.open(`${e}/api/export/${encDocId}/bom/csv`, "_blank");
  } else if (format === "pdf") {
    o(`Downloading Multi-Page PDF master drawing for ${docName}...`);
    window.open(`${e}/api/download/${encDocId}/all_ballooned_pdf`, "_blank");
  } else if (format === "all-json") {
    o("Exporting all processed project data across all documents in Master JSON...");
    window.open(`${e}/api/export/all/json`, "_blank");
  } else if (format === "all-csv") {
    o("Exporting all processed components across all documents in Master CSV...");
    window.open(`${e}/api/export/all/csv`, "_blank");
  } else if (format === "all-zip" || format === "zip") {
    o("Exporting complete master package (all JSON & CSV files in ZIP)...");
    window.open(`${e}/api/export/all/zip`, "_blank");
  } else if (format === "json") {
    if (t.activeModule === "bom") {
      o(`Exporting Bill of Materials Categorized JSON for ${docName} (All Sheets)...`);
      window.open(`${e}/api/export/${encDocId}/bom/json`, "_blank");
    } else {
      o(`Exporting Instrumentation Hierarchical JSON for ${docName} (All Sheets)...`);
      window.open(`${e}/api/export/${encDocId}/instrumentation/json`, "_blank");
    }
  } else if (format === "csv") {
    if (t.activeModule === "bom") {
      o(`Exporting Bill of Materials CSV for ${docName} (All Sheets)...`);
      window.open(`${e}/api/export/${encDocId}/bom/csv`, "_blank");
    } else {
      o(`Exporting Instrumentation Detection CSV for ${docName} (All Sheets)...`);
      window.open(`${e}/api/export/${encDocId}/instrumentation/csv`, "_blank");
    }
  }
}

function _() {
  r.toolCursor && r.toolCursor.addEventListener("click", () => v("cursor"));
  r.toolHand && r.toolHand.addEventListener("click", () => v("hand"));
  r.toolFit && r.toolFit.addEventListener("click", b);
  r.toolZoomIn && r.toolZoomIn.addEventListener("click", () => y(0.25));
  r.toolZoomOut && r.toolZoomOut.addEventListener("click", () => y(-0.25));
  r.prevPageBtn && r.prevPageBtn.addEventListener("click", () => T(-1));
  r.nextPageBtn && r.nextPageBtn.addEventListener("click", () => T(1));

  r.canvasStage.addEventListener("mousedown", ev => {
    if (ev.target.closest(".viewer-top-bar") || ev.target.closest(".viewer-toolbar") || ev.target.closest(".minimap-container")) return;
    if (t.activeTool === "hand" || ev.button === 1 || ev.shiftKey) {
      t.isDragging = !0;
      t.dragStartX = ev.clientX - t.panX;
      t.dragStartY = ev.clientY - t.panY;
      r.canvasStage.classList.add("mode-pan");
      ev.preventDefault();
    }
  });

  r.canvasStage.addEventListener("click", ev => {
    if (ev.target.closest(".viewer-top-bar") || ev.target.closest(".viewer-toolbar") || ev.target.closest(".minimap-container") || t.isDragging) return;
    let rect = r.canvasStage.getBoundingClientRect();
    let cx = (ev.clientX - rect.left - t.panX) / t.zoom;
    let cy = (ev.clientY - rect.top - t.panY) / t.zoom;

    if (t.activeModule === "mapping" && t.mapModeActive) {
      if (t.connectStep === 1 || !t.selectedTagForConnect) {
        let tag = j(cx, cy, k) || M(cx, cy, k, 25);
        if (tag) W(tag);
        else if (j(cx, cy, A) || M(cx, cy, A, 25)) o("Step 1: Please click the Tag ID first, then the Instrument.", !0);
      } else if (t.connectStep === 2) {
        let inst = j(cx, cy, A) || M(cx, cy, A, 35) || M(cx, cy, null, 25);
        if (inst && A(inst)) W(inst);
        else {
          let otherTag = j(cx, cy, k) || M(cx, cy, k, 20);
          if (otherTag && otherTag.balloon_number !== t.selectedTagForConnect?.balloon_number) W(otherTag);
        }
      }
    } else {
      let hit = j(cx, cy, O) || j(cx, cy, A) || j(cx, cy, null) || M(cx, cy, null, 6);
      if (hit) {
        q(hit.balloon_number || hit.id, !1);
      } else {
        t.selectedElementId = null;
        document.querySelectorAll(".interactive-target-ring").forEach(el => el.style.display = "none");
        document.querySelectorAll(".inst-table-row.selected").forEach(el => el.classList.remove("selected"));
        H();
      }
    }
  });

  // Strict 0px tolerance: hover activates only when cursor is strictly inside the exact OCR/element bounding box
  r.canvasStage.addEventListener("mousemove", ev => {
    if (t.isDragging || t.isDraggingBalloon || t.activeTool === "hand" || ev.target.closest(".viewer-top-bar") || ev.target.closest(".viewer-toolbar") || ev.target.closest(".minimap-container")) return;
    let rect = r.canvasStage.getBoundingClientRect();
    let cx = (ev.clientX - rect.left - t.panX) / t.zoom;
    let cy = (ev.clientY - rect.top - t.panY) / t.zoom;
    let hit = j(cx, cy, null);

    if (hit) {
      let id = hit.balloon_number || hit.id;
      if (t.hoveredElementId !== id) {
        if (t.hoveredElementId !== null) {
          let prevId = t.hoveredElementId;
          document.querySelectorAll(`.inst-table-row[data-id="${prevId}"]`).forEach(el => el.classList.remove("hovered"));
          document.querySelectorAll(`.yolo-box-group[data-id="${prevId}"] .yolo-box-rect`).forEach(el => el.classList.remove("yolo-hovered"));
          document.querySelectorAll(`.ocr-bounding-box[data-id="${prevId}"]`).forEach(el => el.classList.remove("ocr-hovered"));
        }
        t.hoveredElementId = id;
        B(hit); // Spotlight matching exact bounding box without bleeding
        r.canvasStage.style.cursor = "pointer";
        document.querySelectorAll(`.inst-table-row[data-id="${id}"]`).forEach(el => el.classList.add("hovered"));
        document.querySelectorAll(`.yolo-box-group[data-id="${id}"] .yolo-box-rect`).forEach(el => el.classList.add("yolo-hovered"));
        document.querySelectorAll(`.ocr-bounding-box[data-id="${id}"]`).forEach(el => el.classList.add("ocr-hovered"));
      }
      return;
    }

    if (t.hoveredElementId !== null) {
      let prevId = t.hoveredElementId;
      t.hoveredElementId = null;
      document.querySelectorAll(`.inst-table-row[data-id="${prevId}"]`).forEach(el => el.classList.remove("hovered"));
      document.querySelectorAll(`.yolo-box-group[data-id="${prevId}"] .yolo-box-rect`).forEach(el => el.classList.remove("yolo-hovered"));
      document.querySelectorAll(`.ocr-bounding-box[data-id="${prevId}"]`).forEach(el => el.classList.remove("ocr-hovered"));
      r.canvasStage.style.cursor = t.activeTool === "hand" ? "grab" : "default";
      H();
    }
  });

  r.canvasStage.addEventListener("mouseleave", () => {
    if (t.hoveredElementId !== null) {
      let prevId = t.hoveredElementId;
      t.hoveredElementId = null;
      document.querySelectorAll(`.inst-table-row[data-id="${prevId}"]`).forEach(el => el.classList.remove("hovered"));
      document.querySelectorAll(`.yolo-box-group[data-id="${prevId}"] .yolo-box-rect`).forEach(el => el.classList.remove("yolo-hovered"));
      document.querySelectorAll(`.ocr-bounding-box[data-id="${prevId}"]`).forEach(el => el.classList.remove("ocr-hovered"));
      r.canvasStage.style.cursor = t.activeTool === "hand" ? "grab" : "default";
      H();
    }
  });

  window.addEventListener("mousemove", ev => {
    if (t.connectStep === 2 && t.selectedTagForConnect) ae(ev);
    if (t.isDraggingBalloon && t.draggedChar) {
      ne(ev);
      return;
    }
    if (t.isDragging) {
      t.panX = ev.clientX - t.dragStartX;
      t.panY = ev.clientY - t.dragStartY;
      x();
      S();
      C();
    }
  });

  window.addEventListener("mouseup", () => {
    t.isDragging = !1;
    t.isDraggingBalloon && re();
  });

  r.canvasStage.addEventListener("wheel", ev => {
    ev.preventDefault();
    let rect = r.canvasStage.getBoundingClientRect();
    let mx = ev.clientX - rect.left;
    let my = ev.clientY - rect.top;
    let factor = ev.deltaY < 0 ? 1.15 : 0.87;
    let newZoom = Math.min(Math.max(t.zoom * factor, 0.15), 5);
    t.panX = mx - (mx - t.panX) * (newZoom / t.zoom);
    t.panY = my - (my - t.panY) * (newZoom / t.zoom);
    t.zoom = newZoom;
    x();
    S();
    C();
  }, { passive: !1 });

  r.minimapContainer && r.minimapContainer.addEventListener("mousedown", ev => {
    ev.stopPropagation();
    w(ev);
    let onMove = e => w(e);
    let onUp = () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
  });

  window.addEventListener("keydown", ev => {
    if (["INPUT", "SELECT", "TEXTAREA"].includes(ev.target.tagName)) return;
    if (ev.key === "h" || ev.key === "H") v("hand");
    if (ev.key === "v" || ev.key === "V") v("cursor");
    if (ev.key === "f" || ev.key === "F") b();
    if (ev.key === "+" || ev.key === "=") y(0.25);
    if (ev.key === "-" || ev.key === "_") y(-0.25);
    if (ev.key === "Escape") { G(); H(); }
  });
}

function v(tool) {
  t.activeTool = tool;
  r.toolCursor && r.toolCursor.classList.toggle("active", tool === "cursor");
  r.toolHand && r.toolHand.classList.toggle("active", tool === "hand");
  tool === "hand" ? r.canvasStage.classList.add("mode-pan") : r.canvasStage.classList.remove("mode-pan");
}

function y(delta) {
  let newZoom = Math.min(Math.max(t.zoom + delta, 0.15), 5);
  let rect = r.canvasStage.getBoundingClientRect();
  let cx = rect.width / 2;
  let cy = rect.height / 2;
  t.panX = cx - (cx - t.panX) * (newZoom / t.zoom);
  t.panY = cy - (cy - t.panY) * (newZoom / t.zoom);
  t.zoom = newZoom;
  x();
  S();
  C();
}

function b() {
  let rect = r.canvasStage.getBoundingClientRect();
  let iw = t.imageWidth || 3300;
  let ih = t.imageHeight || 2550;
  if (!rect.width || !rect.height) return;
  let scale = Math.min(rect.width / iw, rect.height / ih) * 0.94;
  t.zoom = scale;
  t.panX = (rect.width - iw * scale) / 2;
  t.panY = (rect.height - ih * scale) / 2;
  S();
  C();
}

function x() {
  let limit = (t.imageWidth || 3300) * t.zoom * 1.5;
  t.panX = Math.max(Math.min(t.panX, limit), -limit);
  t.panY = Math.max(Math.min(t.panY, limit), -limit);
}

function S() {
  r.canvasTransformWrapper && (r.canvasTransformWrapper.style.transform = `translate3d(${t.panX}px, ${t.panY}px, 0) scale(${t.zoom})`);
  r.zoomLevelText && (r.zoomLevelText.textContent = `${Math.round(t.zoom * 100)}%`);
}

function C() {
  if (!r.minimapViewport || !r.canvasStage) return;
  let rect = r.canvasStage.getBoundingClientRect();
  let iw = t.imageWidth || 3300;
  let ih = t.imageHeight || 2550;
  let vw = Math.min(Math.max((rect.width / (iw * t.zoom)) * 140, 16), 140);
  let vh = Math.min(Math.max((rect.height / (ih * t.zoom)) * 144, 16), 144);
  let vx = Math.min(Math.max((-t.panX / (iw * t.zoom)) * 140, 0), 140 - vw);
  let vy = Math.min(Math.max((-t.panY / (ih * t.zoom)) * 144, 0), 144 - vh);
  r.minimapViewport.style.width = `${vw}px`;
  r.minimapViewport.style.height = `${vh}px`;
  r.minimapViewport.style.left = `${vx}px`;
  r.minimapViewport.style.top = `${vy}px`;
}

function w(ev) {
  if (!r.minimapContainer) return;
  let mRect = r.minimapContainer.getBoundingClientRect();
  let ratioX = (ev.clientX - mRect.left) / mRect.width;
  let ratioY = (ev.clientY - mRect.top) / mRect.height;
  let cRect = r.canvasStage.getBoundingClientRect();
  let iw = t.imageWidth || 3300;
  let ih = t.imageHeight || 2550;
  t.panX = cRect.width / 2 - ratioX * iw * t.zoom;
  t.panY = cRect.height / 2 - ratioY * ih * t.zoom;
  x();
  S();
  C();
}

function T(delta) {
  let next = t.currentPage + delta;
  if (next >= 1 && next <= t.totalPages) u(t.currentDocId, next);
}

// Requirement 1: Layer selection mapping to actual layer images
function E() {
  r.changeViewBtn && r.changeViewBtn.addEventListener("click", ev => {
    ev.stopPropagation();
    r.changeViewMenu.classList.toggle("hidden");
    r.exportMenu.classList.add("hidden");
    r.docMenu.classList.add("hidden");
    r.moduleDropdownMenu.classList.add("hidden");
  });

  let layerMap = {
    ballooning: "auto_ballooned",
    ocrBox: "ocr_annotated", // Exact OCR Annotated layer!
    bw: "black_and_white",
    grayscale: "grayscale",
    text: "branch_1_text",
    lines: "branch_2_lines",
    arrows: "branch_3_arrows",
    contra: "branch_4_contours",
    yolo: "yolo_annotated"
  };

  let btns = document.querySelectorAll(".layer-opt-btn");
  btns.forEach(btn => {
    btn.addEventListener("click", ev => {
      ev.stopPropagation();
      let layerKey = btn.getAttribute("data-layer");
      let layerVal = layerMap[layerKey] || "auto_ballooned";
      btns.forEach(el => el.classList.remove("active"));
      btn.classList.add("active");
      t.activeLayer = layerVal;
      t.layers.ballooning = layerKey === "ballooning";
      t.layers.ocrBox = layerKey === "ocrBox";
      t.layers.yolo = layerKey === "yolo";
      f();
      N();
      R();
      o(`Active View: ${btn.querySelector(".layer-label")?.textContent.trim() || btn.textContent.trim()}`);
    });
  });
}

function D(validated) {
  t.linkValidated = !!validated;
  r.linkValidationIndicator && (
    r.linkValidationIndicator.classList.toggle("active", !!validated),
    r.linkValidationIndicator.title = validated ? "Link Status: Validated" : "Link Status: Pending"
  );
  r.linkValIcon && (r.linkValIcon.src = validated ? "assets/mapping/Linked Validation Active Icon.svg" : "assets/mapping/Linked Validation Inactive Icon.svg");
  r.linkFeatureBar && r.linkFeatureBar.classList.toggle("validated", !!validated);
}

function O(item) {
  if (!item) return !1;
  if (item.is_object === !0 || String(item.source || item.detection_source || "").toLowerCase().includes("yolo")) return !0;
  let notes = String(item.notes || "");
  if (notes.includes("Object") || notes.includes("YOLO") || notes.includes("Detector")) return !0;
  let raw = String(item.raw_ocr_text || "").trim().toUpperCase();
  return !(!["VALVE", "PUMP", "MOTOR", "INSTRUMENT", "TANK", "EQUIPMENT", "COMPONENT", "OBJECT", "HEAT_EXCHANGER", "REACTOR"].includes(raw) || /\d/.test(raw));
}

function k(item) {
  if (!item || O(item)) return !1;
  let text = String(item.cleaned_text || item.raw_ocr_text || item.assigned_tag || "").trim();
  let ctype = String(item.characteristic_type || "OTHER").toUpperCase();
  return !!(
    ctype === "VALVE_TAG" || ctype === "TAG" || item.is_tag ||
    !(item.is_object || ["VALVE", "BALL_VALVE", "CHECK_VALVE", "CONTROL_VALVE", "RELIEF_VALVE", "GATE_VALVE", "GLOBE_VALVE", "BUTTERFLY_VALVE", "MOTOR_VALVE", "INSTRUMENT", "MOTOR", "EQUIPMENT", "PUMP", "TANK", "COMPONENT"].some(e => ctype.includes(e))) ||
    (!item.is_object && (/\d{2,}/.test(text) || /^[A-Z]{1,4}\s*[-_]?\s*\d+/i.test(text)))
  );
}

function A(item) {
  if (!item) return !1;
  if (O(item)) return !0;
  if (k(item)) return !1;
  let ctype = String(item.characteristic_type || "OTHER").toUpperCase();
  return ["INSTRUMENT", "VALVE", "BALL_VALVE", "CHECK_VALVE", "CONTROL_VALVE", "RELIEF_VALVE", "GATE_VALVE", "GLOBE_VALVE", "BUTTERFLY_VALVE", "MOTOR_VALVE", "EQUIPMENT", "PUMP", "TANK", "MOTOR", "COMPONENT"].some(e => ctype.includes(e));
}

function j(x, y, filterFn) {
  let list = F();
  let best = null;
  let minArea = Infinity;
  for (let item of list) {
    if (filterFn && !filterFn(item)) continue;
    let bbox = item.bounding_box || item.bbox;
    if (!bbox || bbox.length < 4) continue;
    let [bx, by, bw, bh] = bbox;
    if (x >= bx && x <= bx + bw && y >= by && y <= by + bh) {
      let area = bw * bh;
      if (area < minArea) {
        minArea = area;
        best = item;
      }
    }
  }
  return best;
}

function M(x, y, filterFn, pad = 15) {
  let list = F();
  let best = null;
  let minArea = Infinity;
  for (let item of list) {
    if (filterFn && !filterFn(item)) continue;
    let bbox = item.bounding_box || item.bbox;
    if (!bbox || bbox.length < 4) continue;
    let [bx, by, bw, bh] = bbox;
    if (x >= bx - pad && x <= bx + bw + pad && y >= by - pad && y <= by + bh + pad) {
      let area = bw * bh;
      if (area < minArea) {
        minArea = area;
        best = item;
      }
    }
  }
  return best;
}

function N() {
  let isMap = t.activeModule === "mapping" && t.mapModeActive;
  let showYolo = t.layers.yolo || isMap;
  let showOcr = t.layers.ocrBox || isMap;
  r.svgBalloonsGroup && r.svgBalloonsGroup.classList.toggle("hidden", !t.layers.ballooning && !isMap);
  r.svgOcrGroup && r.svgOcrGroup.classList.toggle("hidden", !showOcr);
  r.svgYoloGroup && r.svgYoloGroup.classList.toggle("hidden", !showYolo);
}

function P() {
  if (!t.reportData) return [];
  let chars = t.reportData.characteristics || [];
  let page = t.currentPage;
  return chars.filter(e => (e.page_number || e.sheet || 1) === page);
}

function F() {
  let list = P();
  let query = t.searchQuery;
  return list.filter(item => {
    let ctype = (item.characteristic_type || "OTHER").toLowerCase();
    let text = (item.cleaned_text || item.assigned_tag || item.raw_ocr_text || "").toLowerCase();
    let bNum = String(item.balloon_number);
    if (query) {
      if (!text.includes(query) && !ctype.includes(query) && !bNum.includes(query)) return !1;
    }
    if (ctype.includes("control_valve") && !t.categoryFilters["control-valve"]) return !1;
    if (ctype.includes("valve") && !t.categoryFilters.valve) return !1;
    if ((ctype.includes("motor") || ctype.includes("pump") || ctype.includes("equipment")) && !t.categoryFilters.motor) return !1;
    if (ctype.includes("instrument") && !t.categoryFilters.instrument) return !1;
    if ((ctype.includes("piping") || ctype.includes("line")) && !t.categoryFilters.piping) return !1;
    if ((ctype.includes("note") || ctype === "other") && !t.categoryFilters.notes) return !1;

    if (t.subTypeFilter.valve !== "all" && ctype.includes("valve")) {
      let fv = t.subTypeFilter.valve;
      if (fv === "butterfly" && !ctype.includes("butterfly") && !text.includes("bfv")) return !1;
      if (fv === "ball" && !ctype.includes("ball") && !text.includes("bv") && !text.includes("bav")) return !1;
      if (fv === "gate" && !ctype.includes("gate") && !text.includes("gav") && !text.includes("gv")) return !1;
      if (fv === "check" && !ctype.includes("check") && !text.includes("nrv") && !text.includes("ckv")) return !1;
    }
    return !0;
  });
}

function ee() {
  let list = P();
  let valves = 0, motors = 0, insts = 0, pipes = 0, cvs = 0, notes = 0;
  list.forEach(item => {
    let ctype = (item.characteristic_type || "OTHER").toUpperCase();
    if (ctype.includes("CONTROL_VALVE")) cvs++;
    else if (ctype.includes("VALVE")) valves++;
    else if (ctype.includes("MOTOR") || ctype.includes("PUMP") || ctype.includes("EQUIPMENT") || ctype.includes("TANK")) motors++;
    else if (ctype.includes("INSTRUMENT")) insts++;
    else if (ctype.includes("LINE") || ctype.includes("PIPING")) pipes++;
    else notes++;
  });
  r.countValve && (r.countValve.textContent = valves);
  r.countMotor && (r.countMotor.textContent = motors);
  r.countInstrument && (r.countInstrument.textContent = insts);
  r.countPiping && (r.countPiping.textContent = pipes);
  r.countControlValve && (r.countControlValve.textContent = cvs);
  r.countNotes && (r.countNotes.textContent = notes);
}

function I(boxA, boxB) {
  if (!boxA || !boxB || boxA.length < 4 || boxB.length < 4) return !1;
  let interW = Math.max(0, Math.min(boxA[0] + boxA[2], boxB[0] + boxB[2]) - Math.max(boxA[0], boxB[0]));
  let interH = Math.max(0, Math.min(boxA[1] + boxA[3], boxB[1] + boxB[3]) - Math.max(boxA[1], boxB[1]));
  if (interW > 0 && interH > 0) return !0;
  let ax = boxA[0] + boxA[2] / 2;
  let ay = boxA[1] + boxA[3] / 2;
  let bx = boxB[0] + boxB[2] / 2;
  let by = boxB[1] + boxB[3] / 2;
  return Math.hypot(ax - bx, ay - by) < 40;
}

function L(item) {
  if (!item) return null;
  let bNum = String(item.balloon_number || item.id || "");
  if (item.linked_tag) return item.linked_tag;
  if (item.assigned_tag) return item.assigned_tag;
  if (item.associated_tag) return item.associated_tag;
  if (t.customMappings) {
    if (bNum && t.customMappings[bNum]?.tag_text) return t.customMappings[bNum].tag_text;
    let found = Object.values(t.customMappings).find(m => String(m.symbol_id) === bNum);
    if (found?.tag_text) return found.tag_text;
    let bbox = item.bounding_box || item.bbox;
    if (bbox && t.reportData && t.reportData.characteristics) {
      for (let m of Object.values(t.customMappings)) {
        if (!m.tag_text) continue;
        let sym = t.reportData.characteristics.find(c => String(c.balloon_number || c.id) === String(m.symbol_id));
        if (sym && sym.bounding_box && I(bbox, sym.bounding_box)) return m.tag_text;
      }
    }
  }
  if (item.cleaned_text && item.cleaned_text.includes(":")) {
    let parts = item.cleaned_text.split(":");
    if (parts.length > 1 && parts[1].trim()) return parts[1].trim();
  }
  return null;
}

// Requirement 1 & 3: Render all OCR tags & balloons with exact OCR category colors and 5px hover expansion
function R() {
  if (!r.svgBalloonsGroup) return;
  r.svgBalloonsGroup.innerHTML = "";
  r.svgOcrGroup.innerHTML = "";
  r.svgYoloGroup.innerHTML = "";
  r.svgInteractiveNodes.innerHTML = "";
  r.svgSpotlightGroup.innerHTML = "";

  let list = F();
  list.forEach(item => {
    let isYolo = O(item);
    let conf = parseFloat(item.confidence || 1);
    // When OCR layer is active, show all OCR tags on the page!
    let minConf = isYolo ? 0.15 : (t.layers.ocrBox ? 0.15 : (t.confidenceThreshold || 90) / 100);
    if (conf < minConf) return;

    let [bx, by, bw, bh] = item.bounding_box || item.bbox || [0, 0, 40, 40];
    let bNum = item.balloon_number || item.id || 0;
    let ocrColor = getItemOcrColor(item);
    let isMap = t.activeModule === "mapping" && t.mapModeActive;
    let isEligibleTag = k(item);
    let isEligibleInst = A(item);
    let isConnectSource = isMap && t.connectStep === 2 && t.selectedTagForConnect && t.selectedTagForConnect.balloon_number === bNum;

    // 1. Balloon Annotation
    let bGroup = document.createElementNS("http://www.w3.org/2000/svg", "g");
    bGroup.setAttribute("class", "balloon-group");
    bGroup.setAttribute("data-id", bNum);

    let center = item.balloon_center || { x: bx + bw / 2, y: Math.max(by - 30, 20) };
    let numDigits = String(bNum).length;
    let radius = numDigits >= 3 ? 19 : numDigits === 2 ? 16 : 14;

    let leaderLine = document.createElementNS("http://www.w3.org/2000/svg", "line");
    leaderLine.setAttribute("x1", center.x);
    leaderLine.setAttribute("y1", center.y);
    leaderLine.setAttribute("x2", bx + bw / 2);
    leaderLine.setAttribute("y2", by + bh / 2);
    leaderLine.setAttribute("class", "numbered-balloon-leader");
    leaderLine.setAttribute("stroke", ocrColor.stroke);

    let linkedTag = L(item);
    let circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    circle.setAttribute("cx", center.x);
    circle.setAttribute("cy", center.y);
    circle.setAttribute("r", radius);
    circle.setAttribute("class", `numbered-balloon-circle ${t.selectedElementId === bNum ? "selected" : ""} ${isConnectSource ? "map-connect-source" : ""}`);
    circle.setAttribute("stroke", linkedTag ? "#10b981" : ocrColor.stroke);

    let bText = document.createElementNS("http://www.w3.org/2000/svg", "text");
    bText.setAttribute("x", center.x);
    bText.setAttribute("y", center.y);
    bText.setAttribute("class", "numbered-balloon-text");
    bText.setAttribute("font-size", numDigits >= 3 ? "10px" : "11px");
    bText.textContent = bNum;

    bGroup.appendChild(leaderLine);
    bGroup.appendChild(circle);
    bGroup.appendChild(bText);

    // Mapped Tag Pill badge if linked
    if (linkedTag && isEligibleInst) {
      let badgeG = document.createElementNS("http://www.w3.org/2000/svg", "g");
      badgeG.setAttribute("class", "mapped-tag-pill-badge");
      badgeG.style.pointerEvents = "none";
      let bLabel = `🏷️ ${linkedTag}`;
      let bWidth = Math.max(bLabel.length * 7 + 16, 75);
      let bX = center.x + radius + 4;
      let bY = center.y - 10;
      let bgRect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      bgRect.setAttribute("x", bX);
      bgRect.setAttribute("y", bY);
      bgRect.setAttribute("width", bWidth);
      bgRect.setAttribute("height", 20);
      bgRect.setAttribute("rx", 4);
      bgRect.setAttribute("fill", "#0f172a");
      bgRect.setAttribute("stroke", "#10b981");
      bgRect.setAttribute("stroke-width", "1.5");
      let bgText = document.createElementNS("http://www.w3.org/2000/svg", "text");
      bgText.setAttribute("x", bX + bWidth / 2);
      bgText.setAttribute("y", bY + 14);
      bgText.setAttribute("text-anchor", "middle");
      bgText.setAttribute("fill", "#34d399");
      bgText.setAttribute("font-size", "10.5px");
      bgText.setAttribute("font-weight", "bold");
      bgText.textContent = bLabel;
      badgeG.appendChild(bgRect);
      badgeG.appendChild(bgText);
      bGroup.appendChild(badgeG);
    }

    circle.addEventListener("mousedown", ev => {
      if (t.activeTool === "cursor" && ev.button === 0) te(item, bGroup, circle, bText, leaderLine, ev);
    });
    bGroup.addEventListener("click", ev => {
      ev.stopPropagation();
      U(item);
    });
    bGroup.addEventListener("mouseenter", () => {
      t.hoveredElementId = bNum;
      B(item);
      document.querySelectorAll(`.inst-table-row[data-id="${bNum}"]`).forEach(el => el.classList.add("hovered"));
    });
    r.svgBalloonsGroup.appendChild(bGroup);

    // 2. OCR Bounding Box (Strict 0px tolerance, never bleeding over OCR bounding box)
    if (!isYolo) {
      let ocrRect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      let origW = bw;
      let origH = bh;
      ocrRect.setAttribute("x", bx);
      ocrRect.setAttribute("y", by);
      ocrRect.setAttribute("width", origW);
      ocrRect.setAttribute("height", origH);
      ocrRect.setAttribute("pointer-events", "all");
      ocrRect.style.pointerEvents = "auto";
      ocrRect.style.cursor = "pointer";

      let clsName = "ocr-bounding-box";
      if (isMap && t.connectStep === 1 && isEligibleTag) clsName += " map-eligible-tag";
      if (isConnectSource) clsName += " map-connect-source";
      ocrRect.setAttribute("class", clsName);
      ocrRect.setAttribute("stroke", isConnectSource ? "#ffe600" : isMap && isEligibleTag ? "#00f2fe" : ocrColor.stroke);
      ocrRect.setAttribute("data-id", bNum);

      ocrRect.addEventListener("click", ev => {
        ev.stopPropagation();
        U(item);
      });

      // Strict 0px tolerance: hover activates only when directly above OCR box, no dimension bleed
      ocrRect.addEventListener("mouseenter", () => {
        ocrRect.classList.add("ocr-hovered");
        t.hoveredElementId = bNum;
        B(item);
        document.querySelectorAll(`.inst-table-row[data-id="${bNum}"]`).forEach(el => el.classList.add("hovered"));
      });
      ocrRect.addEventListener("mouseleave", () => {
        ocrRect.classList.remove("ocr-hovered");
        t.hoveredElementId = null;
        H();
        document.querySelectorAll(`.inst-table-row[data-id="${bNum}"]`).forEach(el => el.classList.remove("hovered"));
      });

      r.svgOcrGroup.appendChild(ocrRect);
    }

    // 3. YOLO Bounding Box
    if (isYolo) {
      let yGroup = document.createElementNS("http://www.w3.org/2000/svg", "g");
      yGroup.setAttribute("class", "yolo-box-group");
      yGroup.setAttribute("data-id", bNum);
      yGroup.style.pointerEvents = "auto";
      yGroup.style.cursor = "pointer";

      let origYW = bw;
      let origYH = bh;
      let yRect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      yRect.setAttribute("x", bx);
      yRect.setAttribute("y", by);
      yRect.setAttribute("width", origYW);
      yRect.setAttribute("height", origYH);
      yRect.setAttribute("rx", "3");
      yRect.setAttribute("pointer-events", "all");
      yRect.style.pointerEvents = "auto";
      yRect.style.cursor = "pointer";

      let yCls = "yolo-box-rect";
      let strokeColor = linkedTag ? "#10b981" : ocrColor.stroke || "#10b981";
      let fillColor = linkedTag ? "rgba(16, 185, 129, 0.22)" : ocrColor.fill || "rgba(16, 185, 129, 0.16)";
      if (isMap && t.connectStep === 2) {
        yCls += " map-eligible-instrument";
        strokeColor = "#10b981";
        fillColor = "rgba(16, 185, 129, 0.28)";
        yRect.setAttribute("stroke-width", "2");
      }
      yRect.setAttribute("class", yCls);
      yRect.setAttribute("stroke", strokeColor);
      yRect.setAttribute("fill", fillColor);

      let labelText = linkedTag ? `🏷️ ${linkedTag}` : `${item.raw_ocr_text || item.characteristic_type} ${Math.round(conf * 100)}%`;
      let lblW = Math.max(labelText.length * 7.5 + 24, 76);
      let lblBg = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      lblBg.setAttribute("x", bx);
      lblBg.setAttribute("y", Math.max(by - 18, 2));
      lblBg.setAttribute("width", lblW);
      lblBg.setAttribute("height", 16);
      lblBg.setAttribute("rx", "3");
      lblBg.setAttribute("fill", linkedTag ? "#059669" : strokeColor);
      lblBg.setAttribute("class", "yolo-label-bg");
      lblBg.style.pointerEvents = "none";

      let lblTxt = document.createElementNS("http://www.w3.org/2000/svg", "text");
      lblTxt.setAttribute("x", bx + 4);
      lblTxt.setAttribute("y", Math.max(by - 6, 14));
      lblTxt.setAttribute("class", "yolo-box-label");
      lblTxt.style.pointerEvents = "none";
      lblTxt.textContent = labelText;

      yGroup.appendChild(yRect);
      yGroup.appendChild(lblBg);
      yGroup.appendChild(lblTxt);

      yGroup.addEventListener("click", ev => {
        ev.stopPropagation();
        U(item);
      });
      yGroup.addEventListener("mouseenter", () => {
        yRect.classList.add("yolo-hovered");
        t.hoveredElementId = bNum;
        B(item);
        document.querySelectorAll(`.inst-table-row[data-id="${bNum}"]`).forEach(el => el.classList.add("hovered"));
      });
      yGroup.addEventListener("mouseleave", () => {
        yRect.classList.remove("yolo-hovered");
        t.hoveredElementId = null;
        H();
        document.querySelectorAll(`.inst-table-row[data-id="${bNum}"]`).forEach(el => el.classList.remove("hovered"));
      });

      r.svgYoloGroup.appendChild(yGroup);
    }

    // 4. Interactive Node Pin
    let pinG = document.createElementNS("http://www.w3.org/2000/svg", "g");
    pinG.setAttribute("id", `node-pin-${bNum}`);
    pinG.setAttribute("transform", `translate(${bx + bw / 2}, ${by + bh / 2})`);
    pinG.style.cursor = "pointer";

    let pinRing = document.createElementNS("http://www.w3.org/2000/svg", "circle");
    pinRing.setAttribute("r", "14");
    pinRing.setAttribute("class", "interactive-target-ring");
    pinRing.style.display = t.selectedElementId === bNum ? "block" : "none";
    pinG.appendChild(pinRing);
    r.svgInteractiveNodes.appendChild(pinG);
  });

  z();
  N();
}

function z() {
  if (!r.svgConnectorLines) return;
  r.svgConnectorLines.innerHTML = "";
  let maps = Object.values(t.customMappings || {});
  if (maps.length === 0) return;
  let pageItems = P();

  maps.forEach(m => {
    if (!m) return;
    let tagTxt = m.tag_text || "Tag";
    let canonName = m.canonical_name || "Instrument";
    let sym = pageItems.find(c => String(c.balloon_number || c.id) === String(m.symbol_id));
    let tag = m.tag_id ? pageItems.find(c => String(c.balloon_number || c.id) === String(m.tag_id)) : null;
    if (!tag && m.tag_text) {
      tag = pageItems.find(c => {
        let txt = String(c.cleaned_text || c.assigned_tag || c.raw_ocr_text || "").trim();
        return txt === m.tag_text || txt.includes(m.tag_text);
      });
    }

    let sx = 0, sy = 0, tx = 0, ty = 0;
    if (sym && (sym.bounding_box || sym.bbox)) {
      let b = sym.bounding_box || sym.bbox;
      sx = b[0] + b[2] / 2;
      sy = b[1] + b[3] / 2;
    }
    if (tag && (tag.bounding_box || tag.bbox)) {
      let b = tag.bounding_box || tag.bbox;
      tx = b[0] + b[2] / 2;
      ty = b[1] + b[3] / 2;
    }
    if (!sx && !sy) return;
    if (!tx && !ty) { tx = sx - 60; ty = sy - 40; }

    let line = document.createElementNS("http://www.w3.org/2000/svg", "line");
    line.setAttribute("x1", tx);
    line.setAttribute("y1", ty);
    line.setAttribute("x2", sx);
    line.setAttribute("y2", sy);
    line.setAttribute("class", "svg-connector-line mapped-manual");
    line.setAttribute("marker-end", "url(#arrowhead-gold)");
    line.setAttribute("title", `${tagTxt} → ${canonName}`);
    line.addEventListener("click", ev => {
      ev.stopPropagation();
      K(m);
    });
    r.svgConnectorLines.appendChild(line);
  });
}

function te(item, group, circle, text, leader, ev) {
  ev.stopPropagation();
  t.isDraggingBalloon = !0;
  t.draggedChar = item;
  t.draggedBalloonNum = item.balloon_number;
  circle.classList.add("dragging");
  t.activeDragGroup = { group, circle, text, leader };
}

function ne(ev) {
  if (!t.activeDragGroup || !t.draggedChar) return;
  let rect = r.canvasStage.getBoundingClientRect();
  let nx = Math.round((ev.clientX - rect.left - t.panX) / t.zoom);
  let ny = Math.round((ev.clientY - rect.top - t.panY) / t.zoom);
  let { circle, text, leader } = t.activeDragGroup;
  circle.setAttribute("cx", nx);
  circle.setAttribute("cy", ny);
  text.setAttribute("x", nx);
  text.setAttribute("y", ny);
  leader.setAttribute("x1", nx);
  leader.setAttribute("y1", ny);
  t.draggedChar.balloon_center = { x: nx, y: ny };
}

async function re() {
  if (!t.draggedChar) return;
  let bNum = t.draggedBalloonNum;
  if (t.activeDragGroup && t.activeDragGroup.circle) {
    t.activeDragGroup.circle.classList.remove("dragging");
  }
  t.isDraggingBalloon = !1;
  t.draggedChar = null;
  t.activeDragGroup = null;
  if (t.reportData && t.reportData.characteristics) {
    try {
      await fetch(`${e}/api/characteristics/${t.currentDocId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ characteristics: t.reportData.characteristics })
      });
      o(`Repositioned Balloon #${bNum}`);
    } catch (err) {
      console.warn("Failed to persist balloon position:", err);
    }
  }
}

// Requirement 3: Exact OCR category color & 5px outward expansion on cursor hover
function B(item) {
  if (!r.svgSpotlightGroup) return;
  r.svgSpotlightGroup.innerHTML = "";
  let bbox = item.bounding_box || item.bbox;
  if (!bbox) return;

  let [bx, by, bw, bh] = bbox;
  let ocrColor = getItemOcrColor(item);
  let isYolo = O(item);
  let linkedTag = L(item);

  // Strictly align with exact bounding box without bleeding outside
  let spotRect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
  spotRect.setAttribute("x", bx);
  spotRect.setAttribute("y", by);
  spotRect.setAttribute("width", bw);
  spotRect.setAttribute("height", bh);
  spotRect.setAttribute("class", "gold-spotlight ocr-exact-hover");
  spotRect.setAttribute("fill", linkedTag ? "rgba(16, 185, 129, 0.22)" : isYolo ? "rgba(0, 242, 254, 0.22)" : ocrColor.fill);
  spotRect.setAttribute("stroke", linkedTag ? "#10b981" : isYolo ? "#00f2fe" : ocrColor.stroke);
  spotRect.setAttribute("stroke-width", "1.5");
  spotRect.setAttribute("rx", isYolo ? "2" : "0");
  spotRect.setAttribute("pointer-events", "none");
  spotRect.style.pointerEvents = "none";
  r.svgSpotlightGroup.appendChild(spotRect);

  // Linked tag visualization guideline
  if (linkedTag) {
    let tagItem = P().find(c => {
      let txt = String(c.cleaned_text || c.assigned_tag || c.raw_ocr_text || "").trim();
      return txt === linkedTag || txt.includes(linkedTag);
    });
    if (tagItem && (tagItem.bounding_box || tagItem.bbox)) {
      let tb = tagItem.bounding_box || tagItem.bbox;
      let tagRect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      tagRect.setAttribute("x", tb[0]);
      tagRect.setAttribute("y", tb[1]);
      tagRect.setAttribute("width", tb[2]);
      tagRect.setAttribute("height", tb[3]);
      tagRect.setAttribute("class", "gold-spotlight ocr-exact-hover");
      tagRect.setAttribute("fill", "rgba(47, 136, 255, 0.22)");
      tagRect.setAttribute("stroke", "#2F88FF");
      tagRect.setAttribute("stroke-width", "1.5");
      tagRect.setAttribute("rx", "0");
      tagRect.style.pointerEvents = "none";
      r.svgSpotlightGroup.appendChild(tagRect);

      let line = document.createElementNS("http://www.w3.org/2000/svg", "line");
      line.setAttribute("x1", tb[0] + tb[2] / 2);
      line.setAttribute("y1", tb[1] + tb[3] / 2);
      line.setAttribute("x2", bx + bw / 2);
      line.setAttribute("y2", by + bh / 2);
      line.setAttribute("stroke", "#10b981");
      line.setAttribute("stroke-width", "2.5");
      line.setAttribute("stroke-dasharray", "4,3");
      line.setAttribute("marker-end", "url(#arrowhead-gold)");
      line.style.pointerEvents = "none";
      r.svgSpotlightGroup.appendChild(line);
    }
  }

  // Floating spotlight category & tag badge
  let badgeG = document.createElementNS("http://www.w3.org/2000/svg", "g");
  badgeG.setAttribute("class", "floating-spotlight-badge");
  badgeG.setAttribute("pointer-events", "none");
  badgeG.style.pointerEvents = "none";

  let labelStr = "";
  if (linkedTag) {
    labelStr = `🏷️ ${linkedTag} (${J(item.characteristic_type || "VALVE")})`;
  } else if (isYolo) {
    let confStr = item.confidence ? ` ${Math.round(item.confidence * 100)}%` : "";
    labelStr = `🎯 YOLO: ${(item.raw_ocr_text || item.characteristic_type).toUpperCase()}${confStr}`;
  } else {
    let clean = String(item.cleaned_text || item.assigned_tag || item.raw_ocr_text || `Item #${item.balloon_number}`).trim();
    labelStr = `${clean} (${(item.characteristic_type || "ITEM").toUpperCase()})`;
  }

  let badgeW = Math.max(labelStr.length * 8.5 + 24, 110);
  let badgeX = bx + bw / 2;
  let badgeY = Math.max(by - 26, 30);

  let bg = document.createElementNS("http://www.w3.org/2000/svg", "rect");
  bg.setAttribute("x", badgeX - badgeW / 2);
  bg.setAttribute("y", badgeY - 18);
  bg.setAttribute("width", badgeW);
  bg.setAttribute("height", 24);
  bg.setAttribute("rx", "6");
  bg.setAttribute("fill", linkedTag ? "#0f172a" : "rgba(15, 23, 42, 0.94)");
  bg.setAttribute("stroke", linkedTag ? "#10b981" : isYolo ? "#00f2fe" : ocrColor.stroke);
  bg.setAttribute("stroke-width", "2");
  bg.setAttribute("pointer-events", "none");
  bg.style.pointerEvents = "none";

  let tx = document.createElementNS("http://www.w3.org/2000/svg", "text");
  tx.setAttribute("x", badgeX);
  tx.setAttribute("y", badgeY - 2);
  tx.setAttribute("text-anchor", "middle");
  tx.setAttribute("fill", linkedTag ? "#34d399" : "#ffffff");
  tx.setAttribute("font-weight", "700");
  tx.setAttribute("font-size", "12px");
  tx.setAttribute("pointer-events", "none");
  tx.style.pointerEvents = "none";
  tx.textContent = labelStr;

  badgeG.appendChild(bg);
  badgeG.appendChild(tx);
  r.svgSpotlightGroup.appendChild(badgeG);
}

// Multi-highlight with 5px expansion
function V(items, label = "") {
  if (!r.svgSpotlightGroup) return;
  r.svgSpotlightGroup.innerHTML = "";
  if (!items || items.length === 0) return;

  items.forEach(item => {
    let bbox = item.bounding_box || item.bbox;
    if (!bbox) return;
    let [bx, by, bw, bh] = bbox;
    let color = getItemOcrColor(item);
    let rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    rect.setAttribute("x", bx);
    rect.setAttribute("y", by);
    rect.setAttribute("width", bw);
    rect.setAttribute("height", bh);
    rect.setAttribute("class", "gold-spotlight ocr-exact-hover");
    rect.setAttribute("fill", color.fill || "rgba(47, 136, 255, 0.22)");
    rect.setAttribute("stroke", color.stroke || "#2F88FF");
    rect.setAttribute("stroke-width", "1.5");
    rect.setAttribute("rx", "0");
    rect.style.cursor = "pointer";
    rect.addEventListener("click", ev => {
      ev.stopPropagation();
      U(item);
    });
    r.svgSpotlightGroup.appendChild(rect);
  });
  ie(items);
}

function ie(items) {
  if (!items || items.length === 0 || !r.canvasStage) return;
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  items.forEach(c => {
    let bbox = c.bounding_box || c.bbox;
    if (bbox) {
      minX = Math.min(minX, bbox[0]);
      minY = Math.min(minY, bbox[1]);
      maxX = Math.max(maxX, bbox[0] + bbox[2]);
      maxY = Math.max(maxY, bbox[1] + bbox[3]);
    }
  });
  if (minX === Infinity) return;
  let rect = r.canvasStage.getBoundingClientRect();
  let spanW = Math.max(maxX - minX + 200, 400);
  let spanH = Math.max(maxY - minY + 200, 300);
  let scaleX = rect.width / spanW;
  let scaleY = rect.height / spanH;
  let newZoom = Math.min(Math.max(Math.min(scaleX, scaleY), 0.25), 2.2);
  let midX = (minX + maxX) / 2;
  let midY = (minY + maxY) / 2;
  t.zoom = newZoom;
  t.panX = rect.width / 2 - midX * newZoom;
  t.panY = rect.height / 2 - midY * newZoom;
  x();
  S();
  C();
}

function H() {
  if (!r.svgSpotlightGroup) return;
  r.svgSpotlightGroup.innerHTML = "";
  if (t.hoveredElementId === null && t.selectedElementId) {
    let item = F().find(c => (c.balloon_number || c.id) === t.selectedElementId);
    if (item) B(item);
  }
}

function U(item) {
  if (t.activeModule === "mapping" && t.mapModeActive) {
    W(item);
    return;
  }
  q(item.balloon_number || item.id, !1);
}

function W(item) {
  if (t.connectStep === 1 || !t.selectedTagForConnect) {
    if (A(item)) {
      o("Step 1: Please click the Tag ID first, then the Instrument.", !0);
      return;
    }
    t.selectedTagForConnect = item;
    t.connectStep = 2;
    r.connectorHudBanner && r.connectorHudBanner.classList.remove("hidden");
    let tagTxt = item.cleaned_text || item.assigned_tag || item.raw_ocr_text || `Tag #${item.balloon_number}`;
    r.linkInputSource && (r.linkInputSource.value = tagTxt);
    r.linkInputTarget && (r.linkInputTarget.value = "");
    r.connectorBannerText && (r.connectorBannerText.innerHTML = `● <strong>Step 1 Selected:</strong> Tag ID "<strong>${tagTxt}</strong>". <strong>Step 2:</strong> Click target Instrument symbol on drawing...`);
    o(`Step 1: Picked Tag ID "${tagTxt}". Now click Instrument symbol.`);
    D(!1);
    R();
  } else if (t.connectStep === 2) {
    let sourceTag = t.selectedTagForConnect;
    if (!A(item)) {
      t.selectedTagForConnect = item;
      let tagTxt = item.cleaned_text || item.assigned_tag || item.raw_ocr_text || `Tag #${item.balloon_number}`;
      r.linkInputSource && (r.linkInputSource.value = tagTxt);
      r.connectorBannerText && (r.connectorBannerText.innerHTML = `● <strong>Step 1 Selected:</strong> Tag ID "<strong>${tagTxt}</strong>". <strong>Step 2:</strong> Click target Instrument symbol on drawing...`);
      o(`Updated Step 1 Tag ID to "${tagTxt}". Now click Instrument symbol.`);
      R();
      return;
    }
    let targetInst = item;
    let canonName = (targetInst.characteristic_type || targetInst.cleaned_text || "VALVE").replace(/\s*\(.*\)$/, "").trim();
    let tagTxt = sourceTag.cleaned_text || sourceTag.assigned_tag || sourceTag.raw_ocr_text || `Tag #${sourceTag.balloon_number}`;
    r.linkInputSource && (r.linkInputSource.value = tagTxt);
    r.linkInputTarget && (r.linkInputTarget.value = canonName);
    targetInst.assigned_tag = tagTxt;
    targetInst.associated_tag = tagTxt;
    targetInst.cleaned_text = `${canonName}: ${tagTxt}`;
    oe(targetInst, sourceTag);
    D(!0);
    G();
  }
}

function ae(ev) {
  if (!r.svgRubberbandGroup || !t.selectedTagForConnect) return;
  r.svgRubberbandGroup.innerHTML = "";
  let bbox = t.selectedTagForConnect.bounding_box || t.selectedTagForConnect.bbox;
  if (!bbox) return;
  let [bx, by, bw, bh] = bbox;
  let startX = bx + bw / 2;
  let startY = by + bh / 2;
  let rect = r.canvasStage.getBoundingClientRect();
  let mouseX = (ev.clientX - rect.left - t.panX) / t.zoom;
  let mouseY = (ev.clientY - rect.top - t.panY) / t.zoom;

  let line = document.createElementNS("http://www.w3.org/2000/svg", "line");
  line.setAttribute("x1", startX);
  line.setAttribute("y1", startY);
  line.setAttribute("x2", mouseX);
  line.setAttribute("y2", mouseY);
  line.setAttribute("class", "rubberband-guideline");
  line.setAttribute("marker-end", "url(#arrowhead)");
  r.svgRubberbandGroup.appendChild(line);
}

function G() {
  t.connectStep = 1;
  t.selectedTagForConnect = null;
  r.connectorHudBanner && r.connectorHudBanner.classList.add("hidden");
  r.svgRubberbandGroup && (r.svgRubberbandGroup.innerHTML = "");
  R();
}

async function oe(inst, tag) {
  try {
    let instId = inst.balloon_number || inst.id;
    let canonName = (inst.characteristic_type || "VALVE").replace(/\s*\(.*\)$/, "").trim();
    let tagTxt = tag.cleaned_text || tag.assigned_tag || tag.raw_ocr_text || `Tag #${tag.balloon_number}`;

    t.customMappings[String(instId)] = {
      symbol_id: instId,
      tag_text: tagTxt,
      tag_id: tag.balloon_number || tag.id,
      canonical_name: canonName,
      manual: !0
    };

    inst.assigned_tag = tagTxt;
    inst.associated_tag = tagTxt;
    inst.linked_tag = tagTxt;
    inst.cleaned_text = `${canonName}: ${tagTxt}`;

    if (t.reportData && t.reportData.characteristics) {
      let instBox = inst.bounding_box || inst.bbox;
      t.reportData.characteristics.forEach(c => {
        let cid = c.balloon_number || c.id;
        let isSameId = String(cid) === String(instId);
        let isSameBox = instBox && c.bounding_box && I(instBox, c.bounding_box);
        if (isSameId || isSameBox) {
          c.assigned_tag = tagTxt;
          c.associated_tag = tagTxt;
          c.linked_tag = tagTxt;
          c.cleaned_text = `${canonName}: ${tagTxt}`;
        }
      });
    }

    t.cachedMergedCharacteristics = null;
    t.cachedFilteredCharacteristics = null;
    d();
    D(!0);
    r.linkLocateBtn && (r.linkLocateBtn.style.display = "inline-flex");
    t.lastLinkedKey = String(instId);

    let res = await fetch(`${e}/api/pid/mapping/${t.currentDocId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mappings: t.customMappings })
    });
    if (!res.ok) throw Error("Failed to save mapping to backend.");

    try {
      if (t.reportData && t.reportData.characteristics) {
        await fetch(`${e}/api/characteristics/${t.currentDocId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ characteristics: t.reportData.characteristics })
        });
      }
    } catch (err) {
      console.warn("Could not persist characteristics to backend:", err);
    }

    o(`Transferred Tag ID: ${tagTxt} → ${canonName}`);
    X();
    z();
    Y();
    Z();
    R();
    K(String(instId));
  } catch (err) {
    console.error("saveMappingConnection error:", err);
    o(`Mapping error: ${err.message}`, !0);
  }
}

function K(target) {
  let mapKey = null;
  let mapObj = null;

  if (typeof target === "object" && target) {
    mapKey = target.id || target.symbol_id;
    mapObj = t.customMappings[mapKey] || target;
  } else if (target) {
    mapKey = String(target);
    mapObj = t.customMappings[mapKey];
  }

  if (!mapObj) {
    let entry = Object.entries(t.customMappings || {}).find(([k, v]) => k === mapKey || v.tag_text === target || v.canonical_name === target);
    if (entry) {
      mapKey = entry[0];
      mapObj = entry[1];
    }
  }

  let pageItems = P();
  let sym = pageItems.find(c => String(c.balloon_number || c.id) === String(mapKey));
  if (!sym && mapObj?.canonical_name) {
    sym = pageItems.find(c => (c.characteristic_type || c.cleaned_text || "").toUpperCase().includes(mapObj.canonical_name.toUpperCase()));
  }

  let tag = null;
  if (mapObj?.tag_id) {
    tag = pageItems.find(c => String(c.balloon_number || c.id) === String(mapObj.tag_id));
  }
  if (!tag && mapObj?.tag_text) {
    tag = pageItems.find(c => {
      let txt = String(c.cleaned_text || c.assigned_tag || c.raw_ocr_text || "").trim();
      return txt === mapObj.tag_text || txt.includes(mapObj.tag_text);
    });
  }

  let symBox = sym ? (sym.bounding_box || sym.bbox) : null;
  let tagBox = tag ? (tag.bounding_box || tag.bbox) : null;

  if (!symBox && !tagBox) {
    o(`Could not locate ${mapObj?.tag_text || "item"} on current sheet.`, !0);
    return;
  }

  let midX, midY;
  if (symBox && tagBox) {
    midX = (symBox[0] + symBox[2] / 2 + tagBox[0] + tagBox[2] / 2) / 2;
    midY = (symBox[1] + symBox[3] / 2 + tagBox[1] + tagBox[3] / 2) / 2;
  } else if (symBox) {
    midX = symBox[0] + symBox[2] / 2;
    midY = symBox[1] + symBox[3] / 2;
  } else {
    midX = tagBox[0] + tagBox[2] / 2;
    midY = tagBox[1] + tagBox[3] / 2;
  }

  let rect = r.canvasStage.getBoundingClientRect();
  t.zoom = Math.max(t.zoom, 1.25);
  t.panX = rect.width / 2 - midX * t.zoom;
  t.panY = rect.height / 2 - midY * t.zoom;
  x();
  S();
  C();

  if (r.svgSpotlightGroup) {
    r.svgSpotlightGroup.innerHTML = "";
    let drawBox = (box, label, fill) => {
      if (!box) return;
      let [bx, by, bw, bh] = box;
      let sRect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      sRect.setAttribute("x", bx);
      sRect.setAttribute("y", by);
      sRect.setAttribute("width", bw);
      sRect.setAttribute("height", bh);
      sRect.setAttribute("class", "gold-spotlight ocr-exact-hover");
      sRect.setAttribute("fill", fill || "rgba(5, 150, 105, 0.25)");
      sRect.setAttribute("stroke", fill ? fill.replace("0.25", "1") : "#10b981");
      sRect.setAttribute("stroke-width", "1.5");
      sRect.setAttribute("rx", "0");
      sRect.style.pointerEvents = "none";
      r.svgSpotlightGroup.appendChild(sRect);

      let bG = document.createElementNS("http://www.w3.org/2000/svg", "g");
      bG.setAttribute("class", "floating-spotlight-badge");
      bG.style.pointerEvents = "none";
      let bW = Math.max(label.length * 8 + 20, 80);
      let bX = bx + bw / 2;
      let bY = Math.max(by - 22, 25);

      let bBg = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      bBg.setAttribute("x", bX - bW / 2);
      bBg.setAttribute("y", bY - 16);
      bBg.setAttribute("width", bW);
      bBg.setAttribute("height", 22);
      bBg.setAttribute("rx", "5");
      bBg.setAttribute("fill", "#0f172a");
      bBg.setAttribute("stroke", "#10b981");
      bBg.setAttribute("stroke-width", "1.5");
      bG.appendChild(bBg);

      let bTx = document.createElementNS("http://www.w3.org/2000/svg", "text");
      bTx.setAttribute("x", bX);
      bTx.setAttribute("y", bY - 2);
      bTx.setAttribute("text-anchor", "middle");
      bTx.setAttribute("fill", "#ffffff");
      bTx.setAttribute("font-size", "11px");
      bTx.setAttribute("font-weight", "bold");
      bTx.textContent = label;
      bG.appendChild(bTx);
      r.svgSpotlightGroup.appendChild(bG);
    };

    if (tagBox) drawBox(tagBox, `🏷️ Tag: ${mapObj?.tag_text || "Tag ID"}`, "rgba(47, 136, 255, 0.25)");
    if (symBox) drawBox(symBox, `🏷️ ${mapObj?.tag_text || "Tag"} (${mapObj?.canonical_name || "VALVE"})`, "rgba(5, 150, 105, 0.25)");
    if (symBox && tagBox) {
      let gLine = document.createElementNS("http://www.w3.org/2000/svg", "line");
      gLine.setAttribute("x1", tagBox[0] + tagBox[2] / 2);
      gLine.setAttribute("y1", tagBox[1] + tagBox[3] / 2);
      gLine.setAttribute("x2", symBox[0] + symBox[2] / 2);
      gLine.setAttribute("y2", symBox[1] + symBox[3] / 2);
      gLine.setAttribute("stroke", "#10b981");
      gLine.setAttribute("stroke-width", "2.5");
      gLine.setAttribute("stroke-dasharray", "5,3");
      gLine.setAttribute("marker-end", "url(#arrowhead-gold)");
      gLine.style.pointerEvents = "none";
      r.svgSpotlightGroup.appendChild(gLine);
    }
  }

  o(`📍 Located: ${mapObj?.tag_text || "Tag"} → ${mapObj?.canonical_name || "Instrument"}`);
}

function q(itemNum, centerCanvas = !1) {
  t.selectedElementId = itemNum;
  let item = P().find(c => (c.balloon_number || c.id) === itemNum);
  if (!item) return;

  document.querySelectorAll(".interactive-target-ring").forEach(el => el.style.display = "none");
  let pin = document.getElementById(`node-pin-${itemNum}`);
  if (pin) {
    let ring = pin.querySelector(".interactive-target-ring");
    ring && (ring.style.display = "block");
  }

  document.querySelectorAll(".inst-table-row").forEach(row => {
    let isMatch = row.getAttribute("data-id") === String(itemNum);
    row.classList.toggle("selected", isMatch);
    isMatch && row.scrollIntoView({ behavior: "smooth", block: "nearest" });
  });

  r.inspectTagId && (r.inspectTagId.value = item.cleaned_text || item.assigned_tag || item.raw_ocr_text || `Item #${itemNum}`);
  r.inspectCategory && (r.inspectCategory.value = J(item.characteristic_type || "Valve"));
  r.inspectDiameter && (r.inspectDiameter.value = item.diameter || item.thread_spec || "—");
  r.inspectConfidence && (r.inspectConfidence.value = `${Math.round((parseFloat(item.confidence) || 1) * 100)}%`);

  let bbox = item.bounding_box || item.bbox || [0, 0, 0, 0];
  r.inspectCoordX && (r.inspectCoordX.value = bbox[0]);
  r.inspectCoordY && (r.inspectCoordY.value = bbox[1]);
  r.inspectMeasuredVal && (r.inspectMeasuredVal.value = item.measured_value !== void 0 && item.measured_value !== null ? item.measured_value : "");
  r.inspectStatus && (r.inspectStatus.value = item.status || "UNMEASURED");

  if (centerCanvas) {
    let rect = r.canvasStage.getBoundingClientRect();
    let cx = bbox[0] + bbox[2] / 2;
    let cy = bbox[1] + bbox[3] / 2;
    t.panX = rect.width / 2 - cx * t.zoom;
    t.panY = rect.height / 2 - cy * t.zoom;
    x();
    S();
    C();
  }
  B(item);
}

function J(type) {
  let lower = String(type || "").toLowerCase();
  if (lower.includes("valve")) return "Valve";
  if (lower.includes("motor") || lower.includes("pump")) return "Motor";
  if (lower.includes("instrument")) return "Instrument";
  if (lower.includes("piping") || lower.includes("line")) return "Piping";
  if (lower.includes("equipment") || lower.includes("tank")) return "Equipment";
  return "Notes";
}

function se(mod = "instrumentation", silent = false) {
  let titles = {
    instrumentation: "Instrumentation",
    mapping: "Mapping",
    bom: "Bill Of Material",
    editing: "Editing"
  };
  if (!mod || !titles[mod]) {
    mod = "instrumentation";
  }
  t.activeModule = mod;
  r.moduleDropdownMenu && r.moduleDropdownMenu.classList.add("hidden");
  r.currentModuleTitle && (r.currentModuleTitle.textContent = titles[mod]);
  r.moduleViewInstrumentation && r.moduleViewInstrumentation.classList.toggle("active", mod === "instrumentation");
  r.moduleViewMapping && r.moduleViewMapping.classList.toggle("active", mod === "mapping");
  r.moduleViewBom && r.moduleViewBom.classList.toggle("active", mod === "bom");
  r.moduleViewEditing && r.moduleViewEditing.classList.toggle("active", mod === "editing");
  document.querySelectorAll(".module-select-opt").forEach(el => {
    el.classList.toggle("active", el.getAttribute("data-module") === mod);
  });
  if (mod === "mapping" && t.mapModeActive) {
    r.connectorHudBanner && r.connectorHudBanner.classList.remove("hidden");
  } else {
    G();
  }
  if (!silent) {
    o(`Switched view to ${titles[mod]}`);
  }
}

function ce() {
  r.moduleTitleBtn && r.moduleTitleBtn.addEventListener("click", ev => {
    ev.stopPropagation();
    r.moduleDropdownMenu.classList.toggle("hidden");
    r.exportMenu.classList.add("hidden");
    r.docMenu.classList.add("hidden");
    r.changeViewMenu.classList.add("hidden");
  });
  document.querySelectorAll(".module-select-opt").forEach(btn => {
    btn.addEventListener("click", () => se(btn.getAttribute("data-module")));
  });
  r.instFilterToggleBtn && r.instFilterToggleBtn.addEventListener("click", () => {
    t.isFilterMinimized = !t.isFilterMinimized;
    r.instTopCard.classList.toggle("minimized", t.isFilterMinimized);
    r.instToggleIcon && (r.instToggleIcon.src = t.isFilterMinimized ? "assets/module_window/Instrumentation Top Section Maximize Icon.svg" : "assets/module_window/Instrumentation Top Section Minimize Icon.svg");
  });
  document.querySelectorAll("#inst-filter-body .category-card").forEach(card => {
    card.addEventListener("click", () => {
      let cat = card.getAttribute("data-category");
      t.categoryFilters[cat] = !t.categoryFilters[cat];
      card.classList.toggle("active", t.categoryFilters[cat]);
      let img = card.querySelector(".checkbox-img");
      img && (img.src = t.categoryFilters[cat] ? "assets/module_window/Instrument Checkbox Active.svg" : "assets/module_window/Instrument Checkbox Inactive.svg");
      Y();
      R();
    });
  });
  document.querySelectorAll(".sub-type-chip").forEach(chip => {
    chip.addEventListener("click", ev => {
      ev.stopPropagation();
      let menu = chip.parentElement.querySelector(".sub-chip-menu");
      let isHidden = menu.classList.contains("hidden");
      document.querySelectorAll(".sub-chip-menu").forEach(el => el.classList.add("hidden"));
      isHidden && menu.classList.remove("hidden");
    });
  });
  document.querySelectorAll(".sub-chip-menu button").forEach(item => {
    item.addEventListener("click", ev => {
      ev.stopPropagation();
      let wrapper = item.closest(".sub-chip-dropdown-wrapper");
      let chip = wrapper.querySelector(".sub-type-chip");
      let subKey = chip.getAttribute("data-sub");
      let val = item.getAttribute("data-val");
      wrapper.querySelectorAll(".sub-chip-menu button").forEach(el => el.classList.remove("selected"));
      item.classList.add("selected");
      chip.querySelector("span:first-child").textContent = item.textContent;
      chip.classList.add("active");
      item.parentElement.classList.add("hidden");
      t.subTypeFilter[subKey] = val;
      Y();
      R();
      o(`Filter applied: ${item.textContent}`);
    });
  });
  r.overallViewToggleBtn && r.overallViewToggleBtn.addEventListener("click", () => {
    t.overallViewActive = !t.overallViewActive;
    r.overallViewToggleBtn.classList.toggle("active", t.overallViewActive);
    r.overallToggleImg && (r.overallToggleImg.src = t.overallViewActive ? "assets/module_window/Overall View Toggle Active.svg" : "assets/module_window/Overall View Toggle Inactive.svg");
    t.overallViewActive ? b() : y(0.6);
  });
}

function Y() {
  if (!r.instTableBody) return;
  r.instTableBody.innerHTML = "";
  let list = F();
  if (list.length === 0) {
    r.instTableBody.innerHTML = '<div style="padding: 24px; color: #888; font-size: 13px; text-align: center;">No characteristics match the active filter criteria.</div>';
    return;
  }
  list.forEach((item, idx) => {
    let bNum = item.balloon_number || item.id || idx + 1;
    let ctype = (item.characteristic_type || "OTHER").toUpperCase();
    let spec = item.diameter || item.thread_spec || item.fit_class || "—";
    let bbox = item.bounding_box || item.bbox || [0, 0, 0, 0];
    let conf = Math.round((parseFloat(item.confidence) || 1) * 100);
    let confClass = conf >= 95 ? "conf-high" : "conf-med";

    let row = document.createElement("div");
    row.className = `inst-table-row ${bNum === t.selectedElementId ? "selected" : ""}`;
    row.setAttribute("data-id", bNum);
    row.innerHTML = `
      <div class="row-col-num">${bNum}</div>
      <div class="row-col-cat" title="${item.cleaned_text || ctype}">
        <span>${ctype}</span>
      </div>
      <div class="row-col-diam" title="${item.cleaned_text || spec}">${item.cleaned_text || spec}</div>
      <div class="row-col-coords">(${bbox[0]}, ${bbox[1]})</div>
      <div class="row-col-conf ${confClass}">${conf}%</div>
    `;
    row.addEventListener("click", () => q(bNum, !0));
    row.addEventListener("mouseenter", () => B(item));
    row.addEventListener("mouseleave", H);
    r.instTableBody.appendChild(row);
  });
}

function le() {
  t.mapModeActive = !1;
  r.mapModeToggleBtn && (r.mapModeToggleBtn.classList.remove("active"), r.mapModeToggleBtn.setAttribute("aria-checked", "false"));
  r.mapModeImg && (r.mapModeImg.src = "assets/mapping/Map Mode Inactive Mode Icon.svg");
  r.connectorHudBanner && r.connectorHudBanner.classList.add("hidden");
  r.mappingFilterToggleBtn && r.mappingFilterToggleBtn.addEventListener("click", () => {
    t.isMappingTopMinimized = !t.isMappingTopMinimized;
    r.mappingTopCard && r.mappingTopCard.classList.toggle("minimized", t.isMappingTopMinimized);
    r.mappingToggleIcon && (r.mappingToggleIcon.src = t.isMappingTopMinimized ? "assets/module_window/Instrumentation Top Section Maximize Icon.svg" : "assets/module_window/Instrumentation Top Section Minimize Icon.svg");
  });
  D(!1);
  r.linkInputSource && r.linkInputSource.addEventListener("input", () => D(!1));
  r.linkInputTarget && r.linkInputTarget.addEventListener("input", () => D(!1));
  r.mapModeToggleBtn && r.mapModeToggleBtn.addEventListener("click", () => {
    t.mapModeActive = !t.mapModeActive;
    r.mapModeToggleBtn.classList.toggle("active", t.mapModeActive);
    r.mapModeToggleBtn.setAttribute("aria-checked", t.mapModeActive ? "true" : "false");
    r.mapModeImg && (r.mapModeImg.src = t.mapModeActive ? "assets/mapping/Map Mode Active Mode Icon.svg" : "assets/mapping/Map Mode Inactive Mode Icon.svg");
    if (t.mapModeActive) {
      r.connectorHudBanner && r.connectorHudBanner.classList.remove("hidden");
      r.connectorBannerText && (r.connectorBannerText.innerHTML = "● <strong>Step 1:</strong> Click a Tag ID (or Instrument symbol) on diagram to map...");
    } else {
      G();
    }
    N();
    R();
    o(`Map Mode ${t.mapModeActive ? "Enabled" : "Disabled"}`);
  });
  r.connectorCancelBtn && r.connectorCancelBtn.addEventListener("click", G);
  r.linkActionBtn && r.linkActionBtn.addEventListener("click", async () => {
    let src = r.linkInputSource.value.trim();
    let tgt = r.linkInputTarget.value.trim();
    if (!src || !tgt) {
      o("Please specify Tag ID and Instrument symbol.", !0);
      return;
    }
    let key = `manual_${Date.now()}`;
    t.customMappings[key] = { symbol_id: key, tag_text: src, canonical_name: tgt, manual: !0 };
    try {
      await fetch(`${e}/api/pid/mapping/${t.currentDocId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mappings: t.customMappings })
      });
      D(!0);
      r.linkLocateBtn && (r.linkLocateBtn.style.display = "inline-flex");
      t.lastLinkedKey = key;
      o(`Linked: ${src} → ${tgt}`);
      X();
      z();
      Z();
      R();
      K(key);
    } catch {
      o("Could not save mapping.", !0);
    }
  });
  r.linkLocateBtn && r.linkLocateBtn.addEventListener("click", () => {
    K(t.lastLinkedKey || r.linkInputSource.value.trim());
  });
  r.mappingSearchInput && r.mappingSearchInput.addEventListener("input", () => {
    X(r.mappingSearchInput.value.toLowerCase().trim());
  });
  r.mappingSearchBtn && r.mappingSearchBtn.addEventListener("click", () => {
    X(r.mappingSearchInput.value.toLowerCase().trim());
  });
}

function X(query = "") {
  if (!r.mappingItemsList) return;
  r.mappingItemsList.innerHTML = "";
  let list = [];
  Object.entries(t.customMappings || {}).forEach(([k, v]) => {
    v && list.push({
      id: k,
      symbol_id: v.symbol_id,
      tag_id: v.tag_id,
      source: v.tag_text || `Tag ${k}`,
      target: v.canonical_name || "VALVE",
      page: t.currentPage,
      isCustom: !0
    });
  });

  let filtered = list.filter(item => !query || item.source.toLowerCase().includes(query) || item.target.toLowerCase().includes(query));
  if (filtered.length === 0) {
    r.mappingItemsList.innerHTML = `
      <div class="empty-mapping-state">
        <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#64748b" stroke-width="1.7" style="margin-bottom: 8px;">
          <circle cx="12" cy="12" r="10"></circle>
          <line x1="12" y1="8" x2="12" y2="12"></line>
          <line x1="12" y1="16" x2="12.01" y2="16"></line>
        </svg>
        <div style="font-weight: 600; color: #94a3b8; font-size: 13px;">No Links Created (0 Links)</div>
        <div style="font-size: 11px; color: #64748b; margin-top: 5px; line-height: 1.4;">
          Turn on <strong>Map Mode</strong> above.<br>
          <strong>Step 1:</strong> Click Tag ID on drawing.<br>
          <strong>Step 2:</strong> Click Instrument symbol.
        </div>
      </div>
    `;
    return;
  }

  filtered.forEach((item, idx) => {
    let card = document.createElement("div");
    card.className = "mapping-item-card";
    card.innerHTML = `
      <div class="map-card-left">
        <span class="map-item-num">${idx + 1}</span>
        <span class="map-item-title">${item.source} → ${item.target}</span>
      </div>
      <div class="map-card-right">
        <span class="map-page-badge">Page ${item.page}</span>
        <div class="map-card-actions">
          <button class="map-action-btn btn-locate" data-id="${item.id}" title="Locate on Diagram">
            <span>Locate</span>
            <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="12" cy="12" r="7"></circle>
              <line x1="12" y1="1" x2="12" y2="5"></line>
              <line x1="12" y1="19" x2="12" y2="23"></line>
              <line x1="1" y1="12" x2="5" y2="12"></line>
              <line x1="19" y1="12" x2="23" y2="12"></line>
            </svg>
          </button>
          <button class="map-action-btn btn-update" data-id="${item.id}" title="Load into Link tool">
            <span>Update</span>
            <img src="assets/mapping/Update Icon.svg" alt="∨" />
          </button>
          <button class="map-action-btn btn-unlink" data-id="${item.id}" title="Unlink Association">
            <span>Unlink</span>
            <img src="assets/mapping/Unlink Icon.svg" alt="×" />
          </button>
        </div>
      </div>
    `;
    card.querySelector(".btn-locate").addEventListener("click", () => K(item));
    card.querySelector(".btn-update").addEventListener("click", () => {
      r.linkInputSource && (r.linkInputSource.value = item.source);
      r.linkInputTarget && (r.linkInputTarget.value = item.target);
      r.linkLocateBtn && (r.linkLocateBtn.style.display = "inline-flex");
      t.lastLinkedKey = item.id;
      D(!0);
      o(`Loaded ${item.source} → ${item.target} into Link tool.`);
    });
    card.querySelector(".btn-unlink").addEventListener("click", async () => {
      let targetId = item.id;
      delete t.customMappings[targetId];
      D(!1);
      if (t.reportData && t.reportData.characteristics) {
        t.reportData.characteristics.forEach(c => {
          if (String(c.balloon_number || c.id) === String(targetId)) {
            delete c.assigned_tag;
            delete c.associated_tag;
            delete c.linked_tag;
            c.cleaned_text = (c.characteristic_type || "VALVE").replace(/\s*\(.*\)$/, "").trim();
          }
        });
      }
      t.cachedMergedCharacteristics = null;
      t.cachedFilteredCharacteristics = null;
      try {
        await fetch(`${e}/api/pid/mapping/${t.currentDocId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ mappings: t.customMappings })
        });
        o(`Unlinked ${item.source} → ${item.target}`);
        X(r.mappingSearchInput ? r.mappingSearchInput.value.toLowerCase().trim() : "");
        z();
        Y();
        Z();
        R();
      } catch {
        o("Failed to remove mapping.", !0);
      }
    });
    r.mappingItemsList.appendChild(card);
  });
}

const BOM_CATEGORY_INFO = {
  "valve": { title: "Valve ( &#8904; )", symbol: "⋈", code: "VALVE" },
  "motor": { title: "Motor ( &#9411; )", symbol: "Ⓜ", code: "MOTOR" },
  "instrument": { title: "Instrument ( &#11041; )", symbol: "⬡", code: "INSTRUMENT" },
  "piping": { title: "Piping ( &rarr; )", symbol: "→", code: "PIPING" },
  "control-valve": { title: "Control Valve ( &#8904; )", symbol: "⋈", code: "CONTROL_VALVE" },
  "notes": { title: "Notes ( ABC )", symbol: "ABC", code: "NOTES" }
};

function classifyBomCategory(item) {
  let ctype = String(item.characteristic_type || "OTHER").toUpperCase();
  let raw = String(item.raw_ocr_text || item.cleaned_text || "").toUpperCase();
  let assigned = String(item.assigned_tag || item.associated_tag || "").toUpperCase();
  let combined = `${ctype} ${raw} ${assigned}`;

  if (combined.includes("CONTROL_VALVE") || combined.includes("CONTROL VALVE") || (ctype === "VALVE" && (/\b(CV|FCV|PCV|TCV)\b/.test(raw) || /\b(CV|FCV|PCV|TCV)\b/.test(assigned)))) {
    return "control-valve";
  }
  if (ctype.includes("VALVE") || combined.includes("VALVE")) {
    return "valve";
  }
  if (ctype.includes("MOTOR") || ctype.includes("PUMP") || ctype.includes("EQUIPMENT") || ctype.includes("TANK") || ctype.includes("VESSEL") || ctype.includes("REACTOR") || ctype.includes("HEAT_EXCHANGER")) {
    return "motor";
  }
  if (ctype.includes("INSTRUMENT") || combined.includes("INSTRUMENT")) {
    return "instrument";
  }
  if (ctype.includes("LINE") || ctype.includes("PIPING") || combined.includes("PIPING")) {
    return "piping";
  }
  return "notes";
}

function Z() {
  // Update BOM Category Badges matching Image 2
  let pageItems = P();
  let counts = {
    "valve": 0,
    "motor": 0,
    "instrument": 0,
    "piping": 0,
    "control-valve": 0,
    "notes": 0
  };
  pageItems.forEach(item => {
    let cat = classifyBomCategory(item);
    counts[cat] = (counts[cat] || 0) + 1;
  });

  if (r.bomCountValve) r.bomCountValve.textContent = counts["valve"];
  if (r.bomCountMotor) r.bomCountMotor.textContent = counts["motor"];
  if (r.bomCountInstrument) r.bomCountInstrument.textContent = counts["instrument"];
  if (r.bomCountPiping) r.bomCountPiping.textContent = counts["piping"];
  if (r.bomCountControlValve) r.bomCountControlValve.textContent = counts["control-valve"];
  if (r.bomCountNotes) r.bomCountNotes.textContent = counts["notes"];

  // If popup modal is currently open, refresh its table
  if (t.activeBomCategory && r.bomCategoryModal && !r.bomCategoryModal.classList.contains("hidden")) {
    let qStr = r.bomModalSearchInput ? r.bomModalSearchInput.value.trim() : "";
    openBomCategoryModal(t.activeBomCategory, qStr);
  }
}

function openBomCategoryModal(catKey, searchQuery = "") {
  t.activeBomCategory = catKey;
  let info = BOM_CATEGORY_INFO[catKey] || { title: catKey.toUpperCase() };
  if (r.bomModalTitle) r.bomModalTitle.innerHTML = info.title;

  let allPageItems = P();
  let filtered = allPageItems.filter(item => classifyBomCategory(item) === catKey);

  if (searchQuery) {
    let qLow = searchQuery.toLowerCase();
    filtered = filtered.filter(item => {
      let bNum = String(item.balloon_number || item.id || "");
      let tag = String(item.assigned_tag || item.cleaned_text || item.raw_ocr_text || "").toLowerCase();
      let diam = String(item.diameter || item.thread_spec || "").toLowerCase();
      return bNum.includes(qLow) || tag.includes(qLow) || diam.includes(qLow);
    });
  }

  if (r.bomModalCountBadge) {
    r.bomModalCountBadge.textContent = `${filtered.length} Components`;
  }

  renderBomModalTable(filtered);
  if (r.bomCategoryModal) {
    r.bomCategoryModal.classList.remove("hidden");
  }
}

function closeBomCategoryModal() {
  if (r.bomCategoryModal) {
    r.bomCategoryModal.classList.add("hidden");
  }
  H();
}

function renderBomModalTable(items) {
  if (!r.bomModalTableBody) return;
  r.bomModalTableBody.innerHTML = "";

  if (items.length === 0) {
    r.bomModalTableBody.innerHTML = '<div style="padding: 32px; color: #64748b; font-size: 13px; text-align: center;">No components found for this category filter.</div>';
    return;
  }

  items.forEach((item, idx) => {
    let bNum = item.balloon_number || item.id || (idx + 1);
    let ctype = (item.characteristic_type || "OTHER").toUpperCase();
    let spec = item.diameter || item.thread_spec || item.fit_class || "—";
    let diamOrTag = item.assigned_tag || item.cleaned_text || spec || "—";
    let bbox = item.bounding_box || item.bbox || [0, 0, 0, 0];
    let conf = Math.round((parseFloat(item.confidence) || 1) * 100);
    let confClass = conf >= 95 ? "conf-high" : "conf-med";

    let row = document.createElement("div");
    row.className = `inst-table-row bom-modal-row ${bNum === t.selectedElementId ? "selected" : ""}`;
    row.setAttribute("data-id", bNum);

    // EXACT COLUMNS MATCHING FIRST IMAGE:
    // # | Category | Diameter/Tag | Coordinates | Confidence
    row.innerHTML = `
      <div class="row-col-num">${bNum}</div>
      <div class="row-col-cat" title="${item.cleaned_text || ctype}">
        <span>${ctype}</span>
      </div>
      <div class="row-col-diam" title="${diamOrTag}">${diamOrTag}</div>
      <div class="row-col-coords">(${bbox[0]}, ${bbox[1]})</div>
      <div class="row-col-conf ${confClass}">${conf}%</div>
    `;

    // Row interaction: click to spotlight on diagram & select
    row.addEventListener("click", () => {
      document.querySelectorAll(".bom-modal-row").forEach(el => el.classList.remove("selected"));
      row.classList.add("selected");
      q(bNum, !0);
    });

    // Hover to highlight
    row.addEventListener("mouseenter", () => B(item));
    row.addEventListener("mouseleave", H);

    r.bomModalTableBody.appendChild(row);
  });
}

function exportBomModalCategoryCsv() {
  let catKey = t.activeBomCategory || "all";
  let allChars = (t.reportData && t.reportData.characteristics) || [];
  let items = allChars.filter(item => classifyBomCategory(item) === catKey);
  let csv = "Document ID,Sheet,#,Category,Diameter/Tag,Coordinates,Confidence\n";
  let docId = t.currentDocId || "BOM";
  items.forEach((item, idx) => {
    let sNum = item.page_number || item.sheet || item.sheet_number || 1;
    let bNum = item.balloon_number || item.id || (idx + 1);
    let ctype = (item.characteristic_type || "OTHER").toUpperCase();
    let spec = item.diameter || item.thread_spec || "—";
    let diamOrTag = String(item.assigned_tag || item.cleaned_text || spec || "—").replace(/"/g, '""');
    let bbox = item.bounding_box || item.bbox || [0, 0, 0, 0];
    let conf = `${Math.round((parseFloat(item.confidence) || 1) * 100)}%`;
    csv += `"${docId}",${sNum},${bNum},${ctype},"${diamOrTag}","(${bbox[0]}, ${bbox[1]})",${conf}\n`;
  });
  let blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  let url = URL.createObjectURL(blob);
  let a = document.createElement("a");
  a.href = url;
  a.download = `${t.currentDocId || "BOM"}_${catKey}_all_sheets.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

function ue() {
  // Bind the 6 BOM category cards to open popup table modal
  document.querySelectorAll(".bom-cat-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      let cat = btn.getAttribute("data-category");
      if (r.bomModalSearchInput) r.bomModalSearchInput.value = "";
      openBomCategoryModal(cat);
      let catItems = P().filter(c => classifyBomCategory(c) === cat);
      if (catItems.length > 0) {
        V(catItems, btn.querySelector(".cat-title")?.textContent || cat);
      }
    });
  });

  // Modal search
  if (r.bomModalSearchInput) {
    r.bomModalSearchInput.addEventListener("input", (e) => {
      if (t.activeBomCategory) {
        openBomCategoryModal(t.activeBomCategory, e.target.value.trim());
      }
    });
  }

  // Modal export CSV
  if (r.bomModalExportBtn) {
    r.bomModalExportBtn.addEventListener("click", exportBomModalCategoryCsv);
  }

  // Modal close button
  if (r.bomModalCloseBtn) {
    r.bomModalCloseBtn.addEventListener("click", closeBomCategoryModal);
  }

  // Modal backdrop click to close
  if (r.bomCategoryModal) {
    r.bomCategoryModal.addEventListener("click", (e) => {
      if (e.target === r.bomCategoryModal) {
        closeBomCategoryModal();
      }
    });
  }

  // Escape key to close
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && r.bomCategoryModal && !r.bomCategoryModal.classList.contains("hidden")) {
      closeBomCategoryModal();
    }
  });
}

function de() {
  r.confThresholdSlider && r.confThresholdSlider.addEventListener("input", ev => {
    t.confidenceThreshold = parseInt(ev.target.value, 10);
    r.confThresholdVal && (r.confThresholdVal.textContent = `${t.confidenceThreshold}%`);
    R();
    Y();
  });
  r.editToolRelink && r.editToolRelink.addEventListener("click", async () => {
    o("Re-running Hungarian Bipartite Matching...");
    try {
      let res = await fetch(`${e}/api/pid/association/${t.currentDocId}?page=${t.currentPage}&max_distance=350`);
      if (res.ok) {
        t.associationData = await res.json();
        X();
        z();
        Z();
        o("Auto-Link completed successfully.");
      }
    } catch {
      o("Auto-Link failed.", !0);
    }
  });
  r.editToolReOcr && r.editToolReOcr.addEventListener("click", () => {
    u(t.currentDocId, t.currentPage);
  });
  r.editToolBox && r.editToolBox.addEventListener("click", () => {
    t.layers.ocrBox = !t.layers.ocrBox;
    r.editToolBox.classList.toggle("active", t.layers.ocrBox);
    f();
    N();
    R();
  });
  r.editToolAddTag && r.editToolAddTag.addEventListener("click", () => {
    if (r.editToolAddTag.classList.toggle("active")) {
      o("Add Tag active: Click anywhere on the drawing canvas to place a tag.");
    }
  });

  r.canvasStage.addEventListener("click", ev => {
    if (t.activeModule !== "editing" || !r.editToolAddTag || !r.editToolAddTag.classList.contains("active")) return;
    let rect = r.canvasStage.getBoundingClientRect();
    let cx = Math.round((ev.clientX - rect.left - t.panX) / t.zoom);
    let cy = Math.round((ev.clientY - rect.top - t.panY) / t.zoom);
    if (cx < 0 || cx > t.imageWidth || cy < 0 || cy > t.imageHeight) return;

    let chars = t.reportData && t.reportData.characteristics ? t.reportData.characteristics : [];
    let nextNum = chars.length + 1;
    let newChar = {
      balloon_number: nextNum,
      characteristic_type: "VALVE",
      cleaned_text: `TAG-${nextNum}`,
      raw_ocr_text: `TAG-${nextNum}`,
      bounding_box: [cx - 25, cy - 15, 50, 30],
      balloon_center: { x: cx, y: Math.max(cy - 35, 10) },
      confidence: 0.99,
      page_number: t.currentPage,
      sheet: t.currentPage
    };
    chars.push(newChar);
    t.reportData.characteristics = chars;
    R();
    Y();
    q(nextNum, !1);
    r.editToolAddTag.classList.remove("active");
    o(`Added Tag-${nextNum} at (${cx}, ${cy})`);
    fetch(`${e}/api/characteristics/${t.currentDocId}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ characteristics: chars })
    });
  });

  r.inspectSaveBtn && r.inspectSaveBtn.addEventListener("click", async () => {
    let selId = t.selectedElementId;
    if (!selId || !t.reportData) return;
    let chars = t.reportData.characteristics || [];
    let item = chars.find(c => (c.balloon_number || c.id) === selId);
    if (!item) return;

    item.cleaned_text = r.inspectTagId.value;
    item.characteristic_type = r.inspectCategory.value.toUpperCase();
    item.diameter = r.inspectDiameter.value;

    let nx = parseInt(r.inspectCoordX.value, 10);
    let ny = parseInt(r.inspectCoordY.value, 10);
    if (item.bounding_box && !isNaN(nx) && !isNaN(ny)) {
      item.bounding_box[0] = nx;
      item.bounding_box[1] = ny;
    }

    let mValStr = r.inspectMeasuredVal ? r.inspectMeasuredVal.value.trim() : "";
    let mVal = mValStr === "" ? null : parseFloat(mValStr);
    let statusVal = r.inspectStatus ? r.inspectStatus.value : "UNMEASURED";
    item.measured_value = mVal;
    item.status = statusVal;

    try {
      await fetch(`${e}/api/characteristics/${t.currentDocId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ characteristics: chars })
      });
      if (mVal !== null || statusVal !== "UNMEASURED") {
        await fetch(`${e}/api/measurements/${t.currentDocId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ measurements: [{ balloon_number: selId, measured_value: mVal, status: statusVal }] })
        });
      }
      R();
      Y();
      Z();
      o(`Updated element: ${item.cleaned_text} [${statusVal}]`);
    } catch {
      o("Failed to save changes to backend.", !0);
    }
  });

  r.inspectDeleteBtn && r.inspectDeleteBtn.addEventListener("click", async () => {
    let selId = t.selectedElementId;
    if (!selId || !t.reportData) return;
    let chars = t.reportData.characteristics || [];
    let idx = chars.findIndex(c => (c.balloon_number || c.id) === selId);
    if (idx > -1) {
      chars.splice(idx, 1);
      t.reportData.characteristics = chars;
      try {
        await fetch(`${e}/api/characteristics/${t.currentDocId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ characteristics: chars })
        });
        R();
        Y();
        Z();
        H();
        o("Annotation deleted.");
      } catch {
        o("Failed to delete annotation.", !0);
      }
    }
  });
}

let scanningTimerInterval = null;
let scanningStartTime = null;
let currentProcessAbortController = null;
let currentPollInterval = null;
let currentStepTimers = [];

function startScanningTimer() {
  if (scanningTimerInterval) clearInterval(scanningTimerInterval);
  scanningStartTime = Date.now();
  if (r.scanningElapsedTime) r.scanningElapsedTime.textContent = "00 : 00";
  scanningTimerInterval = setInterval(() => {
    if (!scanningStartTime) return;
    let elapsedSec = Math.floor((Date.now() - scanningStartTime) / 1000);
    let mm = String(Math.floor(elapsedSec / 60)).padStart(2, "0");
    let ss = String(elapsedSec % 60).padStart(2, "0");
    if (r.scanningElapsedTime) r.scanningElapsedTime.textContent = `${mm} : ${ss}`;
  }, 1000);
}

function stopScanningTimer() {
  if (scanningTimerInterval) {
    clearInterval(scanningTimerInterval);
    scanningTimerInterval = null;
  }
}

function resetScanningSteps() {
  document.querySelectorAll(".scanning-step-item").forEach(item => {
    item.classList.remove("active", "completed");
  });
}

function setStepState(stepNumber, state) {
  let item = document.querySelector(`.scanning-step-item[data-step="${stepNumber}"]`);
  if (!item) return;
  if (state === "completed") {
    item.classList.remove("active");
    item.classList.add("completed");
  } else if (state === "active") {
    item.classList.remove("completed");
    item.classList.add("active");
  } else {
    item.classList.remove("active", "completed");
  }
}

function extractDocMeta(filename) {
  let base = (filename || "").replace(/\.[^/.]+$/, "");
  let m = base.match(/(?:[_-]|\b)(?:rev(?:ision)?\.?|r)\s*([0-9a-zA-Z._-]+)$/i);
  let rev = m ? `REV_${m[1].replace(/^[._-]+/, "").padStart(2, "0")}` : "REV_01";
  let docId = m ? base.slice(0, m.index).replace(/[_-]+$/, "") : base;
  return { docId: docId || "123_Sunmark_PDF_1", revision: rev };
}

function fe() {
  r.importModalCloseBtn && r.importModalCloseBtn.addEventListener("click", Q);
  r.importModalOverlay && r.importModalOverlay.addEventListener("click", ev => {
    ev.target === r.importModalOverlay && Q();
  });
  r.importSelectAllBtn && r.importSelectAllBtn.addEventListener("click", () => {
    let total = Math.max(t.importTotalPages || t.totalPages || 1, 1);
    if (t.selectedPages.size === total && total > 0) {
      t.selectedPages.clear();
      r.importSelectAllBtn.textContent = "Select All Pages";
      r.importSelectAllBtn.classList.remove("active");
    } else {
      t.selectedPages.clear();
      for (let i = 1; i <= total; i++) t.selectedPages.add(i);
      r.importSelectAllBtn.textContent = "Deselect All";
      r.importSelectAllBtn.classList.add("active");
    }
    r.selectedPagesCount && (r.selectedPagesCount.textContent = t.selectedPages.size);
    $();
  });

  r.importFinishBtn && r.importFinishBtn.addEventListener("click", async () => {
    if (t.selectedPages.size === 0) {
      o("Please select at least 1 page to process.", !0);
      return;
    }
    let docId = t.importDocId || t.currentDocId || "Mam's_PID";
    let sortedPages = Array.from(t.selectedPages).sort((a, b) => a - b);
    let pagesStr = sortedPages.join(",");
    let useYolo = !r.importYoloToggle || r.importYoloToggle.checked;
    let customDocId = r.importDocIdInput ? r.importDocIdInput.value.trim() : "";
    let revisionNum = r.importRevisionInput ? r.importRevisionInput.value.trim() : "";

    t.isProcessing = true;
    currentProcessAbortController = new AbortController();

    r.importFinishBtn.disabled = !0;
    r.importFinishBtn.textContent = "Processing...";
    o(`Running AI pipeline on pages [${pagesStr}] for ${customDocId || docId}...`);

    startScanningTimer();
    resetScanningSteps();
    setStepState(1, "active");

    // Clear any previous step timers
    currentStepTimers.forEach(id => clearTimeout(id));
    currentStepTimers = [
      setTimeout(() => {
        setStepState(1, "completed");
        setStepState(2, "active");
      }, 1200),
      setTimeout(() => {
        setStepState(2, "completed");
        setStepState(3, "active");
      }, 2800),
      setTimeout(() => {
        setStepState(3, "completed");
        setStepState(4, "active");
      }, 4500),
      setTimeout(() => {
        setStepState(4, "completed");
        setStepState(5, "active");
      }, 6200)
    ];

    if (currentPollInterval) clearInterval(currentPollInterval);
    currentPollInterval = setInterval(async () => {
      try {
        let stRes = await fetch(`${e}/api/process/status`);
        if (stRes.ok) {
          let st = await stRes.json();
          if (st && st.is_processing && st.status) {
            r.importFinishBtn.textContent = st.status;
            if (st.current_page && r.scanningPageText) {
              r.scanningPageText.textContent = `Page ${st.current_page}`;
            }
          }
        }
      } catch (_) {}
    }, 1000);

    try {
      let queryParams = `pages=${encodeURIComponent(pagesStr)}&use_yolo=${useYolo}`;
      if (customDocId) queryParams += `&custom_doc_id=${encodeURIComponent(customDocId)}`;
      if (revisionNum) queryParams += `&revision=${encodeURIComponent(revisionNum)}`;

      let pRes = await fetch(`${e}/api/process/${docId}?${queryParams}`, {
        method: "POST",
        signal: currentProcessAbortController ? currentProcessAbortController.signal : undefined
      });

      if (currentPollInterval) {
        clearInterval(currentPollInterval);
        currentPollInterval = null;
      }
      currentStepTimers.forEach(id => clearTimeout(id));
      currentStepTimers = [];

      // Complete all steps with checkmarks
      for (let s = 1; s <= 5; s++) setStepState(s, "completed");

      if (pRes.ok) {
        o(`AI Processing complete for ${customDocId || docId}! Loading drawing...`);
        setTimeout(async () => {
          stopScanningTimer();
          t.isProcessing = false;
          Q();
          t.currentDocId = docId;
          t.currentDocName = t.importDocName || `${docId}.pdf`;
          r.currentDocName && (r.currentDocName.textContent = t.currentDocName);
          await c(docId);
          await u(docId, sortedPages[0] || 1);
        }, 800);
      } else {
        stopScanningTimer();
        let errData = await pRes.json().catch(() => ({}));
        if (pRes.status === 499 || (errData && errData.status === "cancelled")) {
          o("Processing cancelled by user.");
        } else {
          o(`Processing failed: ${errData.detail || pRes.statusText}`, !0);
        }
      }
    } catch (err) {
      if (currentPollInterval) {
        clearInterval(currentPollInterval);
        currentPollInterval = null;
      }
      currentStepTimers.forEach(id => clearTimeout(id));
      currentStepTimers = [];
      stopScanningTimer();
      if (err.name === "AbortError") {
        console.log("[Import] Processing request was aborted by user close.");
      } else {
        o("Processing error: " + err.message, !0);
      }
    } finally {
      if (currentPollInterval) {
        clearInterval(currentPollInterval);
        currentPollInterval = null;
      }
      currentStepTimers.forEach(id => clearTimeout(id));
      currentStepTimers = [];
      t.isProcessing = false;
      currentProcessAbortController = null;
      if (r.importFinishBtn) {
        r.importFinishBtn.disabled = !1;
        r.importFinishBtn.textContent = "Finish";
      }
    }
  });

  r.customFileInput && r.customFileInput.addEventListener("change", ev => {
    let file = ev.target.files && ev.target.files[0];
    if (file) {
      me(file);
      r.customFileInput.value = "";
    }
  });

  r.importUploadDropzone && (
    r.importUploadDropzone.addEventListener("dragover", ev => {
      ev.preventDefault();
      r.importUploadDropzone.style.borderColor = "var(--color-blue-primary)";
    }),
    r.importUploadDropzone.addEventListener("dragleave", () => {
      r.importUploadDropzone.style.borderColor = "#a3a3a3";
    }),
    r.importUploadDropzone.addEventListener("drop", ev => {
      ev.preventDefault();
      r.importUploadDropzone.style.borderColor = "#a3a3a3";
      ev.dataTransfer.files && ev.dataTransfer.files[0] && me(ev.dataTransfer.files[0]);
    })
  );
}

async function pe(targetDoc = null) {
  if (!r.importModalOverlay) return;
  r.importModalOverlay.classList.remove("hidden");
  let docId = targetDoc || t.importDocId || t.currentDocId || "Mam's_PID";
  t.importDocId = docId;
  try {
    let res = await fetch(`${e}/api/import/inspect/${docId}`);
    if (res.ok) {
      let data = await res.json();
      t.importDocName = data.filename || `${docId}.pdf`;
      t.importTotalPages = data.total_pages || 1;
    }
  } catch {
    t.importDocName = (t.importDocId === t.currentDocId ? t.currentDocName : `${docId}.pdf`) || `${docId}.pdf`;
    t.importTotalPages = (t.importDocId === t.currentDocId ? t.totalPages : 1) || 1;
  }
  r.modalDocName && (r.modalDocName.textContent = t.importDocName || `${docId}.pdf`);

  let meta = extractDocMeta(t.importDocName || docId);
  if (r.importDocIdInput) r.importDocIdInput.value = meta.docId;
  if (r.importRevisionInput) r.importRevisionInput.value = meta.revision;

  t.selectedPages = new Set();
  for (let i = 1; i <= Math.max(t.importTotalPages, 1); i++) t.selectedPages.add(i);
  if (r.scanningPageText) r.scanningPageText.textContent = "Page 1";
  resetScanningSteps();
  setStepState(1, "completed");
  setStepState(2, "completed");
  $();
}

function Q() {
  if (t.isProcessing) {
    console.log("[Import] Close requested while processing. Aborting pipeline...");
    if (currentProcessAbortController) {
      try {
        currentProcessAbortController.abort();
      } catch (_) {}
      currentProcessAbortController = null;
    }
    if (currentPollInterval) {
      clearInterval(currentPollInterval);
      currentPollInterval = null;
    }
    currentStepTimers.forEach(id => clearTimeout(id));
    currentStepTimers = [];

    // Notify backend to immediately halt all inference/page processing
    fetch(`${e}/api/process/cancel`, { method: "POST" }).catch(() => {});

    t.isProcessing = false;
    if (r.importFinishBtn) {
      r.importFinishBtn.disabled = false;
      r.importFinishBtn.textContent = "Finish";
    }
    stopScanningTimer();
    resetScanningSteps();
    o("Processing cancelled by user.");
  }
  stopScanningTimer();
  r.importModalOverlay && r.importModalOverlay.classList.add("hidden");
}

function $() {
  if (!r.thumbnailsGrid) return;
  r.thumbnailsGrid.innerHTML = "";
  let docId = t.importDocId || t.currentDocId || "Mam's_PID";
  let total = Math.max(t.importTotalPages || t.totalPages || 1, 1);

  if (r.importSelectAllBtn) {
    let allSelected = t.selectedPages.size === total && total > 0;
    r.importSelectAllBtn.textContent = allSelected ? "Deselect All" : "Select All Pages";
    r.importSelectAllBtn.classList.toggle("active", allSelected);
  }

  for (let p = 1; p <= total; p++) {
    let card = document.createElement("div");
    let isSelected = t.selectedPages.has(p);
    card.className = `import-page-card ${isSelected ? "selected" : ""}`;
    card.setAttribute("data-page", p);
    let thumbUrl = `${e}/api/thumbnail/${docId}/${p}`;
    let fallbackThumb = p <= 8 ? `assets/page_thumb_${p}.png` : "assets/minimap_sheet.png";
    card.innerHTML = `
      <div class="thumb-preview-box">
        <img src="${thumbUrl}" alt="Page ${p} thumbnail" class="thumb-image" onerror="this.onerror=null; this.src='${fallbackThumb}';" />
        <div class="thumb-scanner-beam"></div>
        <div class="thumb-checkbox-overlay">
          <img src="${isSelected ? "assets/import_popup/Checked tick mark.svg" : "assets/import_popup/Unchecked tick mark.svg"}" alt="" />
        </div>
      </div>
      <span class="page-num-label">Page ${p}</span>
    `;
    card.addEventListener("click", () => {
      if (t.selectedPages.has(p)) {
        t.selectedPages.delete(p);
      } else {
        t.selectedPages.add(p);
        if (r.scanningPageText) r.scanningPageText.textContent = `Page ${p}`;
      }
      r.selectedPagesCount && (r.selectedPagesCount.textContent = t.selectedPages.size);
      $();
    });
    r.thumbnailsGrid.appendChild(card);
  }
  r.selectedPagesCount && (r.selectedPagesCount.textContent = t.selectedPages.size);
}

async function me(file) {
  if (!file) return;
  o(`Inspecting ${file.name}...`);
  let cleanId = file.name.replace(/\.[^/.]+$/, "").replace(/\s+/g, "_");
  t.importDocId = cleanId;
  t.importDocName = file.name;
  r.modalDocName && (r.modalDocName.textContent = file.name);

  let meta = extractDocMeta(file.name);
  if (r.importDocIdInput) r.importDocIdInput.value = meta.docId;
  if (r.importRevisionInput) r.importRevisionInput.value = meta.revision;

  let fd = new FormData();
  fd.append("file", file);
  try {
    let res = await fetch(`${e}/api/import/inspect`, { method: "POST", body: fd });
    if (!res.ok) throw Error("File inspection failed");
    let data = await res.json();
    t.importDocId = data.doc_id;
    t.importDocName = data.filename;
    t.importTotalPages = data.total_pages || 1;
    r.modalDocName && (r.modalDocName.textContent = data.filename);

    meta = extractDocMeta(data.filename);
    if (r.importDocIdInput) r.importDocIdInput.value = meta.docId;
    if (r.importRevisionInput) r.importRevisionInput.value = meta.revision;

    t.selectedPages = new Set();
    for (let i = 1; i <= t.importTotalPages; i++) t.selectedPages.add(i);
    if (r.scanningPageText) r.scanningPageText.textContent = "Page 1";
    resetScanningSteps();
    setStepState(1, "completed");
    setStepState(2, "completed");
    $();
    o(`Loaded ${data.filename} (${data.total_pages} page${data.total_pages > 1 ? "s" : ""}). Select pages to process.`);
  } catch (err) {
    console.error("Inspect error:", err);
    o(`Could not inspect file: ${err.message}`, !0);
    r.modalDocName && (r.modalDocName.textContent = file.name);
    t.importTotalPages = 1;
    t.selectedPages = new Set([1]);
    $();
  }
}

if (document.readyState === "loading") {
  window.addEventListener("DOMContentLoaded", a);
} else {
  a();
}
'''

with open("frontend/assets/index-BjpYy6M3.js", "w", encoding="utf-8") as f:
    f.write(js_code)
print("Successfully generated frontend/assets/index-BjpYy6M3.js! Size:", len(js_code))
