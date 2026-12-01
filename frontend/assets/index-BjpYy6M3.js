(function () {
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
var e = window.location.protocol.startsWith("http") ? "" : "http://127.0.0.1:7500";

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
    notes: !0
  },
  subTypeFilter: {
    valve: "all",
    motor: "all",
    instrument: "all",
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
    navExportBtn: document.getElementById("module-opt-export") || document.getElementById("nav-export-btn"),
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
    exportCsvOpt: document.getElementById("export-csv-opt"),
    exportZipOpt: document.getElementById("export-zip-opt"),
    exportInstCsvOpt: document.getElementById("export-inst-csv-opt"),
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
    bomCountNotes: document.getElementById("bom-count-notes"),
    bomCountYoloValve: document.getElementById("bom-count-yolo-valve"),
    bomCountYoloMotor: document.getElementById("bom-count-yolo-motor"),
    bomCountYoloInstrument: document.getElementById("bom-count-yolo-instrument"),
    bomCountOcrValve: document.getElementById("bom-count-ocr-valve"),
    bomCountOcrInstrument: document.getElementById("bom-count-ocr-instrument"),
    bomCountOcrLine: document.getElementById("bom-count-ocr-line"),
    bomCountOcrNotes: document.getElementById("bom-count-ocr-notes"),
    bomCountFusedAll: document.getElementById("bom-count-fused-all"),
    bomSectionYolo: document.getElementById("bom-section-yolo"),
    bomSectionOcr: document.getElementById("bom-section-ocr"),
    bomSectionFused: document.getElementById("bom-section-fused"),
    bomSectionMissing: document.getElementById("bom-section-missing"),
    bomCatMissingAll: document.getElementById("bom-cat-missing-all"),
    bomCountMissingAll: document.getElementById("bom-count-missing-all"),
    bomMissingElementsContainer: document.getElementById("bom-missing-elements-container"),
    bomMissingItemsList: document.getElementById("bom-missing-items-list"),
    bomMissingListCount: document.getElementById("bom-missing-list-count"),
    bomFusedMiniCount: document.getElementById("bom-fused-mini-count"),
    bomMissingMiniCount: document.getElementById("bom-missing-mini-count"),
    bomFusedMissingExportCsvBtn: document.getElementById("bom-fused-missing-export-csv-btn"),
    bomMissingViewModalBtn: document.getElementById("bom-missing-view-modal-btn"),
    bomUnmappedText: document.getElementById("bom-unmapped-text"),
    modalTabAll: document.getElementById("modal-tab-all"),
    modalTabYolo: document.getElementById("modal-tab-yolo"),
    modalTabOcr: document.getElementById("modal-tab-ocr"),
    modalTabFused: document.getElementById("modal-tab-fused"),
    modalTabMissing: document.getElementById("modal-tab-missing"),
    modalTabFusedMissing: document.getElementById("modal-tab-fused-missing"),
    modalBadgeAll: document.getElementById("modal-badge-all"),
    modalBadgeYolo: document.getElementById("modal-badge-yolo"),
    modalBadgeOcr: document.getElementById("modal-badge-ocr"),
    modalBadgeFused: document.getElementById("modal-badge-fused"),
    modalBadgeMissing: document.getElementById("modal-badge-missing"),
    modalBadgeFusedMissing: document.getElementById("modal-badge-fused-missing"),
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
    importDocIdStatus: document.getElementById("import-doc-id-status"),
    importDocIdSuggestions: document.getElementById("import-doc-id-suggestions"),
    importRevisionInput: document.getElementById("import-revision-input"),
    importRevStatus: document.getElementById("import-rev-status"),
    importRevSuggestions: document.getElementById("import-rev-suggestions"),
    importOriginatorInput: document.getElementById("import-originator-input"),
    importReviewerInput: document.getElementById("import-reviewer-input"),
    importManagerInput: document.getElementById("import-manager-input"),
    importDatasheetInput: document.getElementById("import-datasheet-input"),
    importDatasheetDropzone: document.getElementById("import-datasheet-dropzone"),
    importDatasheetLabel: document.getElementById("import-datasheet-label"),
    importChecklistInput: document.getElementById("import-checklist-input"),
    importChecklistDropzone: document.getElementById("import-checklist-dropzone"),
    importChecklistLabel: document.getElementById("import-checklist-label"),
    importChooseExistingBtn: document.getElementById("import-choose-existing-btn"),
    importScanningSidePanel: document.getElementById("import-scanning-side-panel"),
    scanningPageText: document.getElementById("scanning-page-text"),
    scanningElapsedTime: document.getElementById("scanning-elapsed-time"),
    toastContainer: document.getElementById("toast-container")
  };
}

async function a() {
  let params = new URLSearchParams(window.location.search);
  let initDoc = params.get("doc");
  let initPage = parseInt(params.get("page") || 1, 10);
  let initMod = params.get("module") || "instrumentation";
  let openCat = params.get("open");

  i(), m(), _(), E(), le(), se(initMod, true), ce(), ue(), de(), fe(), initDocIdMongoSuggestions(), initRevisionMongoSuggestions(), await s(), await c(initDoc), setInterval(s, 15000);
  try {
    if (initPage > 1 && t.currentDocId) {
      await u(t.currentDocId, initPage);
    }
    if (initMod) se(initMod, true);
    if (openCat) {
      setTimeout(() => {
        openBomCategoryModal(openCat, "", params.get("stream") || "auto");
      }, 100);
    }
  } catch(e) {}
  window.t = t;
  window.P = P;
  window.openImportModal = pe;
  window.classifyBomSubCategory = classifyBomSubCategory;
  window.classifyBomCategory = classifyBomCategory;
  window.openBomCategoryModal = openBomCategoryModal;
  window.exportBomModalCategoryCsv = exportBomModalCategoryCsv;
  window.exportFusedAndMissingCsv = exportFusedAndMissingCsv;
  window.generateFusedAndMissingCsv = generateFusedAndMissingCsv;
  window.renderFusedAndMissingList = renderFusedAndMissingList;
  window.fetchDocumentsList = c;
  window.loadDocument = u;
  window.fitCanvasToView = b;
  window.triggerMainAppInit = triggerMainAppInit;
  window.updateRevisionStatus = updateRevisionStatus;
  window.renderRevisionSuggestions = renderRevisionSuggestions;
  window.fetchMongoRevisionSuggestions = fetchMongoRevisionSuggestions;
  window.Z = Z;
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
    let role = document.body.getAttribute("data-role") || (sessionStorage.getItem("optimes_user_role") || "").toLowerCase();
    let url = `${e}/api/documents`;
    if (role) url += `?role=${encodeURIComponent(role)}`;
    let res = await fetch(url);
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
      if (t.documents.length === 0) {
        t.currentDocId = null;
        t.currentDocName = "No Accessible Drawings";
        t.reportData = null;
        o(`No P&ID drawings currently accessible for role: ${role || "User"}.`, !0);
        if (r.currentDocName) r.currentDocName.textContent = "No Accessible Drawings";
        if (typeof window.updateWorkflowButtonForStage === "function") {
          window.updateWorkflowButtonForStage("draft");
        }
      }
    }
  } catch (err) {
    console.error("fetchDocumentsList error:", err);
    o("Could not retrieve documents from backend.", !0);
  }
}

