/**
 * originator-dashboard.js
 * 
 * Originator Dashboard Controller
 * Features:
 * - 3 Pages: Home, Document Status, Audit Log
 * - P&ID Button: Redirects / switches to main P&ID Analyser workspace
 * - Document Details Modal with "Withdraw From Reviewer" button
 * - Role & User ID filter for Audit Logs
 * - Live Search for imported P&IDs with match counter
 */

(function initOriginatorDashboard() {
  const API_BASE = window.location.protocol.startsWith("http") ? "" : "http://127.0.0.1:7500";

  // State
  let dashboardData = {
    recent_files: [],
    all_files: [],
    not_submitted: [],
    submitted: [],
    unopened_documents: [],
    reviewed_not_submitted: [],
    reviewed_and_submitted: [],
    pending_approval: [],
    approved: []
  };
  let auditLogs = [];
  let currentDocSelected = null;
  let activeTab = "home"; // 'home', 'status', 'audit'

  function isReviewerRole(user = null) {
    const u = user || getLoggedInUser();
    if (!u || !u.role) return false;
    return String(u.role).trim().toLowerCase() === "reviewer";
  }

  function isManagerRole(user = null) {
    const u = user || getLoggedInUser();
    if (!u || !u.role) return false;
    return String(u.role).trim().toLowerCase() === "manager";
  }

  // Default fallback technical drawing SVG thumbnail
  const DEFAULT_THUMB_SVG = `data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="300" height="180" viewBox="0 0 300 180" fill="%23ffffff"><rect width="300" height="180" fill="%23ffffff"/><g stroke="%2394a3b8" stroke-width="1.5" stroke-linecap="round"><line x1="20" y1="40" x2="280" y2="40"/><line x1="20" y1="90" x2="280" y2="90"/><line x1="20" y1="140" x2="280" y2="140"/><line x1="60" y1="20" x2="60" y2="160"/><line x1="150" y1="20" x2="150" y2="160"/><line x1="240" y1="20" x2="240" y2="160"/><circle cx="150" cy="90" r="16" fill="%23f1f5f9" stroke="%232563eb" stroke-width="2"/><polygon points="90,82 110,90 90,98" fill="%23cbd5e1"/><polygon points="210,82 190,90 210,98" fill="%23cbd5e1"/><text x="145" y="94" font-family="sans-serif" font-size="10" font-weight="bold" fill="%232563eb">V</text></g></svg>`;

  function getLoggedInUser() {
    try {
      const stored = localStorage.getItem("optimes_auth_user");
      if (stored) {
        const parsed = JSON.parse(stored);
        if (parsed && parsed.role) return parsed;
      }
    } catch (e) { }
    return null;
  }

  function resetDashboardState() {
    activeTab = "home";
    currentDocSelected = null;
    dashboardData = {
      recent_files: [],
      all_files: [],
      not_submitted: [],
      submitted: [],
      unopened_documents: [],
      reviewed_not_submitted: [],
      reviewed_and_submitted: [],
      pending_approval: [],
      approved: []
    };
    auditLogs = [];
    closeDetailsModal();
    const searchInput = document.getElementById("dash-search-input");
    const roleSelect = document.getElementById("audit-filter-role");
    const userSelect = document.getElementById("audit-filter-user");
    const prioritySelect = document.getElementById("audit-filter-priority");
    const pdfInput = document.getElementById("audit-filter-pdf");
    const pdfClearBtn = document.getElementById("audit-filter-pdf-clear");
    const pdfSuggestions = document.getElementById("audit-pdf-suggestions");
    const dashView = document.getElementById("view-originator-dashboard");
    if (searchInput) searchInput.value = "";
    if (roleSelect) roleSelect.value = "all";
    if (userSelect) userSelect.value = "all";
    if (prioritySelect) prioritySelect.value = "all";
    if (pdfInput) {
      pdfInput.value = "";
      pdfInput.setAttribute("aria-expanded", "false");
    }
    if (pdfClearBtn) pdfClearBtn.classList.add("hidden");
    if (pdfSuggestions) pdfSuggestions.classList.add("hidden");
    if (dashView) {
      dashView.classList.add("hidden");
      dashView.style.display = "none";
    }
  }
  window.resetDashboardState = resetDashboardState;

  // Toast notification
  function showToast(msg, type = "info") {
    if (typeof window.showToast === "function") {
      window.showToast(msg, type);
    } else {
      console.log(`[Toast ${type}]`, msg);
    }
  }

  // ================= VIEW SWITCHING =================
  function showDashboard() {
    const user = getLoggedInUser();
    if (!user || !user.role) {
      if (typeof window.performOptimesLogout === "function") {
        window.performOptimesLogout();
      }
      return;
    }

    const dashView = document.getElementById("view-originator-dashboard");
    const loginView = document.getElementById("view-login");
    const topNav = document.getElementById("top-nav");
    const mainWorkspace = document.getElementById("app-workspace") || document.getElementById("main-workspace-wrapper") || document.querySelector(".workspace-container");

    if (loginView) {
      loginView.classList.add("hidden");
      loginView.style.display = "none";
    }
    if (dashView) {
      dashView.classList.remove("hidden");
      dashView.style.display = "flex";
    }

    // Hide main P&ID canvas while in dashboard
    if (topNav) {
      topNav.classList.add("hidden");
      topNav.style.display = "none";
    }
    if (mainWorkspace) {
      mainWorkspace.classList.add("hidden");
      mainWorkspace.style.display = "none";
    }

    // Update greeting, user role badge, sidebar labels, and role-specific views
    const reviewerMode = isReviewerRole(user);
    const managerMode = isManagerRole(user);
    const titleElem = document.getElementById("dash-page-title");
    const nameElem = document.getElementById("dash-user-name-display");
    const roleElem = document.getElementById("dash-user-role-display");
    const recentTitleElem = document.getElementById("dash-recent-section-title");
    const statusNavBtn = document.getElementById("dash-nav-status");
    const statusNavLabel = document.getElementById("dash-nav-status-label");
    const origStatusGroup = document.getElementById("dash-status-originator-group");
    const revwStatusGroup = document.getElementById("dash-status-reviewer-group");
    const mgrStatusGroup = document.getElementById("dash-status-manager-group");

    if (titleElem && activeTab === "home") {
      const defaultName = managerMode ? "Suganya" : reviewerMode ? "Vishal" : "Dhanush";
      titleElem.textContent = `Welcome Back, ${user.name || defaultName}`;
    }
    if (nameElem) {
      const defaultName = managerMode ? "Suganya" : reviewerMode ? "Vishal" : "Dhanush";
      nameElem.textContent = user.name || defaultName;
    }
    if (roleElem) {
      roleElem.innerHTML = `&rarr; ${user.role || "Originator"}`;
    }
    if (recentTitleElem) {
      recentTitleElem.textContent = reviewerMode ? "Recently Uploaded by Originator" : "Recent Files";
    }
    if (statusNavLabel) {
      statusNavLabel.innerHTML = managerMode ? "Approval" : "Doc<br>Status";
    }
    if (statusNavBtn) {
      statusNavBtn.title = managerMode
        ? "Approval Dashboard (Pending Approval & Approved)"
        : "Doc Status (Submitted & Not Submitted)";
    }
    if (origStatusGroup) origStatusGroup.classList.toggle("hidden", reviewerMode || managerMode);
    if (revwStatusGroup) revwStatusGroup.classList.toggle("hidden", !reviewerMode);
    if (mgrStatusGroup) mgrStatusGroup.classList.toggle("hidden", !managerMode);

    switchDashboardTab(activeTab);

    // Refresh data
    fetchDashboardData();
    fetchAuditLogs();
  }

  async function hideDashboardAndOpenPID(docId = null) {
    const dashView = document.getElementById("view-originator-dashboard");
    const topNav = document.getElementById("top-nav");
    const mainWorkspace = document.getElementById("app-workspace") || document.getElementById("main-workspace-wrapper") || document.querySelector(".workspace-container");

    if (dashView) {
      dashView.classList.add("hidden");
      dashView.style.display = "none";
    }
    if (topNav) {
      topNav.classList.remove("hidden");
      topNav.style.display = "";
    }
    if (mainWorkspace) {
      mainWorkspace.classList.remove("hidden");
      mainWorkspace.style.display = "";
    }

    // Close modal if open
    closeDetailsModal();

    // Ensure main app is initialized before loading specific document
    if (docId && typeof window.loadDocument !== "function" && typeof window.triggerMainAppInit === "function") {
      try {
        await window.triggerMainAppInit();
      } catch (e) { }
    }

    // Load document if specified
    if (docId && typeof window.loadDocument === "function") {
      await window.loadDocument(docId);
    }

    // Resize canvas
    setTimeout(() => {
      if (typeof window.fitCanvasToView === "function") {
        window.fitCanvasToView();
      }
      window.dispatchEvent(new Event("resize"));
    }, 150);
  }

  window.showOriginatorDashboard = showDashboard;
  window.hideOriginatorDashboard = hideDashboardAndOpenPID;
  window.refreshOriginatorDashboardData = () => Promise.all([fetchDashboardData(), fetchAuditLogs()]);

  // ================= FETCHING DATA =================
  function buildManagerDashboardPayloadFromDocs(allDocs) {
    const managerDocs = (allDocs || [])
      .filter((doc) => {
        const stg = String(doc.stage || "").toLowerCase();
        const rawSt = String(doc.raw_status || "").toUpperCase();
        return stg === "manager" || stg === "completed" || rawSt === "APPROVED";
      })
      .map((doc) => {
        const stg = String(doc.stage || "").toLowerCase();
        const rawSt = String(doc.raw_status || "").toUpperCase();
        const isApproved = stg === "completed" || rawSt === "APPROVED";
        return {
          ...doc,
          manager_bucket: isApproved ? "approved" : "pending_approval",
          status_label: isApproved ? "Status - Approved by Manager" : "Status - Pending Approval"
        };
      });
    return {
      status: "success",
      recent_files: managerDocs.slice(0, 6),
      all_files: managerDocs,
      pending_approval: managerDocs.filter((d) => d.manager_bucket === "pending_approval"),
      approved: managerDocs.filter((d) => d.manager_bucket === "approved")
    };
  }

  async function fetchDashboardData() {
    try {
      const managerMode = isManagerRole();
      const reviewerMode = isReviewerRole();
      const endpoint = managerMode
        ? `${API_BASE}/api/dashboard/manager-data`
        : reviewerMode
          ? `${API_BASE}/api/dashboard/reviewer-data`
          : `${API_BASE}/api/dashboard/originator-data`;

      let res = await fetch(endpoint);
      let data = null;

      if (!res.ok && managerMode && res.status === 404) {
        // Fallback when backend server process has not restarted yet
        const fbRes = await fetch(`${API_BASE}/api/dashboard/originator-data?role=Manager`);
        if (fbRes.ok) {
          const fbData = await fbRes.json();
          data = buildManagerDashboardPayloadFromDocs(fbData.all_files || []);
        }
      }

      if (!data) {
        if (!res.ok) throw new Error(`Failed to load dashboard data (HTTP ${res.status})`);
        data = await res.json();
      }

      dashboardData = data;
      renderHomeCards(dashboardData.all_files);
      renderRecentCards(dashboardData.recent_files);
      renderStatusCards();
    } catch (err) {
      console.warn("[Dashboard Data Warning]", err);
      renderHomeCards([]);
      renderRecentCards([]);
      renderStatusCards();
    }
  }

  const knownAuditPdfMap = new Map();

  function rememberAuditPdfs(logs) {
    (logs || []).forEach((log) => {
      if (!log || !log.doc_id) return;
      const prev = knownAuditPdfMap.get(log.doc_id) || {};
      const nextName = (log.doc_name || "").trim();
      knownAuditPdfMap.set(log.doc_id, {
        id: log.doc_id,
        name: nextName && nextName !== log.doc_id ? nextName : (prev.name || log.doc_id)
      });
    });
  }

  function getPdfTitleForDocId(docId) {
    const dashMatch = (dashboardData.all_files || []).find((d) => d && d.id === docId);
    if (dashMatch && dashMatch.title) return String(dashMatch.title).trim();
    const auditMatch = knownAuditPdfMap.get(docId);
    if (auditMatch && auditMatch.name) return String(auditMatch.name).trim();
    return docId || "";
  }

  function getFilteredAuditLogs() {
    const priorityEl = document.getElementById("audit-filter-priority");
    const pdfEl = document.getElementById("audit-filter-pdf");
    const priorityVal = priorityEl ? String(priorityEl.value || "all").trim().toLowerCase() : "all";
    const pdfQuery = pdfEl ? String(pdfEl.value || "").trim().toLowerCase() : "";

    return (auditLogs || []).filter((log) => {
      if (priorityVal && priorityVal !== "all") {
        const logPrio = String(log.priority || "").trim().toLowerCase();
        if (priorityVal === "none") {
          if (logPrio) return false;
        } else if (logPrio !== priorityVal) {
          return false;
        }
      }

      if (pdfQuery) {
        const titleHint = getPdfTitleForDocId(log.doc_id);
        const matchesPdf =
          (log.doc_name && String(log.doc_name).toLowerCase().includes(pdfQuery)) ||
          (log.doc_id && String(log.doc_id).toLowerCase().includes(pdfQuery)) ||
          (log.doc_id_code && String(log.doc_id_code).toLowerCase().includes(pdfQuery)) ||
          (titleHint && titleHint.toLowerCase().includes(pdfQuery));
        if (!matchesPdf) return false;
      }

      return true;
    });
  }

  function applyAuditFilters() {
    renderAuditLogs(getFilteredAuditLogs());
  }

  async function refreshAuditUserFilterOptions() {
    const userSelect = document.getElementById("audit-filter-user");
    if (!userSelect) return;
    try {
      const res = await fetch(`${API_BASE}/api/auth/employees`);
      if (!res.ok) return;
      const data = await res.json();
      const employees = Array.isArray(data.employees) ? data.employees : [];
      if (employees.length === 0) return;

      const prevValue = userSelect.value || "all";
      const seen = new Set(["all"]);
      const options = [`<option value="all">Filter By User ID</option>`];
      employees.forEach((emp) => {
        const key = String(emp.email_id || emp.employee_name || "").trim();
        if (!key || seen.has(key.toLowerCase())) return;
        seen.add(key.toLowerCase());
        const label = `${emp.employee_name} (${emp.designation || "Originator"})`;
        options.push(`<option value="${escapeHtml(key)}">${escapeHtml(label)}</option>`);
      });
      userSelect.innerHTML = options.join("");
      const hasPrev = Array.from(userSelect.options).some((opt) => opt.value === prevValue);
      userSelect.value = hasPrev ? prevValue : "all";
    } catch (err) {
      console.warn("[Audit User Filter Notice]", err);
    }
  }

  async function fetchAuditLogs(roleFilter = "", userFilter = "") {
    try {
      refreshAuditUserFilterOptions();
      let url = `${API_BASE}/api/audit-logs?`;
      if (roleFilter && roleFilter !== "all") url += `role=${encodeURIComponent(roleFilter)}&`;
      if (userFilter && userFilter !== "all") url += `user_id=${encodeURIComponent(userFilter)}&`;
      const res = await fetch(url);
      if (!res.ok) throw new Error("Failed to load audit logs");
      const data = await res.json();
      auditLogs = data.logs || [];
      rememberAuditPdfs(auditLogs);
      applyAuditFilters();
    } catch (err) {
      console.warn("[Audit Logs Warning]", err);
    }
  }

  // ================= CARD RENDERING =================
  function createDocCard(doc, options = { showArrow: true, showDateBadge: false }) {
    const card = document.createElement("div");
    card.className = "dash-doc-card";
    card.setAttribute("data-doc-id", doc.id);
    card.setAttribute("data-priority", doc.priority || "");

    const thumbSrc = doc.thumbnail_url || `${API_BASE}/api/thumbnail/${encodeURIComponent(doc.id)}/1`;

    let actionRightHtml = "";
    if (options.showArrow) {
      actionRightHtml = `
        <button class="dash-card-arrow-btn" aria-label="Open document details" title="View Details">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <line x1="5" y1="12" x2="19" y2="12"></line>
            <polyline points="12 5 19 12 12 19"></polyline>
          </svg>
        </button>
      `;
    } else if (options.showDateBadge) {
      const parts = (doc.date_badge || "24 Nov").split(" ");
      const day = parts[0] || "24";
      const month = parts[1] || "Nov";
      actionRightHtml = `
        <div class="dash-card-date-badge">
          <span>${day}</span>
          <span>${month}</span>
        </div>
      `;
    }

    card.innerHTML = `
      <div class="dash-card-thumb-wrap">
        <img class="dash-card-thumb-img" src="${thumbSrc}" alt="${doc.title || doc.id}" />
      </div>
      <div class="dash-card-info-wrap">
        <div class="dash-card-text-col">
          <div class="dash-card-title-row">
            <h4 class="dash-card-title">${doc.title || doc.id}</h4>
            <span class="dash-card-pages">${doc.pages || 1} pages</span>
          </div>
          <p class="dash-card-sub">${doc.doc_id_code || `Document ID - ${doc.id}`}</p>
          <p class="dash-card-rev">${doc.revision || `Revision Number - 2`}</p>
        </div>
        ${actionRightHtml}
      </div>
    `;

    const thumbImg = card.querySelector(".dash-card-thumb-img");
    if (thumbImg) {
      thumbImg.addEventListener("error", () => {
        thumbImg.src = DEFAULT_THUMB_SVG;
      }, { once: true });
    }

    card.addEventListener("click", () => {
      openDetailsModal(doc);
    });

    return card;
  }

  function renderRecentCards(files) {
    const container = document.getElementById("dash-recent-files-grid");
    if (!container) return;
    container.innerHTML = "";
    const list = files && files.length > 0 ? files.slice(0, 6) : [];
    if (list.length === 0) {
      container.innerHTML = `<div class="dash-empty-state" style="grid-column: 1 / -1; padding: 28px 16px; text-align: center; color: #64748b; font-size: 14px; background: rgba(15, 23, 42, 0.4); border-radius: 12px; border: 1px dashed rgba(51, 65, 85, 0.4);">No recent P&amp;ID files yet. Imported drawings will appear here.</div>`;
      return;
    }
    list.forEach((doc) => {
      container.appendChild(createDocCard(doc, { showArrow: true }));
    });
  }

  function renderHomeCards(files) {
    const container = document.getElementById("dash-all-files-grid");
    const countBadge = document.getElementById("dash-search-count");
    if (!container) return;
    container.innerHTML = "";

    const list = files || [];
    if (countBadge) {
      countBadge.textContent = `${list.length} matches found`;
    }

    if (list.length === 0) {
      container.innerHTML = `<div class="dash-empty-state" style="grid-column: 1 / -1; padding: 48px 16px; text-align: center; color: #64748b; font-size: 14px; background: rgba(15, 23, 42, 0.4); border-radius: 12px; border: 1px dashed rgba(51, 65, 85, 0.4);">No imported P&amp;ID drawings found. Click the &ldquo;Import&rdquo; button to import a PDF drawing.</div>`;
      return;
    }

    list.forEach((doc) => {
      container.appendChild(createDocCard(doc, { showArrow: true }));
    });
  }

  function renderCardGridSection(containerId, items, emptyMsg, cardOptions = { showDateBadge: true }) {
    const el = document.getElementById(containerId);
    if (!el) return;
    el.innerHTML = "";
    const list = items || [];
    if (list.length === 0) {
      el.innerHTML = `<div class="dash-empty-state" style="grid-column: 1 / -1; padding: 28px 16px; text-align: center; color: #64748b; font-size: 14px; background: rgba(15, 23, 42, 0.4); border-radius: 12px; border: 1px dashed rgba(51, 65, 85, 0.4);">${emptyMsg}</div>`;
      return;
    }
    list.forEach((doc) => el.appendChild(createDocCard(doc, cardOptions)));
  }

  function renderStatusCards() {
    const reviewerMode = isReviewerRole();
    const managerMode = isManagerRole();

    const origStatusGroup = document.getElementById("dash-status-originator-group");
    const revwStatusGroup = document.getElementById("dash-status-reviewer-group");
    const mgrStatusGroup = document.getElementById("dash-status-manager-group");
    if (origStatusGroup) origStatusGroup.classList.toggle("hidden", reviewerMode || managerMode);
    if (revwStatusGroup) revwStatusGroup.classList.toggle("hidden", !reviewerMode);
    if (mgrStatusGroup) mgrStatusGroup.classList.toggle("hidden", !managerMode);

    let sections;
    if (managerMode) {
      sections = [
        { id: "dash-pending-approval-grid", items: dashboardData.pending_approval || [], emptyMsg: "No documents pending approval from Reviewer." },
        { id: "dash-approved-grid", items: dashboardData.approved || [], emptyMsg: "No documents approved by Manager yet." }
      ];
    } else if (reviewerMode) {
      sections = [
        { id: "dash-unopened-grid", items: dashboardData.unopened_documents || [], emptyMsg: "No unopened documents waiting for review." },
        { id: "dash-reviewed-not-submitted-grid", items: dashboardData.reviewed_not_submitted || [], emptyMsg: "No reviewed documents pending submission to Manager." },
        { id: "dash-reviewed-submitted-grid", items: dashboardData.reviewed_and_submitted || [], emptyMsg: "No reviewed documents submitted to Manager yet." }
      ];
    } else {
      sections = [
        { id: "dash-not-submitted-grid", items: dashboardData.not_submitted || [], emptyMsg: "No unsubmitted documents." },
        { id: "dash-submitted-grid", items: dashboardData.submitted || [], emptyMsg: "No submitted documents." }
      ];
    }

    sections.forEach(({ id, items, emptyMsg }) => {
      renderCardGridSection(id, items, emptyMsg, { showDateBadge: true });
    });
  }

  // ================= AUDIT LOG RENDERING =================
  function getActionIconSvg(action) {
    const act = (action || "").toUpperCase();
    if (act === "WITHDRAWN") {
      // Curved arrow back (undo)
      return `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#f43f5e" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 14 4 9 9 4"></polyline><path d="M20 20v-7a4 4 0 0 0-4-4H4"></path></svg>`;
    }
    if (act === "SENT_BACK") {
      // Square with return/edit arrow (Ref Screenshot 4 Row 2)
      return `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fbbf24" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg>`;
    }
    if (act === "REVIEW_STARTED") {
      // Eye / opened for review icon
      return `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>`;
    }
    if (act === "SUBMITTED" || act === "RESUBMITTED") {
      // Paper plane / Send arrow
      return `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>`;
    }
    if (act === "IMPORTED" || act === "UPLOADED" || act === "INITIAL_CHECK") {
      // Download tray / import icon
      return `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>`;
    }
    if (act === "APPROVED") {
      // Checkmark in circle
      return `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#10b981" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>`;
    }
    // Default reply / arrow
    return `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#a855f7" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 14 4 9 9 4"></polyline><path d="M20 20v-7a4 4 0 0 0-4-4H4"></path></svg>`;
  }

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function createPriorityPillHtml(priority) {
    const norm = String(priority || "").trim().toLowerCase();
    if (norm === "low") {
      return `<span class="priority-pill priority-low"><span class="priority-dot" aria-hidden="true"></span>Low</span>`;
    }
    if (norm === "medium") {
      return `<span class="priority-pill priority-medium"><span class="priority-dot" aria-hidden="true"></span>Medium</span>`;
    }
    if (norm === "high") {
      return `<span class="priority-pill priority-high"><span class="priority-dot" aria-hidden="true"></span>High</span>`;
    }
    return `<span class="priority-pill priority-none">Not Set</span>`;
  }

  function renderAuditLogs(logs) {
    const container = document.getElementById("audit-log-list-container");
    if (!container) return;
    container.innerHTML = "";

    if (!logs || logs.length === 0) {
      const hasClientFilter =
        (document.getElementById("audit-filter-priority")?.value || "all") !== "all" ||
        Boolean((document.getElementById("audit-filter-pdf")?.value || "").trim());
      const emptyMsg = hasClientFilter
        ? "No audit records match the selected priority level or PDF name filter."
        : "No audit records found. Workflow actions (Import, Submit, Withdraw, Approve) will appear here.";
      container.innerHTML = `<div style="padding: 48px 16px; text-align: center; color: #64748b; font-size: 14px; background: rgba(15, 23, 42, 0.4); border-radius: 12px; border: 1px dashed rgba(51, 65, 85, 0.4);">${emptyMsg}</div>`;
      return;
    }

    logs.forEach((log) => {
      const card = document.createElement("div");
      card.className = "audit-row-card";

      const iconSvg = getActionIconSvg(log.action);
      const actionText = log.action_text || `was ${log.action} by`;
      const docTitle = log.doc_name || log.doc_id;
      const pages = log.pages || 7;
      const userEmail = log.action_by?.email || "Dhanush@company.com";
      const userRole = log.action_by?.role || "Originator";
      const dirText = log.direction || (log.action === "WITHDRAWN" ? "From Reviewer" : "To Reviewer");
      const comments = log.comments || `Comments : "${log.raw_comments || "Action logged"}"`;
      const priorityBadgeHtml = createPriorityPillHtml(log.priority);
      const dateDisp = log.date_display || "26th January 2026";
      const timeDisp = log.time_display || "21 : 58 : 27";

      card.innerHTML = `
        <div class="audit-col-icon">${iconSvg}</div>
        <div class="audit-col-doc">
          <div class="audit-doc-title">${escapeHtml(docTitle)} <span style="font-size:10px;color:#94a3b8;font-weight:400;">${escapeHtml(pages)} pages</span></div>
          <div class="audit-doc-sub">${escapeHtml(log.doc_id_code || `Document ID - ${log.doc_id}`)}</div>
          <div class="audit-doc-sub">${escapeHtml(log.revision || "Revision Number - 2")}</div>
        </div>
        <div class="audit-sep"></div>
        <div class="audit-col-action">${escapeHtml(actionText)}</div>
        <div class="audit-sep"></div>
        <div class="audit-col-user">
          <span class="audit-user-email">${escapeHtml(userEmail)}</span>
          <span class="audit-user-role">&rarr; ${escapeHtml(userRole)}</span>
        </div>
        <div class="audit-sep"></div>
        <div class="audit-col-dir">${escapeHtml(dirText)}</div>
        <div class="audit-sep"></div>
        <div class="audit-col-comments" title="${escapeHtml(comments)}">
          <div class="audit-comments-text">${escapeHtml(comments)}</div>
          <div class="audit-priority-row">
            <span class="audit-priority-label">Priority :</span>
            ${priorityBadgeHtml}
          </div>
        </div>
        <div class="audit-sep"></div>
        <div class="audit-col-time">
          <span>${escapeHtml(dateDisp)}</span>
          <span class="audit-time-val">${escapeHtml(timeDisp)}</span>
        </div>
      `;

      container.appendChild(card);
    });
  }

  // ================= P&ID INFO / ACTION MODAL =================
  function openDetailsModal(doc) {
    currentDocSelected = doc;
    const modal = document.getElementById("dash-doc-modal");
    if (!modal) return;

    // Header info
    document.getElementById("modal-doc-title").innerHTML = `${escapeHtml(doc.title || doc.id)} <small>${escapeHtml(doc.pages || 1)} pages</small>`;
    document.getElementById("modal-doc-sub").textContent = doc.doc_id_code || `Document ID - ${doc.id}`;

    // Left column
    document.getElementById("modal-meta-originator").textContent = doc.originator_name || "John Doe";
    document.getElementById("modal-meta-reviewer").textContent = doc.reviewer_name || "Jane Dylan";
    document.getElementById("modal-meta-manager").textContent = doc.manager_name || "Jessica Dorothy";
    document.getElementById("modal-meta-docid").textContent = doc.id;
    document.getElementById("modal-meta-revision").textContent = doc.raw_rev || "REV_01";
    const priorityEl = document.getElementById("modal-meta-priority");
    if (priorityEl) {
      priorityEl.innerHTML = createPriorityPillHtml(doc.priority);
    }

    // Right column (Role-aware: Originator, Reviewer, Manager Ref Screenshot 1)
    const reviewerMode = isReviewerRole();
    const managerMode = isManagerRole();
    const reviewerLabel = document.getElementById("modal-reviewer-label");
    const actionBtn = document.getElementById("modal-withdraw-btn");

    if (managerMode) {
      if (reviewerLabel) {
        reviewerLabel.textContent = `Submitted By [ ${doc.reviewer_name || "Reviewer"} ]`;
      }
      document.getElementById("modal-status-text").textContent =
        doc.status_label || (doc.manager_bucket === "approved" ? "Status - Approved by Manager" : "Status - Pending Approval");
      if (actionBtn) {
        if (doc.stage === "manager" && doc.raw_status !== "APPROVED") {
          actionBtn.disabled = false;
          actionBtn.style.opacity = "1";
          actionBtn.style.pointerEvents = "auto";
          actionBtn.textContent = "Send Back to Reviewer";
        } else if (doc.raw_status === "APPROVED" || doc.stage === "completed") {
          actionBtn.disabled = true;
          actionBtn.style.opacity = "0.6";
          actionBtn.textContent = "Already Approved";
        } else {
          actionBtn.disabled = true;
          actionBtn.style.opacity = "0.6";
          actionBtn.textContent = "Sent Back to Reviewer";
        }
      }
    } else if (reviewerMode) {
      if (reviewerLabel) {
        reviewerLabel.textContent = `Submitted By [ ${doc.originator_name || "Originator"} ]`;
      }
      document.getElementById("modal-status-text").textContent = doc.status_label || "Status - Unopened";
      if (actionBtn) {
        if (doc.stage === "reviewer") {
          actionBtn.disabled = false;
          actionBtn.style.opacity = "1";
          actionBtn.style.pointerEvents = "auto";
          actionBtn.textContent = "Send Back to Originator";
        } else if (doc.stage === "sent_back" || doc.stage === "originator") {
          actionBtn.disabled = true;
          actionBtn.style.opacity = "0.6";
          actionBtn.textContent = "Already Sent Back";
        } else {
          actionBtn.disabled = true;
          actionBtn.style.opacity = "0.55";
          actionBtn.textContent = "Submitted to Manager";
        }
      }
    } else {
      if (reviewerLabel) {
        reviewerLabel.textContent = `Submitted To [ ${doc.reviewer_name || "Reviewer"} ]`;
      }
      document.getElementById("modal-status-text").textContent = doc.status_label || (doc.status === "Submitted" ? "Status - Submitted to Reviewer" : "Status - Not Viewed Yet");

      if (actionBtn) {
        if (doc.stage === "submitted_to_reviewer" || doc.status === "Submitted") {
          actionBtn.disabled = false;
          actionBtn.style.opacity = "1";
          actionBtn.style.pointerEvents = "auto";
          actionBtn.textContent = "Withdraw From Reviewer";
        } else if (doc.stage === "withdrawn") {
          actionBtn.disabled = true;
          actionBtn.style.opacity = "0.6";
          actionBtn.textContent = "Already Withdrawn";
        } else {
          actionBtn.disabled = true;
          actionBtn.style.opacity = "0.5";
          actionBtn.textContent = "Not Submitted Yet";
        }
      }
    }

    modal.classList.remove("hidden");
  }

  function closeDetailsModal() {
    const modal = document.getElementById("dash-doc-modal");
    if (modal) modal.classList.add("hidden");
    currentDocSelected = null;
  }

  async function handleWithdrawDocument() {
    if (!currentDocSelected) return;
    const docId = currentDocSelected.id;
    const user = getLoggedInUser();

    const withdrawBtn = document.getElementById("modal-withdraw-btn");
    if (withdrawBtn) {
      withdrawBtn.disabled = true;
      withdrawBtn.textContent = "Withdrawing...";
    }

    try {
      const res = await fetch(`${API_BASE}/api/document/${encodeURIComponent(docId)}/withdraw_from_reviewer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          doc_id: docId,
          user_name: user.name || "Dhanush",
          email: user.email || "Dhanush@company.com",
          reviewer_name: currentDocSelected.reviewer_name || "Jane Dylan",
          reason: "Withdrawn by Originator for corrections",
          comments: "Withdrawn from Reviewer"
        })
      });

      if (!res.ok) {
        throw new Error("Withdrawal failed on server");
      }

      const resData = await res.json();
      showToast(`✓ Document '${docId}' has been withdrawn from Reviewer.`, "success");

      // Update current card status
      currentDocSelected.stage = "withdrawn";
      currentDocSelected.status = "Not Submitted";
      currentDocSelected.status_label = "Status - Withdrawn from Reviewer";

      document.getElementById("modal-status-text").textContent = "Status - Withdrawn from Reviewer";
      if (withdrawBtn) {
        withdrawBtn.disabled = true;
        withdrawBtn.style.opacity = "0.6";
        withdrawBtn.textContent = "Already Withdrawn";
      }

      // Re-fetch dashboard data & audit logs
      await fetchDashboardData();
      await fetchAuditLogs();
    } catch (err) {
      console.error("[Withdraw Error]", err);
      showToast(`✗ Could not withdraw: ${err.message}`, "error");
      if (withdrawBtn) {
        withdrawBtn.disabled = false;
        withdrawBtn.textContent = "Withdraw From Reviewer";
      }
    }
  }

  async function executeSendBackAction({
    endpointPath,
    role,
    defaultName,
    defaultEmail,
    reason,
    comments,
    successToastMsg,
    modalStatusText,
    defaultBtnText
  }) {
    if (!currentDocSelected) return;
    const docId = currentDocSelected.id;
    const user = getLoggedInUser() || {};

    let finalComments = comments;
    let finalPriority = currentDocSelected.priority || undefined;
    if (typeof window.openWorkflowProceedModal === "function") {
      const proceedResult = await window.openWorkflowProceedModal({
        docId,
        docName: currentDocSelected.title || docId,
        pages: currentDocSelected.pages || "",
        defaultPriority: currentDocSelected.priority || ""
      });
      if (!proceedResult) return;
      finalComments = proceedResult.comments || comments;
      finalPriority = proceedResult.priority || finalPriority;
    }

    const actionBtn = document.getElementById("modal-withdraw-btn");
    if (actionBtn) {
      actionBtn.disabled = true;
      actionBtn.textContent = "Sending Back...";
    }

    try {
      const res = await fetch(`${API_BASE}/api/document/${encodeURIComponent(docId)}/${endpointPath}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          doc_id: docId,
          user_name: user.name || defaultName,
          email: user.email || defaultEmail,
          reviewer_name: currentDocSelected.reviewer_name || "Vishal",
          role,
          revision: currentDocSelected.raw_rev || "00",
          reason,
          comments: finalComments,
          priority: finalPriority
        })
      });

      if (!res.ok) {
        if (res.status === 404) {
          throw new Error(`Endpoint '/api/document/.../${endpointPath}' not found on running server. Please restart 'python server.py'.`);
        }
        throw new Error(`Send back failed on server (HTTP ${res.status})`);
      }

      if (finalPriority) {
        currentDocSelected.priority = finalPriority;
        const priorityEl = document.getElementById("modal-meta-priority");
        if (priorityEl) {
          priorityEl.innerHTML = createPriorityPillHtml(finalPriority);
        }
      }

      showToast(successToastMsg(docId), "success");
      document.getElementById("modal-status-text").textContent = modalStatusText;
      if (actionBtn) {
        actionBtn.disabled = true;
        actionBtn.style.opacity = "0.6";
        actionBtn.textContent = "Already Sent Back";
      }

      await fetchDashboardData();
      await fetchAuditLogs();
      setTimeout(() => closeDetailsModal(), 450);
    } catch (err) {
      console.error("[Send Back Error]", err);
      showToast(`✗ Could not send back: ${err.message}`, "error");
      if (actionBtn) {
        actionBtn.disabled = false;
        actionBtn.textContent = defaultBtnText;
      }
    }
  }

  async function handleSendBackDocument() {
    return executeSendBackAction({
      endpointPath: "send_back_to_originator",
      role: "Reviewer",
      defaultName: "Vishal",
      defaultEmail: "Vishal@company.com",
      reason: "Sent back to Originator for corrections",
      comments: "Sent back to Originator by Reviewer.",
      successToastMsg: (docId) => `✓ Document '${docId}' has been sent back to Originator.`,
      modalStatusText: "Status - Sent Back to Originator",
      defaultBtnText: "Send Back to Originator"
    });
  }

  async function handleSendBackToReviewer() {
    return executeSendBackAction({
      endpointPath: "send_back_to_reviewer",
      role: "Manager",
      defaultName: "Suganya",
      defaultEmail: "Suganya@company.com",
      reason: "Sent back to Reviewer for further review",
      comments: "Sent back to Reviewer by Manager.",
      successToastMsg: (docId) => `✓ Document '${docId}' has been sent back to Reviewer.`,
      modalStatusText: "Status - Sent Back to Reviewer",
      defaultBtnText: "Send Back to Reviewer"
    });
  }

  async function markReviewStartedIfNeeded(doc) {
    if (!doc || !isReviewerRole()) return;
    if (doc.stage !== "reviewer" || doc.reviewer_bucket === "reviewed_and_submitted") return;
    const user = getLoggedInUser();
    try {
      await fetch(`${API_BASE}/api/document/${encodeURIComponent(doc.id)}/mark_review_started`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          doc_id: doc.id,
          user_name: user.name || "Vishal",
          role: "Reviewer",
          revision: doc.raw_rev || "00",
          comments: "Opened in P&ID Analyser for engineering review"
        })
      });
    } catch (err) {
      console.warn("[Mark Review Started Notice]", err);
    }
  }

  // ================= TAB NAVIGATION =================
  function switchDashboardTab(tabName) {
    activeTab = tabName;

    // Nav button styling
    document.querySelectorAll(".dash-nav-btn").forEach((btn) => {
      btn.classList.remove("active");
    });
    const activeBtn = document.getElementById(`dash-nav-${tabName}`);
    if (activeBtn) activeBtn.classList.add("active");

    // Show/hide sub-pages
    const pageHome = document.getElementById("dash-page-home");
    const pageStatus = document.getElementById("dash-page-status");
    const pageAudit = document.getElementById("dash-page-audit");
    const titleElem = document.getElementById("dash-page-title");
    const user = getLoggedInUser();

    if (pageHome) pageHome.classList.toggle("hidden", tabName !== "home");
    if (pageStatus) pageStatus.classList.toggle("hidden", tabName !== "status");
    if (pageAudit) pageAudit.classList.toggle("hidden", tabName !== "audit");

    // Dynamic Header Title
    if (titleElem) {
      if (tabName === "home") {
        titleElem.textContent = `Welcome Back, ${(user && user.name) || "User"}`;
      } else if (tabName === "status") {
        titleElem.textContent = isManagerRole(user) ? "Approval Dashboard" : "Document Status";
      } else if (tabName === "audit") {
        titleElem.textContent = "Audit Log";
      }
    }
  }

  // ================= SETUP EVENT LISTENERS =================
  function setupEventListeners() {
    // 1. Sidebar Nav Buttons
    const btnHome = document.getElementById("dash-nav-home");
    const btnStatus = document.getElementById("dash-nav-status");
    const btnAudit = document.getElementById("dash-nav-audit");
    const btnPID = document.getElementById("dash-nav-pid");

    if (btnHome) btnHome.addEventListener("click", () => switchDashboardTab("home"));
    if (btnStatus) btnStatus.addEventListener("click", () => switchDashboardTab("status"));
    if (btnAudit) btnAudit.addEventListener("click", () => switchDashboardTab("audit"));
    if (btnPID) {
      btnPID.addEventListener("click", () => {
        hideDashboardAndOpenPID();
      });
    }

    // 2. Search Menu input in Home screen
    const searchInput = document.getElementById("dash-search-input");
    if (searchInput) {
      searchInput.addEventListener("input", (e) => {
        const query = (e.target.value || "").trim().toLowerCase();
        if (!query) {
          renderHomeCards(dashboardData.all_files);
          return;
        }
        const filtered = (dashboardData.all_files || []).filter((doc) => {
          return (
            (doc.title && doc.title.toLowerCase().includes(query)) ||
            (doc.id && doc.id.toLowerCase().includes(query)) ||
            (doc.doc_id_code && doc.doc_id_code.toLowerCase().includes(query))
          );
        });
        renderHomeCards(filtered);
      });
    }

    // 3. Audit Log Filters (Role, User ID, Priority Level, and PDF Name Search w/ Suggestions)
    const roleSelect = document.getElementById("audit-filter-role");
    const userSelect = document.getElementById("audit-filter-user");
    const prioritySelect = document.getElementById("audit-filter-priority");
    const pdfSearchWrap = document.getElementById("audit-pdf-search-wrap");
    const pdfInput = document.getElementById("audit-filter-pdf");
    const pdfClearBtn = document.getElementById("audit-filter-pdf-clear");
    const pdfSuggestionsEl = document.getElementById("audit-pdf-suggestions");
    let activeSuggestionIdx = -1;

    function buildPdfSuggestionEntries() {
      const byId = new Map();
      (dashboardData.all_files || []).forEach((doc) => {
        if (!doc || !doc.id) return;
        const name = String(doc.title || doc.id).trim();
        byId.set(doc.id, { id: doc.id, name: name || doc.id });
      });
      knownAuditPdfMap.forEach((item, docId) => {
        if (!byId.has(docId)) {
          byId.set(docId, { id: docId, name: item.name || docId });
        }
      });
      (auditLogs || []).forEach((log) => {
        if (!log || !log.doc_id) return;
        if (!byId.has(log.doc_id)) {
          byId.set(log.doc_id, { id: log.doc_id, name: (log.doc_name || log.doc_id).trim() });
        }
      });

      const entries = Array.from(byId.values());
      const nameCounts = new Map();
      entries.forEach((e) => {
        const k = e.name.toLowerCase();
        nameCounts.set(k, (nameCounts.get(k) || 0) + 1);
      });

      return entries
        .map((e) => ({
          id: e.id,
          name: e.name,
          selectValue: (nameCounts.get(e.name.toLowerCase()) || 0) > 1 ? e.id : e.name
        }))
        .sort((a, b) => a.name.localeCompare(b.name));
    }

    function syncPdfClearBtn() {
      if (!pdfClearBtn || !pdfInput) return;
      pdfClearBtn.classList.toggle("hidden", !pdfInput.value.trim());
    }

    function closePdfSuggestions() {
      activeSuggestionIdx = -1;
      if (pdfSuggestionsEl) pdfSuggestionsEl.classList.add("hidden");
      if (pdfInput) pdfInput.setAttribute("aria-expanded", "false");
    }

    function selectPdfSuggestion(value) {
      if (!pdfInput) return;
      pdfInput.value = value;
      syncPdfClearBtn();
      closePdfSuggestions();
      applyAuditFilters();
    }

    function renderPdfSuggestions() {
      if (!pdfSuggestionsEl || !pdfInput) return;
      const q = pdfInput.value.trim().toLowerCase();
      const allEntries = buildPdfSuggestionEntries();
      const matches = q
        ? allEntries.filter(
          (e) => e.name.toLowerCase().includes(q) || e.id.toLowerCase().includes(q)
        )
        : allEntries;

      if (matches.length === 0) {
        pdfSuggestionsEl.innerHTML = `<div class="audit-pdf-suggestion-empty">No matching P&amp;ID PDFs found</div>`;
        pdfSuggestionsEl.classList.remove("hidden");
        pdfInput.setAttribute("aria-expanded", "true");
        activeSuggestionIdx = -1;
        return;
      }

      pdfSuggestionsEl.innerHTML = matches
        .map((entry, idx) => {
          const showSubId = entry.name.toLowerCase() !== entry.id.toLowerCase();
          return `
            <button type="button" role="option" class="audit-pdf-suggestion-item${idx === activeSuggestionIdx ? " is-active" : ""}" data-select-value="${escapeHtml(entry.selectValue)}" data-doc-id="${escapeHtml(entry.id)}">
              <span class="audit-pdf-sug-name">${escapeHtml(entry.name)}</span>
              ${showSubId ? `<span class="audit-pdf-sug-id">Document ID - ${escapeHtml(entry.id)}</span>` : ""}
            </button>
          `;
        })
        .join("");
      pdfSuggestionsEl.classList.remove("hidden");
      pdfInput.setAttribute("aria-expanded", "true");
    }

    function updateActiveSuggestionHighlight() {
      if (!pdfSuggestionsEl) return;
      const items = Array.from(pdfSuggestionsEl.querySelectorAll(".audit-pdf-suggestion-item"));
      items.forEach((btn, idx) => {
        btn.classList.toggle("is-active", idx === activeSuggestionIdx);
      });
      if (activeSuggestionIdx >= 0 && items[activeSuggestionIdx]) {
        items[activeSuggestionIdx].scrollIntoView({ block: "nearest" });
      }
    }

    function triggerAuditFilter() {
      const r = roleSelect ? roleSelect.value : "";
      const u = userSelect ? userSelect.value : "";
      fetchAuditLogs(r, u);
    }

    if (roleSelect) roleSelect.addEventListener("change", triggerAuditFilter);
    if (userSelect) userSelect.addEventListener("change", triggerAuditFilter);
    if (prioritySelect) prioritySelect.addEventListener("change", applyAuditFilters);

    if (pdfInput) {
      pdfInput.addEventListener("focus", () => {
        renderPdfSuggestions();
      });
      pdfInput.addEventListener("click", () => {
        renderPdfSuggestions();
      });
      pdfInput.addEventListener("input", () => {
        activeSuggestionIdx = -1;
        syncPdfClearBtn();
        applyAuditFilters();
        renderPdfSuggestions();
      });
      pdfInput.addEventListener("keydown", (e) => {
        if (!pdfSuggestionsEl || pdfSuggestionsEl.classList.contains("hidden")) {
          if (e.key === "ArrowDown") {
            renderPdfSuggestions();
          }
          return;
        }
        const items = Array.from(pdfSuggestionsEl.querySelectorAll(".audit-pdf-suggestion-item"));
        if (e.key === "ArrowDown" && items.length > 0) {
          e.preventDefault();
          activeSuggestionIdx = (activeSuggestionIdx + 1) % items.length;
          updateActiveSuggestionHighlight();
        } else if (e.key === "ArrowUp" && items.length > 0) {
          e.preventDefault();
          activeSuggestionIdx = activeSuggestionIdx <= 0 ? items.length - 1 : activeSuggestionIdx - 1;
          updateActiveSuggestionHighlight();
        } else if (e.key === "Enter") {
          if (activeSuggestionIdx >= 0 && items[activeSuggestionIdx]) {
            e.preventDefault();
            selectPdfSuggestion(items[activeSuggestionIdx].getAttribute("data-select-value") || "");
          } else {
            closePdfSuggestions();
          }
        } else if (e.key === "Escape") {
          closePdfSuggestions();
        }
      });
    }

    if (pdfSuggestionsEl) {
      pdfSuggestionsEl.addEventListener("mousedown", (e) => {
        const item = e.target.closest(".audit-pdf-suggestion-item");
        if (!item) return;
        e.preventDefault();
        selectPdfSuggestion(item.getAttribute("data-select-value") || "");
      });
    }

    if (pdfClearBtn && pdfInput) {
      pdfClearBtn.addEventListener("click", () => {
        pdfInput.value = "";
        syncPdfClearBtn();
        applyAuditFilters();
        renderPdfSuggestions();
        pdfInput.focus();
      });
    }

    document.addEventListener("click", (e) => {
      if (pdfSearchWrap && !pdfSearchWrap.contains(e.target)) {
        closePdfSuggestions();
      }
    });

    // 4. Modal buttons
    const modalCloseBtn = document.getElementById("modal-close-btn");
    const modalBackdrop = document.getElementById("dash-doc-modal");
    const withdrawBtn = document.getElementById("modal-withdraw-btn");
    const proceedBtn = document.getElementById("modal-proceed-pid-btn");

    if (modalCloseBtn) modalCloseBtn.addEventListener("click", closeDetailsModal);
    if (modalBackdrop) {
      modalBackdrop.addEventListener("click", (e) => {
        if (e.target === modalBackdrop) closeDetailsModal();
      });
    }
    if (withdrawBtn) {
      withdrawBtn.addEventListener("click", () => {
        if (isManagerRole()) {
          handleSendBackToReviewer();
        } else if (isReviewerRole()) {
          handleSendBackDocument();
        } else {
          handleWithdrawDocument();
        }
      });
    }
    if (proceedBtn) {
      proceedBtn.addEventListener("click", async () => {
        if (currentDocSelected) {
          const targetId = currentDocSelected.id;
          await markReviewStartedIfNeeded(currentDocSelected);
          hideDashboardAndOpenPID(targetId);
        } else {
          hideDashboardAndOpenPID();
        }
      });
    }

    // 5. Logout Button
    const logoutBtn = document.getElementById("dash-logout-btn");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", (e) => {
        e.preventDefault();
        resetDashboardState();
        if (typeof window.performOptimesLogout === "function") {
          window.performOptimesLogout();
          return;
        }
        try {
          localStorage.removeItem("optimes_auth_user");
          sessionStorage.clear();
        } catch (err) { }
        const loginView = document.getElementById("view-login");
        if (loginView) {
          loginView.classList.remove("hidden");
          loginView.style.display = "flex";
        }
        document.body.removeAttribute("data-role");
        window.location.replace(window.location.origin + window.location.pathname);
      });
    }

    // 6. Hook into Top Nav "Dashboard" shortcut if present in main view
    const navDashboardBtn = document.getElementById("nav-dashboard-btn");
    if (navDashboardBtn) {
      navDashboardBtn.addEventListener("click", showDashboard);
    }
  }

  // Initialize on DOM load
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => {
      setupEventListeners();
    });
  } else {
    setupEventListeners();
  }
})();