function l(searchFilter = "") {
  if (!r.docMenuList) return;
  r.docMenuList.innerHTML = "";
  let query = (searchFilter || "").trim().toLowerCase();
  let filtered = t.documents.filter(doc => {
    if (!query) return true;
    let name = (doc.filename || doc.id || "").toLowerCase();
    let id = (doc.id || "").toLowerCase();
    return name.includes(query) || id.includes(query);
  });

  if (filtered.length === 0) {
    let emptyDiv = document.createElement("div");
    emptyDiv.style.cssText = "padding: 16px 8px; font-size: 12px; color: #94a3b8; text-align: center;";
    emptyDiv.textContent = "No matching P&ID files found";
    r.docMenuList.appendChild(emptyDiv);
    return;
  }

  filtered.forEach(doc => {
    let btn = document.createElement("button");
    btn.className = `doc-opt ${doc.id === t.currentDocId ? "active" : ""}`;
    btn.setAttribute("data-id", doc.id);
    let pagesText = doc.total_pages ? `${doc.total_pages} Pages` : "1 Page";
    let stageBadge = "";
    if (doc.workflow_stage === "approved" || doc.approved) {
      stageBadge = "Approved ✅";
    } else if (doc.workflow_stage === "submitted_to_manager") {
      stageBadge = "Submitted to Manager";
    } else if (doc.workflow_stage === "submitted_to_reviewer") {
      stageBadge = "Submitted to Reviewer";
    } else if (doc.workflow_stage === "draft") {
      stageBadge = "Draft";
    } else {
      stageBadge = doc.report_available === false ? "Images Available" : (doc.processed ? "Processed" : "Raw");
    }
    btn.innerHTML = `
      <span class="doc-opt-name">${doc.filename || doc.id}</span>
      <span class="doc-opt-badge">${pagesText} (${stageBadge})</span>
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
    let role = document.body.getAttribute("data-role") || (sessionStorage.getItem("optimes_user_role") || "").toLowerCase();
    let url = `${e}/api/document/${encodeURIComponent(docId)}?page=${page}`;
    if (role) url += `&role=${encodeURIComponent(role)}`;
    let res = await fetch(url);
    if (!res.ok) {
      let errData = await res.json().catch(() => ({}));
      throw Error(errData.detail || `Report not available for ${docId}`);
    }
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

    try {
      const curUser = getStoredAuthUser();
      if (curUser && curUser.role === "Manager") {
        updateManagerApprovalUI(docId);
      }
      if (typeof window.updateWorkflowButtonForStage === "function") {
        window.updateWorkflowButtonForStage(data.workflow_stage || "draft");
      }
    } catch (_) {}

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
      syncCanvasDimensions(nw, nh);
      b();
    }
  };
  r.pidBaseDiagram.src = url;
  if (r.pidBaseDiagram.complete && r.pidBaseDiagram.naturalWidth > 0) {
    let nw = r.pidBaseDiagram.naturalWidth;
    let nh = r.pidBaseDiagram.naturalHeight;
    if (t.imageWidth !== nw || t.imageHeight !== nh) {
      syncCanvasDimensions(nw, nh);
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
  // Export menu trigger is handled cleanly in se("export") and on mouseenter below
  const exportWrapper = document.getElementById("module-export-wrapper");
  if (exportWrapper) {
    exportWrapper.addEventListener("mouseenter", () => {
      r.exportMenu && r.exportMenu.classList.remove("hidden");
    });
  }
  r.exportInstCsvOpt && r.exportInstCsvOpt.addEventListener("click", () => g("inst-csv"));
  r.exportBomCsvOpt && r.exportBomCsvOpt.addEventListener("click", () => g("bom-csv"));
  r.exportPdfOpt && r.exportPdfOpt.addEventListener("click", () => g("pdf"));
  r.exportCsvOpt && r.exportCsvOpt.addEventListener("click", () => g("all-csv"));
  r.exportZipOpt && r.exportZipOpt.addEventListener("click", () => g("all-zip"));
    r.docSelectorBtn && r.docSelectorBtn.addEventListener("click", ev => {
    ev.stopPropagation();
    let willShow = r.docMenu.classList.contains("hidden");
    r.docMenu.classList.toggle("hidden");
    r.exportMenu.classList.add("hidden");
    r.changeViewMenu.classList.add("hidden");
    r.moduleDropdownMenu.classList.add("hidden");
    if (willShow) {
      let sInp = document.getElementById("doc-menu-search-input");
      if (sInp) {
        sInp.value = "";
        l("");
        setTimeout(() => sInp.focus(), 60);
      }
    }
  });

  let docSearchInp = document.getElementById("doc-menu-search-input");
  if (docSearchInp) {
    docSearchInp.addEventListener("click", ev => ev.stopPropagation());
    docSearchInp.addEventListener("keydown", ev => ev.stopPropagation());
    docSearchInp.addEventListener("input", ev => {
      l(ev.target.value);
    });
  }
  r.navImportBtn && r.navImportBtn.addEventListener("click", () => pe());
  r.globalSearchInput && r.globalSearchInput.addEventListener("input", () => h(r.globalSearchInput.value.trim()));
  r.clearSearchBtn && r.clearSearchBtn.addEventListener("click", () => {
    r.globalSearchInput.value = "";
    h("");
  });
  window.addEventListener("click", ev => {
    if (ev.target.closest("#export-menu") || ev.target.closest("#module-export-wrapper")) return;
    if (ev.target.closest("#doc-menu") || ev.target.closest("#doc-selector-btn")) return;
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
    r.searchMatchCount && (r.searchMatchCount.textContent = count === 1 ? "1 match found" : `${count} matches found`, r.searchMatchCount.classList.remove("hidden"));
  } else {
    r.clearSearchBtn && r.clearSearchBtn.classList.add("hidden");
    r.searchMatchCount && (r.searchMatchCount.textContent = "0 matches found", r.searchMatchCount.classList.remove("hidden"));
  }
  R();
  Y();
}

function g(format) {
  r.exportMenu && r.exportMenu.classList.add("hidden");
  r.moduleDropdownMenu && r.moduleDropdownMenu.classList.add("hidden");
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
    o("Exporting complete master package (all CSV files in ZIP)...");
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
  let page = parseInt(t.currentPage || 1, 10);
  return chars.filter(e => parseInt(e.page_number || e.sheet || 1, 10) === page);
}

function F() {
  let list = P();
  let query = t.searchQuery;
  return list.filter(item => {
    let displayCat = resolveDisplayCategory(item);
    let ctype = displayCat.toLowerCase();
    let text = (item.cleaned_text || item.assigned_tag || item.raw_ocr_text || "").toLowerCase();
    let bNum = String(item.balloon_number);
    if (query) {
      if (!text.includes(query) && !ctype.includes(query) && !bNum.includes(query)) return !1;
    }
    let bomCat = classifyBomCategory(item);
    if (!t.categoryFilters[bomCat]) return !1;

    // Sub-type filtering per category based on P&ID Standards:
    if (bomCat === "valve" && t.subTypeFilter.valve !== "all") {
      let fv = t.subTypeFilter.valve;
      if (fv === "control" && !ctype.includes("control") && !/\b(cv|pcv|lcv|fcv|tcv|pv|lv|fv|tv|pdv|hcv)\b/.test(text)) return !1;
      if (fv === "ball" && !ctype.includes("ball") && !/\b(bv|bav)\b/.test(text)) return !1;
      if (fv === "gate" && !ctype.includes("gate") && !/\b(gv|gav)\b/.test(text)) return !1;
      if (fv === "globe" && !ctype.includes("globe") && !/\b(glv)\b/.test(text)) return !1;
      if (fv === "butterfly" && !ctype.includes("butterfly") && !/\b(bfv)\b/.test(text)) return !1;
      if (fv === "check" && !ctype.includes("check") && !/\b(nrv|ckv|scv)\b/.test(text)) return !1;
      if (fv === "safety" && !ctype.includes("safety") && !/\b(psv|prv|sdv|esv|bdv|mov|sov)\b/.test(text)) return !1;
    }

    if (bomCat === "motor" && t.subTypeFilter.motor !== "all") {
      let fm = t.subTypeFilter.motor;
      if (fm === "pump" && !ctype.includes("pump") && !/\b(p|pmp)\b/.test(text)) return !1;
      if (fm === "tank" && !ctype.includes("tank") && !ctype.includes("vessel") && !/\b(tk|t|v|d)\b/.test(text)) return !1;
      if (fm === "compressor" && !ctype.includes("compressor") && !ctype.includes("blower") && !/\b(c|cmp|k|blw|fn)\b/.test(text)) return !1;
      if (fm === "exchanger" && !ctype.includes("exchanger") && !/\b(hex|e|rbl)\b/.test(text)) return !1;
      if (fm === "drive" && !ctype.includes("motor") && !/\b(m|mot|drv|mt)\b/.test(text)) return !1;
    }

    if (bomCat === "instrument" && t.subTypeFilter.instrument !== "all") {
      let fi = t.subTypeFilter.instrument;
      if (fi === "pressure" && !/\b(pt|pi|pit|pg|pc|pic|psh|psl|pshh|psll|pdt|pdit)\b/.test(text) && !ctype.includes("pressure")) return !1;
      if (fi === "flow" && !/\b(ft|fi|fit|fe|fc|fic|fq|fqi|fsh|fsl)\b/.test(text) && !ctype.includes("flow")) return !1;
      if (fi === "level" && !/\b(lt|li|lit|lg|lc|lic|lsh|lsl|lshh|lsll)\b/.test(text) && !ctype.includes("level")) return !1;
      if (fi === "temperature" && !/\b(tt|ti|tit|te|tw|tg|tc|tic|tsh|tsl|tshh)\b/.test(text) && !ctype.includes("temp")) return !1;
      if (fi === "analytical" && !/\b(at|ait|ai|zt|zsc|zso|st|vt)\b/.test(text) && !ctype.includes("analy")) return !1;
    }

    if (bomCat === "notes" && t.subTypeFilter.notes !== "all") {
      let fn = t.subTypeFilter.notes;
      if (fn === "revisions" && !/\b(rev|r\d+)\b/.test(text)) return !1;
      if (fn === "spec-breaks" && !text.includes("spec") && !text.includes("break") && !text.includes("limit")) return !1;
      if (fn === "labels" && (text.includes("rev") || text.includes("spec"))) return !1;
    }

    return !0;
  });
}

function ee() {
  let list = P();
  let valves = 0, motors = 0, insts = 0, notes = 0;
  list.forEach(item => {
    let cat = classifyBomCategory(item);
    if (cat === "valve") valves++;
    else if (cat === "motor") motors++;
    else if (cat === "instrument") insts++;
    else notes++;
  });
  r.countValve && (r.countValve.textContent = valves);
  r.countMotor && (r.countMotor.textContent = motors);
  r.countInstrument && (r.countInstrument.textContent = insts);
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

  let resolvedCat = resolveDisplayCategory(item);
  item.characteristic_type = resolvedCat;

  r.inspectTagId && (r.inspectTagId.value = item.cleaned_text || item.assigned_tag || item.raw_ocr_text || `Item #${itemNum}`);
  r.inspectCategory && (r.inspectCategory.value = J(resolvedCat));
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
    editing: "Editing",
    validation: "Validation Report"
  };
  if (mod === "validation") {
    r.moduleDropdownMenu && r.moduleDropdownMenu.classList.add("hidden");
    if (typeof window.openValidationReportPage === "function") {
      window.openValidationReportPage();
    }
    return;
  }
  if (mod === "export") {
    if (r.exportMenu) {
      r.exportMenu.classList.toggle("hidden");
      r.moduleDropdownMenu && r.moduleDropdownMenu.classList.remove("hidden");
    }
    return;
  }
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
  if (mod === "bom") {
    Z();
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
    btn.addEventListener("click", ev => {
      ev.stopPropagation();
      se(btn.getAttribute("data-module"));
    });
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
    let displayCat = resolveDisplayCategory(item);
    item.characteristic_type = displayCat;

    let spec = item.diameter || item.thread_spec || item.fit_class || "—";
    let bbox = item.bounding_box || item.bbox || [0, 0, 0, 0];
    let conf = Math.round((parseFloat(item.confidence) || 1) * 100);
    let confClass = conf >= 95 ? "conf-high" : "conf-med";

    let row = document.createElement("div");
    row.className = `inst-table-row ${bNum === t.selectedElementId ? "selected" : ""}`;
    row.setAttribute("data-id", bNum);
    row.innerHTML = `
      <div class="row-col-num">${bNum}</div>
      <div class="row-col-cat" title="${displayCat}">
        <span>${displayCat}</span>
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
  // YOLO Categories
  "yolo-valve": { title: "🎯 YOLO Valves ( &#8904; )", stream: "yolo", symbol: "⋈", code: "VALVE" },
  "yolo-motor": { title: "🎯 YOLO Equipment / Motor ( &#9411; )", stream: "yolo", symbol: "Ⓜ", code: "MOTOR" },
  "yolo-instrument": { title: "🎯 YOLO Instruments ( &#11041; )", stream: "yolo", symbol: "⬡", code: "INSTRUMENT" },

  // OCR Categories
  "ocr-valve": { title: "🏷️ OCR Valve Tags ( BV / PDV / NRV / DV )", stream: "ocr", symbol: "🏷️", code: "VALVE_TAG" },
  "ocr-instrument": { title: "🏷️ OCR Instrument Tags ( PI / TI / LIT )", stream: "ocr", symbol: "⬡", code: "INSTRUMENT_TAG" },
  "ocr-line": { title: "🏷️ Process Lines & Piping ( NB )", stream: "ocr", symbol: "→", code: "LINE" },
  "ocr-notes": { title: "🏷️ Notes & Text Annotations ( ABC )", stream: "ocr", symbol: "ABC", code: "NOTES" },

  // Fused Associated BOM & Missing Elements
  "fused-all": { title: "🔗 Fused Pairs &amp; ⚠️ Missing Elements", stream: "fused-missing", symbol: "🔗⚠️", code: "FUSED_AND_MISSING" },

  // Missing / Unmapped Elements
  "missing-all": { title: "⚠️ Missing Elements ( Untagged Components )", stream: "missing", symbol: "⚠️", code: "UNMAPPED" },

  // General mappings for backward compatibility
  "valve": { title: "All Valves ( YOLO Symbols & OCR Tags )", stream: "all", symbol: "⋈", code: "VALVE" },
  "motor": { title: "All Equipment & Motors", stream: "all", symbol: "Ⓜ", code: "MOTOR" },
  "instrument": { title: "All Instruments", stream: "all", symbol: "⬡", code: "INSTRUMENT" },
  "notes": { title: "All Notes & Annotations", stream: "all", symbol: "ABC", code: "NOTES" },
  "all": { title: "All Engineering Components & Tags", stream: "all", symbol: "📦", code: "ALL" }
};

function isYoloObject(item) {
  if (!item) return false;
  if (item.is_object === true || String(item.source || item.detection_source || "").toLowerCase().includes("yolo")) return true;
  let notes = String(item.notes || "");
  if (notes.includes("Object") || notes.includes("YOLO") || notes.includes("Detector")) return true;
  let raw = String(item.raw_ocr_text || "").trim().toUpperCase();
  return (["VALVE", "PUMP", "MOTOR", "INSTRUMENT", "TANK", "EQUIPMENT", "COMPONENT", "OBJECT", "HEAT_EXCHANGER", "REACTOR"].includes(raw) && !/\d/.test(raw));
}

function isProcessLineItem(item) {
  if (!item || isYoloObject(item)) return false;
  let txt = String(item.cleaned_text || item.raw_ocr_text || "").trim().toUpperCase();
  let ctype = String(item.characteristic_type || "OTHER").toUpperCase();
  if (/^\d{3,}-[A-Z]{1,6}-PID-\d{2,}(?:-[A-Z0-9]+)*$/.test(txt)) return false;
  if (/^\d+[\.\)]\s*/.test(txt)) return false; // Numbered note like 1. or 2.
  if (/^\d{1,4}\s*[\"-]?\s*[A-Z0-9]+-[A-Z0-9]+-\d{2,6}(?:-[A-Z0-9]+)*$/.test(txt)) return true;
  if (/^\d{1,4}-[A-Z]{1,4}-[A-Z0-9]{2,6}-\d{2,6}(?:-[A-Z0-9]+)*$/.test(txt)) return true;
  if (/\b(?:\d+\s*NB|\d+\s*DN|DN\s*\d+|NB\s*\d+|SCH\s*\d+)\b/.test(txt)) return true;
  if (txt.includes("NB-") || txt.includes("-NB")) return true;
  if (ctype === "LINE" || ctype === "PIPING" || ctype === "PIPE") return true;
  return false;
}

function isDrawingNoteItem(item) {
  if (!item || isYoloObject(item)) return false;
  if (isProcessLineItem(item)) return false;
  let txt = String(item.cleaned_text || item.raw_ocr_text || "").trim();
  let upper = txt.toUpperCase();
  
  if (/^\d+[\.\)]\s*/.test(txt)) return true;
  if (/^(?:NOTE|NOTES|REF|REV|DWG|DETAIL|SECTION|GENERAL|INTERLOCK)\b/.test(upper)) return true;
  if (/-(?:PE|DG|P9|DWG|DRW|PROJ|REV)-/.test(upper) || upper.length > 18) return true;
  
  const noteKeywords = [
    "LOCKED", "AIR", "HEADER", "BY CLIENT", "AT REACTOR", "FROM NEAR", "TO REACTOR",
    "TOREACTOR", "CLIENT", "EXISTING", "LOW LOW LEVEL", "HIGH LEVEL", "CLOSE", "OPEN",
    "REVISED", "PER CLIENT", "COMMENTS", "DRAWN", "CHECKED", "APPROVED", "DRAWING NO",
    "STAHL", "LIMITED", "PRIVATE", "PROU INDIA", "WEBSITE", "E-MAIL", "TEL:", "ENGINEERING",
    "THIS DOCUMENT", "PROPERTY OF", "UTILIZATION", "PRIOR CONSENT", "VACUUM", "INLET",
    "GENERAL NOTES", "CONNECT", "REFERENCE", "HOLD", "SERVICE", "PRESSURE 15 NB", "SUPPLY"
  ];
  for (let kw of noteKeywords) {
    if (upper.includes(kw)) return true;
  }
  let words = txt.split(/\s+/).filter(Boolean);
  if (words.length >= 3) return true;
  if (txt.includes("&") || txt.includes(";")) return true;
  return false;
}

function isMotorOrEquipmentTag(txt) {
  let u = String(txt || "").trim().toUpperCase();
  if (/^M[\s\-]+\d+/.test(u)) return true; // Electric motor driver e.g. M 2316, M 049
  if (/^B[\s\-]+\d+/.test(u)) return true; // Boiler / blower e.g. B 356, B 309
  if (/^(?:TK|TANK|PMP|PUMP|HEX|REACT|VESSEL)[\s\-]*\d+/.test(u)) return true;
  return false;
}

function isValveTagItem(item) {
  if (!item || isYoloObject(item)) return false;
  if (isProcessLineItem(item)) return false;
  if (isDrawingNoteItem(item)) return false;
  let txt = String(item.cleaned_text || item.raw_ocr_text || "").trim().toUpperCase();
  if (isMotorOrEquipmentTag(txt)) return false;
  if (isInstrumentTagItem(item)) return false;
  let ctype = String(item.characteristic_type || "OTHER").toUpperCase();
  const valveCodes = "3WV|4WV|AGV|BAV|BDV|BFV|BV|CKV|CV|DBV|DV|ESV|FCV|FV|GAV|GLV|GOV|GV|GTV|HCV|HV|KGV|LCV|LV|MOV|NRV|NV|PCV|PDCV|PDV|PIN|PLV|PRV|PSE|PSV|PV|PVRV|RD|ROV|SCV|SDV|SOV|TCV|TSV|TV|VC|VRV|XV";
  if (new RegExp(`^(?:[A-Z0-9]+-)?(?:${valveCodes})[\\s\\-_]*\\d+[A-Z0-9\\-_/]*$`).test(txt)) return true;
  if (/^(?:BV|CV|VC)\d+[\-_]?\d*$/.test(txt)) return true;
  if (/^(?:DV|NV|NRV|SOV|BFV|BAV|PSV)\d+[\-_]?[A-Z0-9]*$/.test(txt)) return true;
  if (ctype === "VALVE_TAG" && !["M", "B", "P", "T"].some(p => txt.startsWith(p + " ") || txt.startsWith(p + "-"))) return true;
  if ((ctype === "VALVE" || ctype === "VALVE_TAG") && txt.length <= 10 && !txt.includes(" ") && !["M", "B", "P", "T"].some(p => txt.startsWith(p))) return true;
  return false;
}

function isInstrumentTagItem(item) {
  if (!item || isYoloObject(item)) return false;
  if (isProcessLineItem(item)) return false;
  if (isDrawingNoteItem(item)) return false;
  let txt = String(item.cleaned_text || item.raw_ocr_text || "").trim().toUpperCase();
  if (txt.length > 20) return false;
  let ctype = String(item.characteristic_type || "OTHER").toUpperCase();
  const instCodes = "AC|AI|AIC|AIT|AT|FA|FAH|FAL|FC|FDT|FE|FI|FIC|FIT|FQ|FQI|FQIT|FR|FRC|FSH|FSL|FT|I/P|LA|LAH|LAL|LC|LDT|LG|LI|LIC|LIT|LR|LRC|LSH|LSHH|LSL|LSLL|LT|P/I|PAH|PAL|PC|PDI|PDIC|PDIT|PDT|PG|PI|PIC|PIT|PR|PRC|PSH|PSHH|PSL|PSLL|PT|SDY|SIT|ST|TA|TAH|TAL|TC|TDT|TE|TG|TI|TIC|TIT|TR|TRC|TSH|TSHH|TSL|TT|TY|USD|VIT|VSHH|VT|WIT|WT|ZI|ZIC|ZIO|ZIT|ZSC|ZSO|ZT";
  if (new RegExp(`^(?:[A-Z0-9]+-)?(?:${instCodes})[\\s\\-_]*\\d+[A-Z0-9\\-_/]*$`).test(txt)) return true;
  if (ctype === "INSTRUMENT_TAG") return true;
  return false;
}

function classifyBomStream(item) {
  if (isYoloObject(item)) return "yolo";
  return "ocr";
}

function classifyBomSubCategory(item) {
  if (isYoloObject(item)) {
    let ctype = String(item.characteristic_type || "OTHER").toUpperCase();
    let raw = String(item.raw_ocr_text || item.cleaned_text || "").toUpperCase().trim();
    if (ctype.includes("VALVE") || raw === "VALVE") return "yolo-valve";
    if (ctype.includes("MOTOR") || ctype.includes("PUMP") || ctype.includes("EQUIPMENT") || ctype.includes("TANK") || raw === "MOTOR" || raw === "EQUIPMENT" || raw === "PUMP" || raw === "TANK") return "yolo-motor";
    if (ctype.includes("INSTRUMENT") || raw === "INSTRUMENT") return "yolo-instrument";
    return "yolo-valve";
  }
  const standardsSuggestion = String(item.standards_validation?.suggested_category || "").toUpperCase();
  if (standardsSuggestion === "NOTE" || standardsSuggestion === "DRAWING_REFERENCE") return "ocr-notes";
  if (standardsSuggestion === "VALVE_TAG") return "ocr-valve";
  // OCR Stream: strict priority prevents notes or lines from appearing in valve or instrument tags
  if (isProcessLineItem(item)) return "ocr-line";
  if (isValveTagItem(item)) return "ocr-valve";
  if (isInstrumentTagItem(item)) return "ocr-instrument";
  if (isDrawingNoteItem(item)) return "ocr-notes";
  return "ocr-notes";
}

function resolveDisplayCategory(item) {
  if (!item) return "OTHER";
  let subCat = classifyBomSubCategory(item);
  let displayCat = (item.characteristic_type || "OTHER").toUpperCase();
  if (subCat === "ocr-valve") displayCat = "VALVE_TAG";
  else if (subCat === "ocr-instrument") displayCat = "INSTRUMENT_TAG";
  else if (subCat === "ocr-line") displayCat = "PROCESS_LINE";
  else if (subCat === "ocr-notes") displayCat = "NOTE";
  else if (subCat === "yolo-valve") displayCat = "VALVE";
  else if (subCat === "yolo-motor") displayCat = "EQUIPMENT";
  else if (subCat === "yolo-instrument") displayCat = "INSTRUMENT";
  return displayCat;
}

function classifyBomCategory(item) {
  let sub = classifyBomSubCategory(item);
  if (sub === "yolo-valve" || sub === "ocr-valve") return "valve";
  if (sub === "yolo-motor") return "motor";
  if (sub === "yolo-instrument" || sub === "ocr-instrument") return "instrument";
  if (sub === "ocr-line") return "line";
  return "notes";
}

function matchesBomCategory(item, catKey) {
  if (!catKey || catKey === "all") return true;
  let subCat = classifyBomSubCategory(item);
  let mainCat = classifyBomCategory(item);
  if (subCat === catKey) return true;
  if (mainCat === catKey) return true;

  if (catKey === "all-valve" || catKey === "valve") return mainCat === "valve";
  if (catKey === "yolo-valve") return subCat === "yolo-valve";
  if (catKey === "ocr-valve") return subCat === "ocr-valve";

  if (catKey === "all-motor" || catKey === "motor") return mainCat === "motor";
  if (catKey === "yolo-motor") return subCat === "yolo-motor";

  if (catKey === "all-instrument" || catKey === "instrument") return mainCat === "instrument";
  if (catKey === "yolo-instrument") return subCat === "yolo-instrument";
  if (catKey === "ocr-instrument") return subCat === "ocr-instrument";

  if (catKey === "ocr-line" || catKey === "line") return subCat === "ocr-line";
  if (catKey === "ocr-notes" || catKey === "notes") return subCat === "ocr-notes";

  return false;
}

function Z() {
  // Update BOM Category Badges matching P&ID Standards
  let pageItems = P();
  let counts = {
    "yolo-valve": 0,
    "yolo-motor": 0,
    "yolo-instrument": 0,
    "ocr-valve": 0,
    "ocr-instrument": 0,
    "ocr-line": 0,
    "ocr-notes": 0,
    "valve": 0,
    "motor": 0,
    "instrument": 0,
    "notes": 0
  };

  pageItems.forEach(item => {
    let subCat = classifyBomSubCategory(item);
    counts[subCat] = (counts[subCat] || 0) + 1;
    let mainCat = classifyBomCategory(item);
    counts[mainCat] = (counts[mainCat] || 0) + 1;
  });

  const setElText = (id, val) => {
    let el = document.getElementById(id);
    if (el) el.textContent = val;
  };

  setElText("bom-count-yolo-valve", counts["yolo-valve"]);
  setElText("bom-count-yolo-motor", counts["yolo-motor"]);
  setElText("bom-count-yolo-instrument", counts["yolo-instrument"]);

  setElText("bom-count-ocr-valve", counts["ocr-valve"]);
  setElText("bom-count-ocr-instrument", counts["ocr-instrument"]);
  setElText("bom-count-ocr-line", counts["ocr-line"]);
  setElText("bom-count-ocr-notes", counts["ocr-notes"]);

  // CRITICAL USER REQUIREMENT: Fused Pairs / Tagged Together ONLY contains VALVES!
  // Instruments, Motors, Equipment, Piping lines, and Notes are strictly excluded.
  let rawAssocs = (t.associationData && t.associationData.associations) ? t.associationData.associations : [];
  let validAssocs = rawAssocs.filter(a => {
    let cat = String(a.component_category || a.symbol_type || "").toUpperCase();
    return cat.includes("VALVE");
  });

  // The backend already performs one-to-one matching. Do not truncate valid
  // associations using category totals; that can hide real pairs and mark the
  // matched symbol as missing in this panel.
  let fusedCount = validAssocs.length;
  setElText("bom-count-fused-all", fusedCount);

  let mappedSymbolIds = new Set(validAssocs.slice(0, fusedCount).map(a => String(a.symbol_id)));

  // Identify all missing / unmapped valve elements on the current page
  let allPageItems = P();
  let unmappedValves = allPageItems.filter(item => {
    if (!isYoloObject(item)) return false;
    let subCat = classifyBomSubCategory(item);
    if (subCat !== "yolo-valve") return false;
    let bNum = String(item.balloon_number || item.id || "");
    return !mappedSymbolIds.has(bNum);
  });

  let unmappedCount = unmappedValves.length;
  setElText("bom-count-missing-all", unmappedCount);

  let unmappedEl = document.getElementById("bom-unmapped-text");
  if (unmappedEl) {
    unmappedEl.textContent = "";
    unmappedEl.style.display = "none";
  }

  // Render the interconnected list of fused pairs first, then missing elements in a single div
  let activeAssocs = validAssocs.slice(0, fusedCount);
  renderFusedAndMissingList(activeAssocs, unmappedValves);

  // Legacy fallback elements
  setElText("bom-count-valve", counts["yolo-valve"] + counts["ocr-valve"]);
  setElText("bom-count-motor", counts["yolo-motor"]);
  setElText("bom-count-instrument", counts["yolo-instrument"] + counts["ocr-instrument"]);
  setElText("bom-count-notes", counts["ocr-line"] + counts["ocr-notes"]);

  // If popup modal is currently open, refresh its table
  if (t.activeBomCategory && r.bomCategoryModal && !r.bomCategoryModal.classList.contains("hidden")) {
    let qStr = r.bomModalSearchInput ? r.bomModalSearchInput.value.trim() : "";
    openBomCategoryModal(t.activeBomCategory, qStr, t.activeBomModalStream || "auto");
  }
}

function renderFusedAndMissingList(fusedList, missingList) {
  let listEl = document.getElementById("bom-missing-items-list");
  let countEl = document.getElementById("bom-missing-list-count");
  let fusedBadgeEl = document.getElementById("bom-count-fused-all");
  let missingBadgeEl = document.getElementById("bom-count-missing-all");
  let fusedMiniEl = document.getElementById("bom-fused-mini-count");
  let missingMiniEl = document.getElementById("bom-missing-mini-count");
  let subDesc = document.getElementById("bom-missing-sub-desc");

  let fCount = fusedList ? fusedList.length : 0;
  let mCount = missingList ? missingList.length : 0;
  let totalCount = fCount + mCount;

  if (countEl) countEl.textContent = totalCount;
  if (fusedBadgeEl) fusedBadgeEl.textContent = fCount;
  if (missingBadgeEl) missingBadgeEl.textContent = mCount;
  if (fusedMiniEl) fusedMiniEl.textContent = `${fCount} Fused`;
  if (missingMiniEl) missingMiniEl.textContent = `${mCount} Missing`;
  if (subDesc) subDesc.textContent = `${mCount} untagged valves`;

  if (!listEl) return;
  listEl.innerHTML = "";

  if (totalCount === 0) {
    listEl.innerHTML = '<div style="padding: 14px; color: #64748b; font-size: 11px; text-align: center;">No valve components or associations found.</div>';
    return;
  }

  let allPageItems = P();

  // 1. Render Fused Pairs FIRST
  if (fCount > 0) {
    let fusedHeader = document.createElement("div");
    fusedHeader.className = "bom-list-divider fused";
    fusedHeader.innerHTML = `<span>🔗 Fused Pairs (Symbol ⟷ Tag)</span><span>${fCount}</span>`;
    listEl.appendChild(fusedHeader);

    fusedList.forEach((a, idx) => {
      let symId = a.symbol_id != null ? a.symbol_id : (idx + 1);
      let tagId = a.tag_id != null ? a.tag_id : "—";
      let tagText = String(a.tag_text || a.canonical_name || "VALVE").replace(/"/g, "");
      let symBbox = a.symbol_bbox || [0, 0, 0, 0];
      let conf = Math.round((parseFloat(a.confidence != null ? a.confidence : (a.symbol_confidence || 1))) * 100);

      let row = document.createElement("div");
      row.className = "bom-fused-item-row";
      row.setAttribute("data-id", symId);
      row.setAttribute("title", `Fused Pair #${symId} ⟷ #${tagId}: ${tagText} at (${symBbox[0]}, ${symBbox[1]}) - Click to inspect in drawing`);

      row.innerHTML = `
        <div class="bom-fused-item-left">
          <span class="bom-fused-item-badge">#${symId} ⟷ #${tagId}</span>
          <span class="bom-fused-item-tag">${tagText}</span>
        </div>
        <div class="bom-fused-item-right">
          <span>(${symBbox[0]}, ${symBbox[1]})</span>
          <span class="bom-fused-item-status">🔗 Fused</span>
        </div>
      `;

      row.addEventListener("click", () => {
        document.querySelectorAll(".bom-fused-item-row, .bom-missing-item-row").forEach(el => el.classList.remove("selected"));
        row.classList.add("selected");
        q(symId, !0);
      });

      let symItem = allPageItems.find(it => String(it.balloon_number || it.id) === String(symId));
      if (symItem) {
        row.addEventListener("mouseenter", () => B(symItem));
        row.addEventListener("mouseleave", H);
      }

      listEl.appendChild(row);
    });
  }

  // 2. Render Missing Elements NEXT
  if (mCount > 0) {
    let missingHeader = document.createElement("div");
    missingHeader.className = "bom-list-divider missing";
    missingHeader.innerHTML = `<span>⚠️ Missing Elements (Untagged)</span><span>${mCount}</span>`;
    listEl.appendChild(missingHeader);

    missingList.forEach((item, idx) => {
      let bNum = item.balloon_number || item.id || (idx + 1);
      let ctype = String(item.cleaned_text || item.component_type || item.characteristic_type || "VALVE").toUpperCase();
      let bbox = item.bounding_box || item.bbox || [0, 0, 0, 0];
      let conf = Math.round((parseFloat(item.confidence) || 1) * 100);

      let row = document.createElement("div");
      row.className = "bom-missing-item-row";
      row.setAttribute("data-id", bNum);
      row.setAttribute("title", `Missing Element #${bNum}: ${ctype} at (${bbox[0]}, ${bbox[1]}) - Click to inspect in drawing`);

      row.innerHTML = `
        <div class="bom-missing-item-left">
          <span class="bom-missing-item-badge">#${bNum}</span>
          <span class="bom-missing-item-name">${ctype}</span>
        </div>
        <div class="bom-missing-item-right">
          <span>(${bbox[0]}, ${bbox[1]})</span>
          <span class="bom-missing-item-tag-status">⚠️ Missing Tag</span>
        </div>
      `;

      row.addEventListener("click", () => {
        document.querySelectorAll(".bom-fused-item-row, .bom-missing-item-row").forEach(el => el.classList.remove("selected"));
        row.classList.add("selected");
        q(bNum, !0);
      });

      row.addEventListener("mouseenter", () => B(item));
      row.addEventListener("mouseleave", H);

      listEl.appendChild(row);
    });
  }
}

function renderMissingElementsList(items) {
  let rawAssocs = (t.associationData && t.associationData.associations) ? t.associationData.associations : [];
  let validAssocs = rawAssocs.filter(a => String(a.component_category || a.symbol_type || "").toUpperCase().includes("VALVE"));
  renderFusedAndMissingList(validAssocs, items);
}

function openBomCategoryModal(catKey, searchQuery = "", streamFilter = "auto") {
  t.activeBomCategory = catKey;
  let info = BOM_CATEGORY_INFO[catKey] || { title: catKey.toUpperCase() };
  if (r.bomModalTitle) r.bomModalTitle.innerHTML = info.title;

  // Determine active modal stream tab
  if (streamFilter === "auto") {
    if (catKey.startsWith("yolo-")) streamFilter = "yolo";
    else if (catKey.startsWith("ocr-")) streamFilter = "ocr";
    else if (catKey === "fused-all") streamFilter = "fused-missing";
    else if (catKey === "missing-all") streamFilter = "missing";
    else streamFilter = "all";
  }
  t.activeBomModalStream = streamFilter;

  // Update modal stream tab active state
  document.querySelectorAll("#bom-modal-stream-tabs .bom-modal-tab-btn").forEach(btn => {
    let s = btn.getAttribute("data-stream");
    btn.classList.toggle("active", s === streamFilter);
  });

  let allPageItems = P();

  // Determine category family strictly
  let familyItems = allPageItems.filter(item => {
    if (catKey === "all" || catKey === "fused-all" || catKey === "missing-all") return true;
    if (catKey === "yolo-valve" || catKey === "ocr-valve") return classifyBomSubCategory(item) === catKey;
    if (catKey === "yolo-motor") return classifyBomSubCategory(item) === "yolo-motor";
    if (catKey === "yolo-instrument" || catKey === "ocr-instrument") return classifyBomSubCategory(item) === catKey;
    if (catKey === "ocr-line") return classifyBomSubCategory(item) === "ocr-line";
    if (catKey === "ocr-notes") return classifyBomSubCategory(item) === "ocr-notes";
    if (catKey === "valve" || catKey === "all-valve") return classifyBomCategory(item) === "valve";
    if (catKey === "motor" || catKey === "all-motor") return classifyBomCategory(item) === "motor";
    if (catKey === "instrument" || catKey === "all-instrument") return classifyBomCategory(item) === "instrument";
    if (catKey === "line") return classifyBomSubCategory(item) === "ocr-line";
    if (catKey === "notes") return classifyBomSubCategory(item) === "ocr-notes";
    return matchesBomCategory(item, catKey);
  });

  let yoloCount = familyItems.filter(item => isYoloObject(item)).length;
  let ocrCount = familyItems.filter(item => !isYoloObject(item)).length;
  let rawAssocs = (t.associationData && t.associationData.associations) ? t.associationData.associations : [];
  // CRITICAL USER DIRECTIVE: Fused Pairs MUST strictly contain VALVES ONLY.
  // Instruments, Motors, Equipment, Piping lines, and Notes are strictly excluded from mapped elements.
  let associations = rawAssocs.filter(a => {
    let cat = String(a.component_category || a.symbol_type || "").toUpperCase();
    return cat.includes("VALVE");
  });
  let relevantAssocs = associations;

  // Association results are already one-to-one and validated by the backend.
  // Keep every valid valve pair; count-based caps can create false missing items.
  let fusedCount = associations.length;

  let mappedSymbolIds = new Set(associations.slice(0, fusedCount).map(a => String(a.symbol_id)));
  let unmappedValves = allPageItems.filter(item => isYoloObject(item) && classifyBomSubCategory(item) === "yolo-valve" && !mappedSymbolIds.has(String(item.balloon_number || item.id || "")));
  let unmappedCount = unmappedValves.length;

  if (r.modalBadgeAll) r.modalBadgeAll.textContent = familyItems.length;
  if (r.modalBadgeYolo) r.modalBadgeYolo.textContent = yoloCount;
  if (r.modalBadgeOcr) r.modalBadgeOcr.textContent = ocrCount;
  if (r.modalBadgeFused) r.modalBadgeFused.textContent = fusedCount;
  if (r.modalBadgeMissing) r.modalBadgeMissing.textContent = unmappedCount;
  let fusedMissingBadge = document.getElementById("modal-badge-fused-missing");
  if (fusedMissingBadge) fusedMissingBadge.textContent = fusedCount + unmappedCount;

  let itemsToRender = [];
  if (streamFilter === "fused-missing") {
    let activeFused = associations.slice(0, fusedCount);
    let activeMissing = unmappedValves;
    if (searchQuery) {
      let qLow = searchQuery.toLowerCase();
      activeFused = activeFused.filter(a => {
        let sid = String(a.symbol_id || "");
        let tid = String(a.tag_id || "");
        let ttext = String(a.tag_text || "").toLowerCase();
        let cname = String(a.canonical_name || "").toLowerCase();
        let desc = String(a.description || "").toLowerCase();
        return sid.includes(qLow) || tid.includes(qLow) || ttext.includes(qLow) || cname.includes(qLow) || desc.includes(qLow);
      });
      activeMissing = activeMissing.filter(item => {
        let bNum = String(item.balloon_number || item.id || "");
        let tag = String(item.assigned_tag || item.cleaned_text || item.raw_ocr_text || "").toLowerCase();
        let ctype = String(item.characteristic_type || "").toLowerCase();
        return bNum.includes(qLow) || tag.includes(qLow) || ctype.includes(qLow);
      });
    }
    itemsToRender = { fused: activeFused, missing: activeMissing };
    if (r.bomModalCountBadge) {
      r.bomModalCountBadge.textContent = `${activeFused.length + activeMissing.length} Components (${activeFused.length} Fused, ${activeMissing.length} Missing)`;
    }
  } else if (streamFilter === "fused") {
    itemsToRender = associations;
    if (itemsToRender.length > fusedCount) {
      itemsToRender = itemsToRender.slice(0, fusedCount);
    }
    if (searchQuery) {
      let qLow = searchQuery.toLowerCase();
      itemsToRender = itemsToRender.filter(a => {
        let sid = String(a.symbol_id || "");
        let tid = String(a.tag_id || "");
        let ttext = String(a.tag_text || "").toLowerCase();
        let cname = String(a.canonical_name || "").toLowerCase();
        let desc = String(a.description || "").toLowerCase();
        return sid.includes(qLow) || tid.includes(qLow) || ttext.includes(qLow) || cname.includes(qLow) || desc.includes(qLow);
      });
    }
    let unmappedModal = Math.max(0, Math.max(yoloCount, ocrCount) - itemsToRender.length);
    if (r.bomModalCountBadge) {
      r.bomModalCountBadge.textContent = unmappedModal > 0 ? `${itemsToRender.length} Associated Pairs (${unmappedModal} unmapped)` : `${itemsToRender.length} Associated Pairs`;
    }
  } else if (streamFilter === "missing" || catKey === "missing-all") {
    itemsToRender = unmappedValves;
    if (searchQuery) {
      let qLow = searchQuery.toLowerCase();
      itemsToRender = itemsToRender.filter(item => {
        let bNum = String(item.balloon_number || item.id || "");
        let tag = String(item.assigned_tag || item.cleaned_text || item.raw_ocr_text || "").toLowerCase();
        let ctype = String(item.characteristic_type || "").toLowerCase();
        return bNum.includes(qLow) || tag.includes(qLow) || ctype.includes(qLow);
      });
    }
    if (r.bomModalCountBadge) {
      r.bomModalCountBadge.textContent = `${itemsToRender.length} Missing Elements`;
    }
  } else {
    let baseList = familyItems;
    if (streamFilter === "yolo") {
      baseList = familyItems.filter(item => isYoloObject(item));
    } else if (streamFilter === "ocr") {
      baseList = familyItems.filter(item => !isYoloObject(item));
    } else if (catKey.startsWith("yolo-")) {
      baseList = familyItems.filter(item => classifyBomSubCategory(item) === catKey);
    }

    if (searchQuery) {
      let qLow = searchQuery.toLowerCase();
      baseList = baseList.filter(item => {
        let bNum = String(item.balloon_number || item.id || "");
        let tag = String(item.assigned_tag || item.cleaned_text || item.raw_ocr_text || "").toLowerCase();
        let diam = String(item.diameter || item.thread_spec || "").toLowerCase();
        let ctype = String(item.characteristic_type || "").toLowerCase();
        return bNum.includes(qLow) || tag.includes(qLow) || diam.includes(qLow) || ctype.includes(qLow);
      });
    }

    // Sort items logically: YOLO symbols first, then OCR tags, then by balloon number
    baseList.sort((a, b) => {
      let streamA = isYoloObject(a) ? 0 : 1;
      let streamB = isYoloObject(b) ? 0 : 1;
      if (streamFilter === "all" && streamA !== streamB) return streamA - streamB;
      return (a.balloon_number || a.id || 0) - (b.balloon_number || b.id || 0);
    });

    itemsToRender = baseList;
    if (r.bomModalCountBadge) {
      r.bomModalCountBadge.textContent = `${itemsToRender.length} Components`;
    }
  }

  renderBomModalTable(itemsToRender, streamFilter);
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

function renderBomModalTable(items, streamMode) {
  if (!r.bomModalTableBody) return;
  r.bomModalTableBody.innerHTML = "";

  if (!items || (Array.isArray(items) && items.length === 0) || (streamMode === "fused-missing" && (!items.fused || items.fused.length === 0) && (!items.missing || items.missing.length === 0))) {
    r.bomModalTableBody.innerHTML = '<div style="padding: 36px; color: #64748b; font-size: 13px; text-align: center;">No components found for this stream filter.</div>';
    return;
  }

  if (streamMode === "fused-missing") {
    let fusedList = (items && items.fused) ? items.fused : [];
    let missingList = (items && items.missing) ? items.missing : [];

    // 1. Render Fused Pairs FIRST in the modal table
    fusedList.forEach((item, idx) => {
      let symId = item.symbol_id || (idx + 1);
      let tagId = item.tag_id || "—";
      let ctype = (item.component_category || item.symbol_type || "VALVE").toUpperCase();
      let tagText = item.tag_text || item.canonical_name || "—";
      let desc = item.description || item.canonical_name || "";
      let symBbox = item.symbol_bbox || [0, 0, 0, 0];
      let tagBbox = item.tag_bbox || [0, 0, 0, 0];
      let conf = Math.round((parseFloat(item.confidence) || 1) * 100);
      let confClass = conf >= 90 ? "conf-high" : "conf-med";

      let row = document.createElement("div");
      row.className = `inst-table-row bom-modal-row`;
      row.setAttribute("data-id", symId);

      row.innerHTML = `
        <div class="row-col-num" style="font-weight:700;"><span style="color:#0284c7;">#${symId}</span> ⟷ <span style="color:#4338ca;">#${tagId}</span></div>
        <div class="row-col-stream"><span class="stream-pill fused">🔗 FUSED</span></div>
        <div class="row-col-cat" title="${ctype}"><span>${ctype}</span></div>
        <div class="row-col-diam" title="${tagText} (${desc})">
          <strong>${tagText}</strong> <span style="color:#64748b; font-size:11px; margin-left:4px;">${desc}</span>
        </div>
        <div class="row-col-coords" style="font-size:11px;">(${symBbox[0]}, ${symBbox[1]}) ⟷ (${tagBbox[0]}, ${tagBbox[1]})</div>
        <div class="row-col-conf ${confClass}">${conf}%</div>
      `;

      row.addEventListener("click", () => {
        document.querySelectorAll(".bom-modal-row").forEach(el => el.classList.remove("selected"));
        row.classList.add("selected");
        q(symId, !0);
      });

      r.bomModalTableBody.appendChild(row);
    });

    // 2. Render Missing Elements NEXT in the modal table
    missingList.forEach((item, idx) => {
      let bNum = item.balloon_number || item.id || (idx + 1);
      let ctype = String(item.cleaned_text || item.component_type || item.characteristic_type || "VALVE").toUpperCase();
      let bbox = item.bounding_box || item.bbox || [0, 0, 0, 0];
      let conf = Math.round((parseFloat(item.confidence) || 1) * 100);
      let confClass = conf >= 90 ? "conf-high" : "conf-med";

      let row = document.createElement("div");
      row.className = `inst-table-row bom-modal-row`;
      row.setAttribute("data-id", bNum);

      row.innerHTML = `
        <div class="row-col-num" style="font-weight:700;"><span style="color:#ef4444;">#${bNum}</span></div>
        <div class="row-col-stream"><span class="stream-pill missing" style="background: rgba(239, 68, 68, 0.12); color: #ef4444; border: 1px solid rgba(239, 68, 68, 0.3); font-size:11px; padding: 2px 8px; border-radius: 12px; font-weight:700;">⚠️ MISSING</span></div>
        <div class="row-col-cat" title="${ctype}"><span>${ctype}</span></div>
        <div class="row-col-diam" title="Missing matching tag callout">
          <span style="color: #ef4444; font-weight: 600;">⚠️ Unmapped (No Tag Found)</span>
        </div>
        <div class="row-col-coords" style="font-size:11px;">(${bbox[0]}, ${bbox[1]})</div>
        <div class="row-col-conf ${confClass}">${conf}%</div>
      `;

      row.addEventListener("click", () => {
        document.querySelectorAll(".bom-modal-row").forEach(el => el.classList.remove("selected"));
        row.classList.add("selected");
        q(bNum, !0);
      });

      row.addEventListener("mouseenter", () => B(item));
      row.addEventListener("mouseleave", H);

      r.bomModalTableBody.appendChild(row);
    });
    return;
  }

  if (streamMode === "fused") {
    items.forEach((item, idx) => {
      let symId = item.symbol_id || (idx + 1);
      let tagId = item.tag_id || "—";
      let ctype = (item.component_category || item.symbol_type || "VALVE").toUpperCase();
      let tagText = item.tag_text || item.canonical_name || "—";
      let desc = item.description || item.canonical_name || "";
      let symBbox = item.symbol_bbox || [0, 0, 0, 0];
      let tagBbox = item.tag_bbox || [0, 0, 0, 0];
      let conf = Math.round((parseFloat(item.confidence) || 1) * 100);
      let confClass = conf >= 90 ? "conf-high" : "conf-med";

      let row = document.createElement("div");
      row.className = `inst-table-row bom-modal-row`;
      row.setAttribute("data-id", symId);

      row.innerHTML = `
        <div class="row-col-num" style="font-weight:700;"><span style="color:#0284c7;">#${symId}</span> ⟷ <span style="color:#4338ca;">#${tagId}</span></div>
        <div class="row-col-stream"><span class="stream-pill fused">🔗 FUSED</span></div>
        <div class="row-col-cat" title="${ctype}"><span>${ctype}</span></div>
        <div class="row-col-diam" title="${tagText} (${desc})">
          <strong>${tagText}</strong> <span style="color:#64748b; font-size:11px; margin-left:4px;">${desc}</span>
        </div>
        <div class="row-col-coords" style="font-size:11px;">(${symBbox[0]}, ${symBbox[1]}) ⟷ (${tagBbox[0]}, ${tagBbox[1]})</div>
        <div class="row-col-conf ${confClass}">${conf}%</div>
      `;

      row.addEventListener("click", () => {
        document.querySelectorAll(".bom-modal-row").forEach(el => el.classList.remove("selected"));
        row.classList.add("selected");
        q(symId, !0);
      });

      r.bomModalTableBody.appendChild(row);
    });
    return;
  }

  if (streamMode === "missing") {
    items.forEach((item, idx) => {
      let bNum = item.balloon_number || item.id || (idx + 1);
      let ctype = String(item.cleaned_text || item.component_type || item.characteristic_type || "VALVE").toUpperCase();
      let bbox = item.bounding_box || item.bbox || [0, 0, 0, 0];
      let conf = Math.round((parseFloat(item.confidence) || 1) * 100);
      let confClass = conf >= 90 ? "conf-high" : "conf-med";

      let row = document.createElement("div");
      row.className = `inst-table-row bom-modal-row`;
      row.setAttribute("data-id", bNum);

      row.innerHTML = `
        <div class="row-col-num" style="font-weight:700;"><span style="color:#ef4444;">#${bNum}</span></div>
        <div class="row-col-stream"><span class="stream-pill missing" style="background: rgba(239, 68, 68, 0.12); color: #ef4444; border: 1px solid rgba(239, 68, 68, 0.3); font-size:11px; padding: 2px 8px; border-radius: 12px; font-weight:700;">⚠️ MISSING</span></div>
        <div class="row-col-cat" title="${ctype}"><span>${ctype}</span></div>
        <div class="row-col-diam" title="Missing matching tag callout">
          <span style="color: #ef4444; font-weight: 600;">⚠️ Unmapped (No Tag Found)</span>
        </div>
        <div class="row-col-coords" style="font-size:11px;">(${bbox[0]}, ${bbox[1]})</div>
        <div class="row-col-conf ${confClass}">${conf}%</div>
      `;

      row.addEventListener("click", () => {
        document.querySelectorAll(".bom-modal-row").forEach(el => el.classList.remove("selected"));
        row.classList.add("selected");
        q(bNum, !0);
      });

      row.addEventListener("mouseenter", () => B(item));
      row.addEventListener("mouseleave", H);

      r.bomModalTableBody.appendChild(row);
    });
    return;
  }

  // Standard or Separated YOLO / OCR rows
  items.forEach((item, idx) => {
    let bNum = item.balloon_number || item.id || (idx + 1);
    let isYolo = isYoloObject(item);
    let streamLabel = isYolo ? "🎯 YOLO" : "🏷️ OCR";
    let streamClass = isYolo ? "yolo" : "ocr";
    let subCat = classifyBomSubCategory(item);
    let displayCat = "OTHER";
    if (subCat === "yolo-valve") displayCat = "VALVE";
    else if (subCat === "yolo-motor") displayCat = "EQUIPMENT";
    else if (subCat === "yolo-instrument") displayCat = "INSTRUMENT";
    else if (subCat === "ocr-valve") displayCat = "VALVE_TAG";
    else if (subCat === "ocr-instrument") displayCat = "INSTRUMENT_TAG";
    else if (subCat === "ocr-line") displayCat = "PROCESS_LINE";
    else if (subCat === "ocr-notes") displayCat = "NOTE";

    let spec = item.diameter || item.thread_spec || item.fit_class || "—";
    let diamOrTag = item.assigned_tag || item.cleaned_text || spec || "—";
    let bbox = item.bounding_box || item.bbox || [0, 0, 0, 0];
    let conf = Math.round((parseFloat(item.confidence) || 1) * 100);
    let confClass = conf >= 95 ? "conf-high" : "conf-med";

    let row = document.createElement("div");
    row.className = `inst-table-row bom-modal-row ${bNum === t.selectedElementId ? "selected" : ""}`;
    row.setAttribute("data-id", bNum);

    let tagDisplay = isYolo
      ? `<span>${diamOrTag} <span style="color:#64748b; font-size:11px; font-weight:normal;">(Graphic Symbol)</span></span>`
      : `<strong>${diamOrTag}</strong>`;

    row.innerHTML = `
      <div class="row-col-num">${bNum}</div>
      <div class="row-col-stream"><span class="stream-pill ${streamClass}">${streamLabel}</span></div>
      <div class="row-col-cat" title="${item.standards_validation?.validation_status || displayCat}">
        <span>${displayCat}${item.standards_validation?.review_required ? " ⚠" : ""}</span>
      </div>
      <div class="row-col-diam" title="${diamOrTag}">${tagDisplay}</div>
      <div class="row-col-coords">(${bbox[0]}, ${bbox[1]})</div>
      <div class="row-col-conf ${confClass}">${conf}%</div>
    `;

    row.addEventListener("click", () => {
      document.querySelectorAll(".bom-modal-row").forEach(el => el.classList.remove("selected"));
      row.classList.add("selected");
      q(bNum, !0);
    });

    row.addEventListener("mouseenter", () => B(item));
    row.addEventListener("mouseleave", H);

    r.bomModalTableBody.appendChild(row);
  });
}

function generateFusedAndMissingCsv(docId = (t.currentDocId || "BOM")) {
  let csv = "Document ID,Sheet,YOLO BALLOWN NO,OCR BALLOWN NO,YOLO EXTRATED,OCR EXTRATED,YOLO LOCATION,OCR LOCATION,Confidence YOLO,CONFIDENT OCR\n";
  let allPageItems = P();
  let allChars = (t.reportData && t.reportData.characteristics) || [];

  // 1. Gather Fused Pairs (Valves only)
  let rawAssocs = (t.associationData && t.associationData.associations) ? t.associationData.associations : [];
  let validAssocs = rawAssocs.filter(a => {
    let cat = String(a.component_category || a.symbol_type || "").toUpperCase();
    return cat.includes("VALVE");
  });

  let fusedCount = validAssocs.length;
  let activeAssocs = validAssocs.slice(0, fusedCount);

  // Append Fused Pairs FIRST
  activeAssocs.forEach((a, idx) => {
    let sheetNum = a.sheet || t.currentPage || 1;
    let symId = a.symbol_id != null ? a.symbol_id : (idx + 1);
    let yoloBalloon = String(symId).startsWith("#") ? symId : `#${symId}`;
    let tagId = a.tag_id != null ? a.tag_id : "";
    let ocrBalloon = tagId !== "" ? (String(tagId).startsWith("#") ? tagId : `#${tagId}`) : "";

    let yoloExtracted = a.symbol_type || a.component_category || "VALVE";
    let ocrExtracted = String(a.tag_text || a.canonical_name || "").replace(/"/g, '""');

    let symBbox = a.symbol_bbox || [0, 0, 0, 0];
    let yoloLoc = `(${symBbox[0]}, ${symBbox[1]})`;

    let tagBbox = a.tag_bbox || (a.tag_center ? [a.tag_center.x, a.tag_center.y] : [0, 0, 0, 0]);
    let ocrLoc = `(${tagBbox[0]}, ${tagBbox[1]})`;

    // Resolve YOLO confidence
    let symConf = a.symbol_confidence;
    if (symConf === undefined) {
      let symChar = allChars.find(c => String(c.id || c.balloon_number) === String(symId));
      if (symChar && symChar.confidence != null) symConf = symChar.confidence;
    }
    if (symConf === undefined) symConf = a.confidence != null ? a.confidence : 0.76;
    let confYoloNum = parseFloat(symConf) <= 1 ? parseFloat(symConf) * 100 : parseFloat(symConf);
    let confYolo = `${Math.round(confYoloNum)}%`;

    // Resolve OCR confidence
    let tagConf = a.tag_confidence;
    if (tagConf === undefined) {
      let tagChar = allChars.find(c => String(c.id || c.balloon_number) === String(tagId));
      if (tagChar && tagChar.confidence != null) tagConf = tagChar.confidence;
    }
    if (tagConf === undefined) tagConf = a.confidence != null ? a.confidence : 0.99;
    let confOcrNum = parseFloat(tagConf) <= 1 ? parseFloat(tagConf) * 100 : parseFloat(tagConf);
    let confOcr = `${Math.round(confOcrNum)}%`;

    csv += `"${docId}",${sheetNum},"${yoloBalloon}","${ocrBalloon}","${yoloExtracted}","${ocrExtracted}","${yoloLoc}","${ocrLoc}",${confYolo},${confOcr}\n`;
  });

  // 2. Gather Missing / Unmapped Elements
  let mappedSymbolIds = new Set(activeAssocs.map(a => String(a.symbol_id)));
  let unmappedValves = allPageItems.filter(item => {
    if (!isYoloObject(item)) return false;
    let subCat = classifyBomSubCategory(item);
    if (subCat !== "yolo-valve") return false;
    let bNum = String(item.balloon_number || item.id || "");
    return !mappedSymbolIds.has(bNum);
  });

  // Append Missing Elements NEXT (matching exact same Fused Pair CSV format)
  unmappedValves.forEach((item, idx) => {
    let sNum = item.page_number || item.sheet || t.currentPage || 1;
    let bNum = item.balloon_number || item.id || (idx + 1);
    let yoloBalloon = String(bNum).startsWith("#") ? bNum : `#${bNum}`;
    let ctype = String(item.cleaned_text || item.component_type || "VALVE").toUpperCase();
    let bbox = item.bounding_box || item.bbox || [0, 0, 0, 0];
    let yoloLoc = `(${bbox[0]}, ${bbox[1]})`;
    let conf = Math.round((parseFloat(item.confidence) || 1) * 100);
    let confYolo = `${conf}%`;

    csv += `"${docId}",${sNum},"${yoloBalloon}","","${ctype}","⚠️ Unmapped (No Tag Found)","${yoloLoc}","",${confYolo},""\n`;
  });

  return csv;
}

function exportFusedAndMissingCsv() {
  let docId = t.currentDocId || "BOM";
  let csv = generateFusedAndMissingCsv(docId);
  window.__lastExportedBomCsv = csv;
  let blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  let url = URL.createObjectURL(blob);
  let a = document.createElement("a");
  a.href = url;
  a.download = `${docId}_Fused_and_Missing_BOM.csv`;
  a.click();
  URL.revokeObjectURL(url);
  o(`Exported Fused Pairs & Missing Elements CSV successfully.`);
  return csv;
}

function exportBomModalCategoryCsv() {
  let catKey = t.activeBomCategory || "all";
  let streamMode = t.activeBomModalStream || "all";
  let docId = t.currentDocId || "BOM";
  let csv = "";

  if (streamMode === "fused" || streamMode === "missing" || streamMode === "fused-missing" || catKey === "fused-all" || catKey === "missing-all") {
    return exportFusedAndMissingCsv();
  } else {
    csv = "Document ID,Sheet,#,Stream,Category,Diameter/Tag,Coordinates,Confidence\n";
    let allChars = (t.reportData && t.reportData.characteristics) || [];
    let items = allChars.filter(item => {
      if (!matchesBomCategory(item, catKey)) return false;
      if (streamMode === "yolo") return isYoloObject(item);
      if (streamMode === "ocr") return !isYoloObject(item);
      return true;
    });
    items.forEach((item, idx) => {
      let sNum = item.page_number || item.sheet || item.sheet_number || 1;
      let bNum = item.balloon_number || item.id || (idx + 1);
      let isYolo = isYoloObject(item);
      let streamStr = isYolo ? "YOLO" : "OCR";
      let subCat = classifyBomSubCategory(item);
      let displayCat = "OTHER";
      if (subCat === "yolo-valve") displayCat = "VALVE";
      else if (subCat === "yolo-motor") displayCat = "EQUIPMENT";
      else if (subCat === "yolo-instrument") displayCat = "INSTRUMENT";
      else if (subCat === "ocr-valve") displayCat = "VALVE_TAG";
      else if (subCat === "ocr-instrument") displayCat = "INSTRUMENT_TAG";
      else if (subCat === "ocr-line") displayCat = "PROCESS_LINE";
      else if (subCat === "ocr-notes") displayCat = "NOTE";

      let spec = item.diameter || item.thread_spec || "—";
      let diamOrTag = String(item.assigned_tag || item.cleaned_text || spec || "—").replace(/"/g, '""');
      let bbox = item.bounding_box || item.bbox || [0, 0, 0, 0];
      let conf = `${Math.round((parseFloat(item.confidence) || 1) * 100)}%`;
      csv += `"${docId}",${sNum},${bNum},"${streamStr}","${displayCat}","${diamOrTag}","(${bbox[0]}, ${bbox[1]})",${conf}\n`;
    });
  }

  window.__lastExportedBomCsv = csv;
  let blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  let url = URL.createObjectURL(blob);
  let a = document.createElement("a");
  a.href = url;
  a.download = `${docId}_${catKey}_${streamMode}.csv`;
  a.click();
  URL.revokeObjectURL(url);
  return csv;
}


// ============================================================================
// MONGODB DOCUMENT ID AUTOCOMPLETE & REAL-TIME PROJECT EXISTENCE CHECK
// ============================================================================
let cachedMongoDocs = null;
async function fetchMongoDocSuggestions(query = "") {
  try {
    let url = `${e}/api/documents/mongo-suggestions`;
    if (query) url += `?q=${encodeURIComponent(query)}`;
    let res = await fetch(url);
    if (!res.ok) return [];
    let data = await res.json();
    if (!query) cachedMongoDocs = data.documents || [];
    return data.documents || [];
  } catch (err) {
    console.warn("Could not fetch MongoDB document suggestions:", err);
    return [];
  }
}

async function updateDocIdStatus(val) {
  let statusTag = document.getElementById("import-doc-id-status");
  if (!statusTag) return;
  let clean = (val || "").trim();
  if (!clean) {
    statusTag.style.display = "none";
    return;
  }

  try {
    let checkRes = await fetch(`${e}/api/documents/mongo-check?doc_id=${encodeURIComponent(clean)}`);
    if (checkRes.ok) {
      let result = await checkRes.json();
      if (result.exists) {
        statusTag.className = "import-doc-status-tag exists";
        statusTag.innerHTML = `⚠️ Already exists in MongoDB (${result.revision_no || "Saved"})`;
        statusTag.style.display = "inline-flex";
        statusTag.title = `Document already exists in MongoDB database! Revision: ${result.revision_no || "N/A"}`;
      } else {
        statusTag.className = "import-doc-status-tag new-doc";
        statusTag.innerHTML = `✨ New Document ID (Not in MongoDB)`;
        statusTag.style.display = "inline-flex";
        statusTag.title = `This Document ID is new and ready for project import.`;
      }
    }
  } catch (err) {
    statusTag.style.display = "none";
  }
}

async function renderDocIdSuggestions(query = "") {
  let popup = document.getElementById("import-doc-id-suggestions");
  let input = document.getElementById("import-doc-id-input");
  if (!popup || !input) return;

  let docs = cachedMongoDocs || await fetchMongoDocSuggestions();
  let cleanQ = (query || "").trim().toLowerCase();

  let matches = docs.filter(d => {
    if (!cleanQ) return true;
    let did = (d.document_id || "").toLowerCase();
    let fn = (d.drawing_filename || "").toLowerCase();
    return did.includes(cleanQ) || fn.includes(cleanQ);
  });

  if (matches.length === 0) {
    if (cleanQ) {
      popup.innerHTML = `
        <div class="import-doc-suggest-header">MongoDB Project Records</div>
        <div style="padding: 10px 12px; font-size: 11.5px; color: #64748b; text-align: center;">
          No matching existing document in MongoDB.<br/><strong style="color: #059669;">Ready as a new project entry!</strong>
        </div>
      `;
      popup.classList.remove("hidden");
    } else {
      popup.classList.add("hidden");
    }
    return;
  }

  popup.innerHTML = `<div class="import-doc-suggest-header">Existing MongoDB Documents (Project Records)</div>`;
  matches.forEach(item => {
    let itemEl = document.createElement("div");
    itemEl.className = "import-doc-suggest-item";
    let orgName = item.originator_name || "Dhanush";
    let revNo = item.revision_no || "REV_01";
    let dateStr = item.date || "";

    itemEl.innerHTML = `
      <div class="import-doc-suggest-info">
        <div class="import-doc-suggest-title">
          <span>${item.document_id}</span>
        </div>
        <div class="import-doc-suggest-sub">
          Rev: ${revNo} &bull; Originator: ${orgName} ${dateStr ? `&bull; ${dateStr}` : ""}
        </div>
      </div>
      <span class="import-doc-suggest-badge">⚠️ In MongoDB</span>
    `;

    itemEl.addEventListener("mousedown", ev => {
      ev.preventDefault();
      input.value = item.document_id;
      if (r.importOriginatorInput && item.originator_name) r.importOriginatorInput.value = item.originator_name;
      if (r.importReviewerInput && item.reviewer_name) r.importReviewerInput.value = item.reviewer_name;
      if (r.importManagerInput && item.manager_name) r.importManagerInput.value = item.manager_name;
      popup.classList.add("hidden");
      updateDocIdStatus(item.document_id);

      // Smart revision auto-suggestion from MongoDB for selected document
      if (r.importRevisionInput) {
        fetchMongoRevisionSuggestions(item.document_id).then(revData => {
          if (revData && revData.next_recommended) {
            r.importRevisionInput.value = revData.next_recommended;
            updateRevisionStatus(item.document_id, revData.next_recommended);
          } else if (item.revision_no) {
            r.importRevisionInput.value = item.revision_no;
            updateRevisionStatus(item.document_id, item.revision_no);
          }
        });
      }
    });

    popup.appendChild(itemEl);
  });

  popup.classList.remove("hidden");
}

function initDocIdMongoSuggestions() {
  let input = document.getElementById("import-doc-id-input");
  let popup = document.getElementById("import-doc-id-suggestions");
  if (!input) return;

  fetchMongoDocSuggestions();

  input.addEventListener("focus", () => {
    let revPopup = document.getElementById("import-rev-suggestions");
    if (revPopup) revPopup.classList.add("hidden");
    renderDocIdSuggestions(input.value);
    updateDocIdStatus(input.value);
  });

  input.addEventListener("input", e => {
    let revPopup = document.getElementById("import-rev-suggestions");
    if (revPopup) revPopup.classList.add("hidden");
    renderDocIdSuggestions(e.target.value);
    updateDocIdStatus(e.target.value);
  });

  input.addEventListener("blur", () => {
    setTimeout(() => {
      if (popup) popup.classList.add("hidden");
    }, 220);
  });

  document.addEventListener("click", ev => {
    if (popup && !popup.contains(ev.target) && ev.target !== input) {
      popup.classList.add("hidden");
    }
  });
}

// ============================================================================
// MONGODB REVISION SUGGESTIONS & REAL-TIME REVISION EXISTENCE CHECK
// ============================================================================
async function fetchMongoRevisionSuggestions(docId = "", query = "") {
  try {
    let url = `${e}/api/documents/mongo-revisions`;
    let params = [];
    if (docId) params.push(`doc_id=${encodeURIComponent(docId)}`);
    if (query) params.push(`q=${encodeURIComponent(query)}`);
    if (params.length > 0) url += `?${params.join("&")}`;
    let res = await fetch(url);
    if (!res.ok) return null;
    return await res.json();
  } catch (err) {
    console.warn("Could not fetch MongoDB revision suggestions:", err);
    return null;
  }
}

async function updateRevisionStatus(docId, revVal) {
  let statusTag = document.getElementById("import-rev-status");
  if (!statusTag) return;
  let cleanRev = (revVal || "").trim();
  let cleanDocId = (docId || "").trim();
  if (!cleanRev) {
    statusTag.style.display = "none";
    return;
  }

  try {
    let checkRes = await fetch(`${e}/api/documents/mongo-check-revision?doc_id=${encodeURIComponent(cleanDocId)}&revision=${encodeURIComponent(cleanRev)}`);
    if (checkRes.ok) {
      let result = await checkRes.json();
      if (result.exists) {
        statusTag.className = "import-doc-status-tag exists";
        statusTag.innerHTML = `⚠️ Rev ${cleanRev} exists in DB`;
        statusTag.style.display = "inline-flex";
        statusTag.title = `Revision ${cleanRev} already exists in MongoDB database for ${cleanDocId}. Re-uploading will update this revision.`;
      } else {
        statusTag.className = "import-doc-status-tag new-doc";
        statusTag.innerHTML = `✨ New Revision (${cleanRev})`;
        statusTag.style.display = "inline-flex";
        statusTag.title = `This revision is new in MongoDB and ready for project ingest!`;
      }
    }
  } catch (err) {
    statusTag.style.display = "none";
  }
}

async function renderRevisionSuggestions(query = "") {
  let popup = document.getElementById("import-rev-suggestions");
  let revInput = document.getElementById("import-revision-input");
  let docInput = document.getElementById("import-doc-id-input");
  if (!popup || !revInput) return;

  let currentDocId = docInput ? docInput.value.trim() : "";
  let data = await fetchMongoRevisionSuggestions(currentDocId, query);
  let suggestions = (data && data.suggestions) ? data.suggestions : [];
  let existingRevs = (data && data.existing_revisions) ? data.existing_revisions : [];
  let nextRec = (data && data.next_recommended) ? data.next_recommended : "REV_01";

  if (suggestions.length === 0) {
    popup.innerHTML = `
      <div class="import-doc-suggest-header">MongoDB Revision Database</div>
      <div style="padding: 10px 12px; font-size: 11.5px; color: #64748b; text-align: center;">
        No preset matches for "${query}".<br/><strong style="color: #059669;">Custom revision number accepted!</strong>
      </div>
    `;
    popup.classList.remove("hidden");
    return;
  }

  popup.innerHTML = `
    <div class="import-doc-suggest-header">
      ${currentDocId ? `Revisions for ${currentDocId} (from DB)` : "Project Revision Presets (from DB)"}
    </div>
  `;

  suggestions.forEach(item => {
    let itemEl = document.createElement("div");
    itemEl.className = "import-doc-suggest-item";

    let badgeHtml = "";
    let subHtml = "";
    if (item.type === "recommended") {
      badgeHtml = `<span class="import-doc-suggest-badge" style="background: #ecfdf5; color: #047857; border-color: #a7f3d0;">✨ Recommended Next</span>`;
      subHtml = `<div class="import-doc-suggest-sub" style="color: #059669; font-weight: 500;">Next sequential revision for ${currentDocId || "drawing"}</div>`;
    } else if (item.type === "existing_in_doc") {
      badgeHtml = `<span class="import-doc-suggest-badge">⚠️ In MongoDB</span>`;
      subHtml = `<div class="import-doc-suggest-sub">Saved in database ${item.date ? `&bull; ${item.date}` : ""} ${item.originator_name ? `&bull; ${item.originator_name}` : ""}</div>`;
    } else {
      badgeHtml = `<span class="import-doc-suggest-badge" style="background: #f1f5f9; color: #475569; border-color: #cbd5e1;">DB Standard</span>`;
      subHtml = `<div class="import-doc-suggest-sub">Standard project revision code</div>`;
    }

    itemEl.innerHTML = `
      <div class="import-doc-suggest-info">
        <div class="import-doc-suggest-title">
          <span>${item.revision_no}</span>
        </div>
        ${subHtml}
      </div>
      ${badgeHtml}
    `;

    itemEl.addEventListener("mousedown", ev => {
      ev.preventDefault();
      revInput.value = item.revision_no;
      popup.classList.add("hidden");
      updateRevisionStatus(currentDocId, item.revision_no);
    });

    popup.appendChild(itemEl);
  });

  popup.classList.remove("hidden");
}

function initRevisionMongoSuggestions() {
  let revInput = document.getElementById("import-revision-input");
  let docInput = document.getElementById("import-doc-id-input");
  let popup = document.getElementById("import-rev-suggestions");
  if (!revInput) return;

  // On focus - show all revision suggestions from DB
  revInput.addEventListener("focus", () => {
    let docPopup = document.getElementById("import-doc-id-suggestions");
    if (docPopup) docPopup.classList.add("hidden");
    let currentDocId = docInput ? docInput.value.trim() : "";
    renderRevisionSuggestions("");
    updateRevisionStatus(currentDocId, revInput.value);
  });

  // On click
  revInput.addEventListener("click", () => {
    let docPopup = document.getElementById("import-doc-id-suggestions");
    if (docPopup) docPopup.classList.add("hidden");
    let currentDocId = docInput ? docInput.value.trim() : "";
    renderRevisionSuggestions("");
  });

  // On typing
  revInput.addEventListener("input", e => {
    let docPopup = document.getElementById("import-doc-id-suggestions");
    if (docPopup) docPopup.classList.add("hidden");
    let currentDocId = docInput ? docInput.value.trim() : "";
    renderRevisionSuggestions(e.target.value);
    updateRevisionStatus(currentDocId, e.target.value);
  });

  // On blur
  revInput.addEventListener("blur", () => {
    setTimeout(() => {
      if (popup) popup.classList.add("hidden");
    }, 220);
  });

  // Click outside
  document.addEventListener("click", ev => {
    if (popup && !popup.contains(ev.target) && ev.target !== revInput) {
      popup.classList.add("hidden");
    }
  });

  // When Document ID changes, also re-check revision status & update recommendations
  if (docInput) {
    docInput.addEventListener("change", async () => {
      let curDoc = docInput.value.trim();
      let curRev = revInput.value.trim();
      updateRevisionStatus(curDoc, curRev);
      try {
        let revData = await fetchMongoRevisionSuggestions(curDoc);
        if (revData && revData.has_existing_revisions && revData.next_recommended) {
          let existsNow = revData.existing_revisions.some(r => r.revision_no === curRev);
          if (existsNow) {
            revInput.value = revData.next_recommended;
            updateRevisionStatus(curDoc, revData.next_recommended);
          }
        }
      } catch (_) {}
    });
  }
}

function ue() {
  // Bind all BOM category buttons (YOLO, OCR, Fused)
  document.querySelectorAll(".bom-cat-btn").forEach(btn => {
    btn.addEventListener("click", () => {
      let cat = btn.getAttribute("data-category");
      if (r.bomModalSearchInput) r.bomModalSearchInput.value = "";
      openBomCategoryModal(cat, "", "auto");
      let catItems = P().filter(c => matchesBomCategory(c, cat));
      if (catItems.length > 0) {
        V(catItems, btn.querySelector(".cat-title")?.textContent || cat);
      }
    });
  });

  // Bind Sidebar Stream Switcher Tabs
  document.querySelectorAll("#bom-stream-nav .bom-stream-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      document.querySelectorAll("#bom-stream-nav .bom-stream-tab").forEach(t => t.classList.remove("active"));
      tab.classList.add("active");
      let stream = tab.getAttribute("data-stream");
      let secYolo = document.getElementById("bom-section-yolo");
      let secOcr = document.getElementById("bom-section-ocr");
      let secFused = document.getElementById("bom-section-fused");
      let secMissing = document.getElementById("bom-section-missing");

      if (stream === "all") {
        if (secYolo) secYolo.style.display = "block";
        if (secOcr) secOcr.style.display = "block";
        if (secFused) secFused.style.display = "block";
        if (secMissing) secMissing.style.display = "block";
      } else if (stream === "yolo") {
        if (secYolo) secYolo.style.display = "block";
        if (secOcr) secOcr.style.display = "none";
        if (secFused) secFused.style.display = "none";
        if (secMissing) secMissing.style.display = "none";
      } else if (stream === "ocr") {
        if (secYolo) secYolo.style.display = "none";
        if (secOcr) secOcr.style.display = "block";
        if (secFused) secFused.style.display = "none";
        if (secMissing) secMissing.style.display = "none";
      } else if (stream === "fused") {
        if (secYolo) secYolo.style.display = "none";
        if (secOcr) secOcr.style.display = "none";
        if (secFused) secFused.style.display = "block";
        if (secMissing) secMissing.style.display = "none";
      } else if (stream === "missing") {
        if (secYolo) secYolo.style.display = "none";
        if (secOcr) secOcr.style.display = "none";
        if (secFused) secFused.style.display = "block";
        if (secMissing) secMissing.style.display = "none";
      }
    });
  });

  let fusedMissingExportBtn = document.getElementById("bom-fused-missing-export-csv-btn");
  if (fusedMissingExportBtn) {
    fusedMissingExportBtn.addEventListener("click", exportFusedAndMissingCsv);
  }

  let missingExpandBtn = document.getElementById("bom-missing-view-modal-btn");
  if (missingExpandBtn) {
    missingExpandBtn.addEventListener("click", () => {
      openBomCategoryModal("fused-all", "", "fused-missing");
    });
  }

  // Bind Modal Stream Switcher Tabs
  document.querySelectorAll("#bom-modal-stream-tabs .bom-modal-tab-btn").forEach(tab => {
    tab.addEventListener("click", () => {
      let st = tab.getAttribute("data-stream");
      let qStr = r.bomModalSearchInput ? r.bomModalSearchInput.value.trim() : "";
      openBomCategoryModal(t.activeBomCategory || "all", qStr, st);
    });
  });

  // Modal search
  if (r.bomModalSearchInput) {
    r.bomModalSearchInput.addEventListener("input", (e) => {
      if (t.activeBomCategory) {
        openBomCategoryModal(t.activeBomCategory, e.target.value.trim(), t.activeBomModalStream || "auto");
      }
    });
  }

  // Modal export CSV
  if (r.bomModalExportBtn) {
    r.bomModalExportBtn.addEventListener("click", exportBomModalCategoryCsv);
  }

  // Modal save to MongoDB removed as requested
  let saveMongoBtn = document.getElementById("bom-modal-save-mongo-btn");
  if (saveMongoBtn) saveMongoBtn.remove();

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
    let originatorName = r.importOriginatorInput ? r.importOriginatorInput.value.trim() : "John Doe";
    let reviewerName = r.importReviewerInput ? r.importReviewerInput.value.trim() : "Jane Dylan";
    let managerName = r.importManagerInput ? r.importManagerInput.value.trim() : "Jessica Dorothy";

    t.documentMetadata = {
      ...(t.documentMetadata || {}),
      originator_name: originatorName,
      orginator_name: originatorName,
      reviewer_name: reviewerName,
      manager_name: managerName,
      document_id: customDocId || docId,
      revision_no: revisionNum || "REV_01"
    };

    t.isProcessing = true;
    currentProcessAbortController = new AbortController();

    r.importFinishBtn.disabled = !0;
    r.importFinishBtn.textContent = "Processing...";
    o(`Running AI pipeline on pages [${pagesStr}] for ${customDocId || docId}...`);

    startScanningTimer();
    resetScanningSteps();
  if (r.importDocIdInput) updateDocIdStatus(r.importDocIdInput.value);
  if (r.importRevisionInput && r.importDocIdInput) updateRevisionStatus(r.importDocIdInput.value, r.importRevisionInput.value);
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
      if (originatorName) queryParams += `&originator_name=${encodeURIComponent(originatorName)}`;
      if (reviewerName) queryParams += `&reviewer_name=${encodeURIComponent(reviewerName)}`;
      if (managerName) queryParams += `&manager_name=${encodeURIComponent(managerName)}`;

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

  // Technical Datasheet file upload & drag-drop
  if (r.importDatasheetInput && r.importDatasheetDropzone) {
    r.importDatasheetInput.addEventListener("change", (ev) => {
      let f = ev.target.files && ev.target.files[0];
      if (f) {
        if (r.importDatasheetLabel) r.importDatasheetLabel.innerHTML = `<strong>📄 ${f.name}</strong> (${(f.size/1024).toFixed(1)} KB)`;
        uploadSupportingDocument(f, "datasheet");
      }
    });
    r.importDatasheetDropzone.addEventListener("dragover", (ev) => {
      ev.preventDefault();
      r.importDatasheetDropzone.style.borderColor = "#2563eb";
      r.importDatasheetDropzone.style.backgroundColor = "#eff6ff";
    });
    r.importDatasheetDropzone.addEventListener("dragleave", () => {
      r.importDatasheetDropzone.style.borderColor = "#94a3b8";
      r.importDatasheetDropzone.style.backgroundColor = "rgba(255, 255, 255, 0.65)";
    });
    r.importDatasheetDropzone.addEventListener("drop", (ev) => {
      ev.preventDefault();
      r.importDatasheetDropzone.style.borderColor = "#94a3b8";
      r.importDatasheetDropzone.style.backgroundColor = "rgba(255, 255, 255, 0.65)";
      let f = ev.dataTransfer.files && ev.dataTransfer.files[0];
      if (f) {
        if (r.importDatasheetLabel) r.importDatasheetLabel.innerHTML = `<strong>📄 ${f.name}</strong> (${(f.size/1024).toFixed(1)} KB)`;
        uploadSupportingDocument(f, "datasheet");
      }
    });
  }

  // Checklist PDF file upload & drag-drop
  if (r.importChecklistInput && r.importChecklistDropzone) {
    r.importChecklistInput.addEventListener("change", (ev) => {
      let f = ev.target.files && ev.target.files[0];
      if (f) {
        if (r.importChecklistLabel) r.importChecklistLabel.innerHTML = `<strong>📄 ${f.name}</strong> (${(f.size/1024).toFixed(1)} KB)`;
        uploadSupportingDocument(f, "checklist");
      }
    });
    r.importChecklistDropzone.addEventListener("dragover", (ev) => {
      ev.preventDefault();
      r.importChecklistDropzone.style.borderColor = "#2563eb";
      r.importChecklistDropzone.style.backgroundColor = "#eff6ff";
    });
    r.importChecklistDropzone.addEventListener("dragleave", () => {
      r.importChecklistDropzone.style.borderColor = "#94a3b8";
      r.importChecklistDropzone.style.backgroundColor = "rgba(255, 255, 255, 0.65)";
    });
    r.importChecklistDropzone.addEventListener("drop", (ev) => {
      ev.preventDefault();
      r.importChecklistDropzone.style.borderColor = "#94a3b8";
      r.importChecklistDropzone.style.backgroundColor = "rgba(255, 255, 255, 0.65)";
      let f = ev.dataTransfer.files && ev.dataTransfer.files[0];
      if (f) {
        if (r.importChecklistLabel) r.importChecklistLabel.innerHTML = `<strong>📄 ${f.name}</strong> (${(f.size/1024).toFixed(1)} KB)`;
        uploadSupportingDocument(f, "checklist");
      }
    });
  }

  // Choose from existing files link
  if (r.importChooseExistingBtn) {
    r.importChooseExistingBtn.addEventListener("click", () => {
      let availableDocs = (t.documents && t.documents.length) ? t.documents.map(d => d.id) : ["1033-PR-PID-061_Rev.5", "Mam's_PID", "1033-PR-PID-060_Rev.3"];
      let currentIdx = availableDocs.indexOf(t.importDocId || t.currentDocId);
      let nextIdx = (currentIdx + 1) % availableDocs.length;
      let nextDoc = availableDocs[nextIdx];
      pe(nextDoc);
    });
  }
}

async function uploadSupportingDocument(file, docType) {
  try {
    let fd = new FormData();
    fd.append("file", file);
    fd.append("doc_type", docType);
    fd.append("doc_id", t.importDocId || t.currentDocId || "");
    let res = await fetch(`${e}/api/import/supporting-doc`, { method: "POST", body: fd });
    if (res.ok) {
      o(`Supporting document "${file.name}" uploaded successfully.`);
    }
  } catch(err) {
    console.warn("Supporting document upload:", err);
  }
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
  let activeEmp = sessionStorage.getItem("optimes_employee_name") || "";
  if (r.importOriginatorInput) r.importOriginatorInput.value = (t.documentMetadata && (t.documentMetadata.originator_name || t.documentMetadata.orginator_name)) || activeEmp || "Dhanush";
  if (r.importReviewerInput) r.importReviewerInput.value = (t.documentMetadata && t.documentMetadata.reviewer_name) || "Vishal";
  if (r.importManagerInput) r.importManagerInput.value = (t.documentMetadata && t.documentMetadata.manager_name) || "Suganya";

  t.selectedPages = new Set();
  for (let i = 1; i <= Math.max(t.importTotalPages, 1); i++) t.selectedPages.add(i);
  if (r.scanningPageText) r.scanningPageText.textContent = "Page 1";
  resetScanningSteps();
  if (r.importDocIdInput) updateDocIdStatus(r.importDocIdInput.value);
  if (r.importRevisionInput && r.importDocIdInput) updateRevisionStatus(r.importDocIdInput.value, r.importRevisionInput.value);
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
  if (r.importDocIdInput) updateDocIdStatus(r.importDocIdInput.value);
  if (r.importRevisionInput && r.importDocIdInput) updateRevisionStatus(r.importDocIdInput.value, r.importRevisionInput.value);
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
  if (r.importDocIdInput) updateDocIdStatus(r.importDocIdInput.value);
  if (r.importRevisionInput && r.importDocIdInput) updateRevisionStatus(r.importDocIdInput.value, r.importRevisionInput.value);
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

/* ==========================================================================
   ROLE-BASED AUTHENTICATION & MULTI-VIEW ROUTING CONTROLLER
   ========================================================================== */

let isMainAppInitialized = false;

async function triggerMainAppInit() {
  if (!isMainAppInitialized) {
    isMainAppInitialized = true;
    try {
      await a();
    } catch (err) {
      console.warn("Main app init notice:", err);
    }
  } else {
    try {
      await c();
    } catch (err) {
      console.warn("Doc reload notice:", err);
    }
  }
}

window.triggerMainAppInit = triggerMainAppInit;
window.updateManagerApprovalUI = updateManagerApprovalUI;
window.getStoredAuthUser = getStoredAuthUser;
window.setStoredAuthUser = setStoredAuthUser;

function getStoredAuthUser() {
  try {
    const raw = localStorage.getItem("optimes_auth_user");
    return raw ? JSON.parse(raw) : null;
  } catch (e) {
    return null;
  }
}

function setStoredAuthUser(user) {
  if (user) {
    localStorage.setItem("optimes_auth_user", JSON.stringify(user));
  } else {
    localStorage.removeItem("optimes_auth_user");
  }
}

function updateManagerApprovalUI(docId) {
  const btn = document.getElementById("nav-approve-btn");
  if (!btn || !docId) return;
  fetch(`${e}/api/document/${docId}/approval`)
    .then(r => r.json())
    .then(data => {
      if (data && data.approved) {
        btn.innerHTML = `<span>✅ Approved (${data.approved_by || "Manager"})</span>`;
        btn.style.background = "#059669";
        btn.disabled = true;
      } else {
        btn.innerHTML = `<span>✅ Approve Drawing</span>`;
        btn.style.background = "";
        btn.disabled = false;
      }
    })
    .catch(() => {});
}

function applyRoleView(user) {
  const viewLogin = document.getElementById("view-login");
  const viewOrig = document.getElementById("view-originator");
  const viewMain = document.getElementById("view-main-app");
  const navUserBadge = document.getElementById("nav-user-role-badge");
  const navApproveBtn = document.getElementById("nav-approve-btn");
  const navImportBtn = document.getElementById("nav-import-btn");

  if (!user) {
    // Show login view
    document.body.removeAttribute("data-role");
    if (viewLogin) {
      viewLogin.classList.remove("hidden");
      viewLogin.style.display = "flex";
    }
    if (viewOrig) {
      viewOrig.classList.add("hidden");
      viewOrig.style.display = "none";
    }
    if (viewMain) {
      viewMain.classList.add("hidden");
      viewMain.style.display = "none";
    }
    return;
  }

  document.body.setAttribute("data-role", user.role);

  if (viewLogin) {
    viewLogin.classList.add("hidden");
    viewLogin.style.display = "none";
  }
  if (viewOrig) {
    viewOrig.classList.add("hidden");
    viewOrig.style.display = "none";
  }
  if (viewMain) {
    viewMain.classList.remove("hidden");
    viewMain.style.display = "flex";
  }

  // Import button: Full access for Originator with all features, hidden for Reviewer & Manager
  if (navImportBtn) {
    if (user.role === "Originator") {
      navImportBtn.style.display = "inline-flex";
      navImportBtn.removeAttribute("disabled");
      navImportBtn.classList.remove("hidden");
    } else {
      navImportBtn.style.display = "none";
      navImportBtn.setAttribute("disabled", "true");
      navImportBtn.classList.add("hidden");
    }
  }

  if (navUserBadge) {
    if (user.role === "Manager") {
      navUserBadge.textContent = `👑 Manager : ${user.name || "Jaden Doe"}`;
    } else if (user.role === "Originator") {
      navUserBadge.textContent = `👤 Originator : ${user.name || "John Doe"}`;
    } else {
      navUserBadge.textContent = `👤 Reviewer : ${user.name || "Jane Doe"}`;
    }
  }

  if (navApproveBtn) {
    if (user.role === "Manager") {
      navApproveBtn.classList.remove("hidden");
      navApproveBtn.style.display = "";
      if (t && t.currentDocId) {
        updateManagerApprovalUI(t.currentDocId);
      }
    } else {
      navApproveBtn.classList.add("hidden");
      navApproveBtn.style.display = "none";
    }
  }

  // Launch main inspection application for all roles
  triggerMainAppInit();
}

function initRoleAuth() {
  // Authentication, session persistence, login, logout, and role routing
  // are handled authoritatively by role-auth.js + originator-dashboard.js.
  window.triggerMainAppInit = triggerMainAppInit;
  window.updateManagerApprovalUI = updateManagerApprovalUI;
}

if (false) {
function _legacyInitRoleAuthDisabled() {
  const form = document.getElementById("advs-login-form");
  const roleSelect = document.getElementById("login-role-select");
  const usernameInput = document.getElementById("login-username-input");
  const passwordInput = document.getElementById("login-password-input");
  const alertBox = document.getElementById("login-alert");
  const submitBtn = document.getElementById("login-submit-btn");
  const quickPills = document.querySelectorAll(".role-quick-fill");
  const origLogoutBtn = document.getElementById("orig-logout-btn");
  const navLogoutBtn = document.getElementById("nav-logout-btn");
  const navApproveBtn = document.getElementById("nav-approve-btn");
  const tabLogin = document.getElementById("login-tab-login");
  const tabSignup = document.getElementById("login-tab-signup");

  // Tab switching
  if (tabSignup) {
    tabSignup.addEventListener("click", () => {
      if (alertBox) {
        alertBox.textContent = "Self-registration is managed by System Administrator. Please contact your administrator.";
        alertBox.classList.remove("hidden");
      }
    });
  }
  if (tabLogin) {
    tabLogin.addEventListener("click", () => {
      if (alertBox) alertBox.classList.add("hidden");
    });
  }

  // Quick fill pills
  quickPills.forEach(pill => {
    pill.addEventListener("click", () => {
      const u = pill.getAttribute("data-user");
      if (roleSelect) roleSelect.value = u;
      if (usernameInput) usernameInput.value = u;
      if (passwordInput) passwordInput.value = "123";
      quickPills.forEach(p => p.classList.remove("active"));
      pill.classList.add("active");
      if (alertBox) alertBox.classList.add("hidden");
    });
  });

  // Role select sync
  if (roleSelect) {
    roleSelect.addEventListener("change", () => {
      const selected = roleSelect.value;
      if (usernameInput) usernameInput.value = selected;
      quickPills.forEach(p => {
        p.classList.toggle("active", p.getAttribute("data-user") === selected);
      });
      if (alertBox) alertBox.classList.add("hidden");
    });
  }

  // Form submit
  if (form) {
    form.addEventListener("submit", async (evt) => {
      evt.preventDefault();
      const role = roleSelect ? roleSelect.value.trim() : null;
      const username = usernameInput ? usernameInput.value.trim() : "";
      const password = passwordInput ? passwordInput.value.trim() : "";

      if (!password) {
        if (alertBox) {
          alertBox.textContent = "Please enter your password.";
          alertBox.classList.remove("hidden");
        }
        return;
      }

      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.innerHTML = `<span>Signing In...</span>`;
      }

      try {
        const payload = { username, password };
        if (role) payload.role = role;
        const resp = await fetch(`${e}/api/auth/login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });

        const data = await resp.json();
        if (!resp.ok) {
          throw new Error(data.detail || "Authentication failed. Please check your username and password.");
        }

        const authUser = {
          role: data.role,
          username: data.username,
          name: data.name,
          title: data.title,
          token: data.token
        };

        setStoredAuthUser(authUser);
        if (alertBox) alertBox.classList.add("hidden");
        applyRoleView(authUser);
      } catch (err) {
        console.error("Login failed:", err);
        if (alertBox) {
          alertBox.textContent = err.message || "Invalid username or password (use password: 123)";
          alertBox.classList.remove("hidden");
        }
      } finally {
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.innerHTML = `<span>Continue &rarr;</span>`;
        }
      }
    });
  }

  // Logout handlers
  function performLogout() {
    setStoredAuthUser(null);
    applyRoleView(null);
    if (alertBox) alertBox.classList.add("hidden");
  }
  if (origLogoutBtn) origLogoutBtn.addEventListener("click", performLogout);
  if (navLogoutBtn) navLogoutBtn.addEventListener("click", performLogout);

  // Manager Approve button
  if (navApproveBtn) {
    navApproveBtn.addEventListener("click", async () => {
      const user = getStoredAuthUser();
      if (!user || user.role !== "Manager") return;
      if (!t || !t.currentDocId) {
        alert("No active document loaded to approve.");
        return;
      }
      const confirmed = confirm(`Sign off and approve active P&ID Drawing '${t.currentDocId}' as Project Manager (${user.name})?`);
      if (!confirmed) return;

      try {
        const resp = await fetch(`${e}/api/document/${t.currentDocId}/approve`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            doc_id: t.currentDocId,
            manager_name: user.name || "Jaden Doe (Manager)",
            comments: "Approved for Construction & Fabrication."
          })
        });
        const data = await resp.json();
        if (resp.ok) {
          navApproveBtn.innerHTML = `<span>✅ Approved (${user.name})</span>`;
          navApproveBtn.style.background = "#059669";
          navApproveBtn.disabled = true;
          alert(`Drawing '${t.currentDocId}' has been successfully approved!`);
        }
      } catch (err) {
        alert("Approval submission error: " + err.message);
      }
    });
  }

  // Originator Portal Drag-and-Drop & Pipeline Flow
  initOriginatorPortal();

  // Initial session restoration
  let savedUser = getStoredAuthUser();

  // URL query parameter override: ?role=originator / reviewer / manager / login
  const urlParams = new URLSearchParams(window.location.search);
  const roleParam = urlParams.get("role");
  const logoutParam = urlParams.get("logout");

  if (logoutParam === "true" || logoutParam === "1" || roleParam === "login") {
    setStoredAuthUser(null);
    savedUser = null;
  } else if (roleParam) {
    const rLower = roleParam.trim().toLowerCase();
    if (rLower === "originator") {
      savedUser = { role: "Originator", username: "Originator", name: "John Doe", title: "Lead P&ID Designer" };
      setStoredAuthUser(savedUser);
    } else if (rLower === "reviewer") {
      savedUser = { role: "Reviewer", username: "Reviewer", name: "Jane Doe", title: "Senior Piping Engineer" };
      setStoredAuthUser(savedUser);
    } else if (rLower === "manager") {
      savedUser = { role: "Manager", username: "Manager", name: "Jaden Doe", title: "Engineering Project Manager" };
      setStoredAuthUser(savedUser);
    }
  }

  applyRoleView(savedUser);
}
} // end legacy disabled block

function initOriginatorPortal() {
  const dropDatasheet = document.getElementById("orig-dropzone-datasheet");
  const fileDatasheet = document.getElementById("orig-input-datasheet");
  const badgeDatasheet = document.getElementById("orig-datasheet-badge");

  const dropChecklist = document.getElementById("orig-dropzone-checklist");
  const fileChecklist = document.getElementById("orig-input-checklist");
  const badgeChecklist = document.getElementById("orig-checklist-badge");

  const dropPid = document.getElementById("orig-dropzone-pid");
  const filePid = document.getElementById("orig-input-pid");
  const badgePid = document.getElementById("orig-pid-badge");

  let selectedDatasheetFile = null;
  let selectedChecklistFile = null;
  let selectedPidFile = null;

  function bindDropzone(dropzone, input, onFile) {
    if (!dropzone || !input) return;
    dropzone.addEventListener("click", (e) => {
      if (e.target.tagName !== "INPUT" && !e.target.classList.contains("badge-remove-x")) {
        input.click();
      }
    });
    input.addEventListener("change", () => {
      if (input.files && input.files[0]) {
        onFile(input.files[0]);
      }
    });
    ["dragenter", "dragover"].forEach(eventName => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.add("drag-over");
      });
    });
    ["dragleave", "drop"].forEach(eventName => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.remove("drag-over");
      });
    });
    dropzone.addEventListener("drop", (e) => {
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {
        onFile(e.dataTransfer.files[0]);
      }
    });
  }

  // Bind Datasheet
  bindDropzone(dropDatasheet, fileDatasheet, (f) => {
    selectedDatasheetFile = f;
    if (badgeDatasheet) {
      badgeDatasheet.innerHTML = `<span>📄 ${f.name}</span> <span class="badge-remove-x" style="cursor:pointer;margin-left:4px;">&times;</span>`;
      badgeDatasheet.classList.remove("hidden");
      badgeDatasheet.querySelector(".badge-remove-x").addEventListener("click", (e) => {
        e.stopPropagation();
        selectedDatasheetFile = null;
        fileDatasheet.value = "";
        badgeDatasheet.classList.add("hidden");
      });
    }
  });

  // Bind Checklist
  bindDropzone(dropChecklist, fileChecklist, (f) => {
    selectedChecklistFile = f;
    if (badgeChecklist) {
      badgeChecklist.innerHTML = `<span>📋 ${f.name}</span> <span class="badge-remove-x" style="cursor:pointer;margin-left:4px;">&times;</span>`;
      badgeChecklist.classList.remove("hidden");
      badgeChecklist.querySelector(".badge-remove-x").addEventListener("click", (e) => {
        e.stopPropagation();
        selectedChecklistFile = null;
        fileChecklist.value = "";
        badgeChecklist.classList.add("hidden");
      });
    }
  });

  // Bind P&ID (Triggers entire pipeline)
  bindDropzone(dropPid, filePid, (f) => {
    selectedPidFile = f;
    if (badgePid) {
      badgePid.innerHTML = `<span>📐 ${f.name} (${(f.size / 1024 / 1024).toFixed(2)} MB)</span>`;
      badgePid.classList.remove("hidden");
    }
    // Automatically start pipeline processing
    executeOriginatorPipeline(f, selectedDatasheetFile, selectedChecklistFile);
  });

  // View Doc button in success card
  const btnViewDoc = document.getElementById("orig-btn-view-doc");
  if (btnViewDoc) {
    btnViewDoc.addEventListener("click", () => {
      // Switch to Reviewer mode so user can inspect newly uploaded document
      const reviewerUser = {
        role: "Reviewer",
        username: "Reviewer",
        name: document.getElementById("orig-meta-reviewer")?.value || "Jane Doe",
        title: "Senior Piping Engineer",
        token: `optimes-token-reviewer-${Date.now()}`
      };
      setStoredAuthUser(reviewerUser);
      applyRoleView(reviewerUser);
    });
  }

  // Upload Another button
  const btnUploadAnother = document.getElementById("orig-btn-upload-another");
  if (btnUploadAnother) {
    btnUploadAnother.addEventListener("click", () => {
      selectedDatasheetFile = null;
      selectedChecklistFile = null;
      selectedPidFile = null;
      if (fileDatasheet) fileDatasheet.value = "";
      if (fileChecklist) fileChecklist.value = "";
      if (filePid) filePid.value = "";
      if (badgeDatasheet) badgeDatasheet.classList.add("hidden");
      if (badgeChecklist) badgeChecklist.classList.add("hidden");
      if (badgePid) badgePid.classList.add("hidden");
      const pipelinePanel = document.getElementById("orig-pipeline-panel");
      if (pipelinePanel) pipelinePanel.classList.add("hidden");
      const successCard = document.getElementById("orig-pipeline-success");
      if (successCard) successCard.classList.add("hidden");
    });
  }
}

async function executeOriginatorPipeline(pidFile, datasheetFile, checklistFile) {
  const panel = document.getElementById("orig-pipeline-panel");
  const statusText = document.getElementById("orig-pipeline-status-text");
  const percentBadge = document.getElementById("orig-pipeline-percent");
  const progressFill = document.getElementById("orig-progress-bar-fill");
  const successCard = document.getElementById("orig-pipeline-success");

  if (panel) panel.classList.remove("hidden");
  if (successCard) successCard.classList.add("hidden");
  if (progressFill) progressFill.style.width = "5%";
  if (percentBadge) percentBadge.textContent = "5%";
  if (statusText) statusText.textContent = `Uploading ${pidFile.name} & initializing pipeline...`;

  const origName = document.getElementById("orig-meta-originator")?.value || "John Doe";
  const revName = document.getElementById("orig-meta-reviewer")?.value || "Jane Doe";
  const mgrName = document.getElementById("orig-meta-manager")?.value || "Jaden Doe";
  const discipline = document.getElementById("orig-meta-discipline")?.value || "Mechanical";
  const docId = document.getElementById("orig-meta-docid")?.value || pidFile.name.replace(/\.[^/.]+$/, "");
  const revision = document.getElementById("orig-meta-rev")?.value || "REV-01";

  const formData = new FormData();
  formData.append("file", pidFile);
  formData.append("pages", "all");
  formData.append("use_yolo", "true");
  formData.append("use_vlm", "false");
  formData.append("force", "true");
  formData.append("originator_name", origName);
  formData.append("reviewer_name", revName);
  formData.append("manager_name", mgrName);
  formData.append("discipline", discipline);
  formData.append("document_id", docId);
  formData.append("revision_no", revision);

  if (datasheetFile) formData.append("datasheet_file", datasheetFile);
  if (checklistFile) formData.append("checklist_file", checklistFile);

  // Poll progress timer
  let progressInterval = setInterval(async () => {
    try {
      const prResp = await fetch(`${e}/api/processing-progress`);
      const prData = await prResp.json();
      if (prData && prData.is_processing) {
        const pct = Math.max(prData.percent || 10, 8);
        if (progressFill) progressFill.style.width = `${pct}%`;
        if (percentBadge) percentBadge.textContent = `${pct}%`;
        if (statusText) statusText.textContent = prData.status || "Analyzing P&ID drawing layers...";

        // Update step pills
        const stepNum = prData.current_step || 1;
        for (let s = 1; s <= 5; s++) {
          const pill = document.getElementById(`step-pill-${s}`);
          if (pill) {
            pill.classList.toggle("active", s <= stepNum);
          }
        }
      }
    } catch (_) {}
  }, 1000);

  try {
    const uploadResp = await fetch(`${e}/api/upload`, {
      method: "POST",
      body: formData
    });

    clearInterval(progressInterval);

    if (!uploadResp.ok) {
      const errData = await uploadResp.json().catch(() => ({}));
      throw new Error(errData.detail || `Upload processing failed (HTTP ${uploadResp.status})`);
    }

    const reportData = await uploadResp.json();

    // Complete UI
    if (progressFill) progressFill.style.width = "100%";
    if (percentBadge) percentBadge.textContent = "100%";
    if (statusText) statusText.textContent = "Multi-Page Processing & BOM Generation Complete!";

    for (let s = 1; s <= 5; s++) {
      const pill = document.getElementById(`step-pill-${s}`);
      if (pill) pill.classList.add("active");
    }

    if (successCard) {
      successCard.classList.remove("hidden");
      const subMsg = successCard.querySelector("p");
      if (subMsg) {
        subMsg.innerHTML = `P&ID <strong>${docId}</strong> (${revision}) successfully ingested. Forwarded to <strong>${revName} (Reviewer)</strong> and <strong>${mgrName} (Manager)</strong> for verification.`;
      }
    }
  } catch (err) {
    clearInterval(progressInterval);
    console.error("Pipeline failure:", err);
    if (statusText) statusText.textContent = `Pipeline error: ${err.message}`;
    if (progressFill) progressFill.style.background = "#ef4444";
  }
}

if (document.readyState === "loading") {
  window.addEventListener("DOMContentLoaded", initRoleAuth);
} else {
  initRoleAuth();
}
