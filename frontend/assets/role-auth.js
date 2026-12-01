/**
 * OptiMES P&ID Hierarchical Role-Based Access Control & Navigation
 * Roles: Originator, Reviewer, Manager
 */

(function initRoleAuth() {
  const ROLES = {
    Originator: { username: "Originator", role: "Originator", displayName: "Originator : Vishal. R", name: "Vishal. R", canImport: true, canApprove: false },
    Reviewer: { username: "Reviewer", role: "Reviewer", displayName: "Reviewer : Jane Doe", name: "Jane Doe", canImport: false, canApprove: false },
    Manager: { username: "Manager", role: "Manager", displayName: "Manager : Jaden Doe", name: "Jaden Doe", canImport: false, canApprove: true }
  };

  const API_BASE = window.location.protocol.startsWith("http") ? "" : "http://127.0.0.1:7500";

  // State
  let currentUser = null;
  let workflowMode = "forward"; // 'forward' | 'sendback' (Reviewer & Manager toggle)
  let currentDocWorkflowStage = "draft";
  let originatorFiles = {
    p_and_id: null,
    datasheet: null,
    checklist: null
  };

  // Toast notification utility (accessible across all modules & globally)
  function showToast(msg, type = "info", duration = 3800) {
    try {
      console.log(`[Toast ${type}] ${msg}`);
      let container = document.getElementById("toast-container");
      if (!container) {
        container = document.createElement("div");
        container.id = "toast-container";
        container.className = "toast-container";
        document.body.appendChild(container);
      }
      const toast = document.createElement("div");
      toast.className = `optimes-alert-toast toast-${type}`;
      toast.innerHTML = `<span>${msg}</span>`;
      container.appendChild(toast);
      setTimeout(() => {
        if (toast.parentElement) toast.remove();
      }, duration);
    } catch (e) {
      console.log(`[Toast Fallback ${type}] ${msg}`);
    }
  }
  window.showToast = showToast;

  function getQueryParam(key) {
    const params = new URLSearchParams(window.location.search);
    return params.get(key);
  }

  function clearAuthStorage() {
    currentUser = null;
    try {
      localStorage.removeItem("optimes_auth_user");
    } catch (e) {}
    try {
      sessionStorage.removeItem("optimes_user_role");
      sessionStorage.removeItem("optimes_user_name");
      sessionStorage.removeItem("optimes_employee_name");
      sessionStorage.removeItem("optimes_employee_email");
      sessionStorage.clear();
    } catch (e) {}
  }

  function isValidRole(role) {
    if (typeof role !== "string") return false;
    const normalized = role.trim().toLowerCase();
    return normalized === "originator" || normalized === "reviewer" || normalized === "manager";
  }

  function getStoredUser() {
    const roleOverride = getQueryParam("role");
    const logoutParam = getQueryParam("logout");
    if (logoutParam === "true" || logoutParam === "1" || (roleOverride && roleOverride.toLowerCase() === "login")) {
      clearAuthStorage();
      try {
        window.history.replaceState({}, document.title, window.location.pathname);
      } catch (e) {}
      return null;
    }
    if (roleOverride) {
      const lower = roleOverride.toLowerCase();
      if (lower === "originator") return ROLES.Originator;
      if (lower === "reviewer") return ROLES.Reviewer;
      if (lower === "manager") return ROLES.Manager;
    }
    try {
      const stored = localStorage.getItem("optimes_auth_user");
      if (!stored) return null;
      const parsed = JSON.parse(stored);
      if (!parsed || !isValidRole(parsed.role)) {
        localStorage.removeItem("optimes_auth_user");
        return null;
      }
      return parsed;
    } catch (e) {
      return null;
    }
  }

  function saveUser(user) {
    currentUser = user;
    if (user && isValidRole(user.role)) {
      localStorage.setItem("optimes_auth_user", JSON.stringify(user));
      try {
        sessionStorage.setItem("optimes_user_role", user.role.toLowerCase());
        sessionStorage.setItem("optimes_user_name", user.displayName || user.name || user.username || user.role);
        sessionStorage.setItem("optimes_employee_name", user.name || user.username || user.role);
        sessionStorage.setItem("optimes_employee_email", user.email || "");
      } catch (e) {}
    } else {
      clearAuthStorage();
    }
  }

  function performLogout() {
    clearAuthStorage();
    if (typeof window.resetDashboardState === "function") {
      try {
        window.resetDashboardState();
      } catch (e) {}
    }
    applyRoleView(null);

    const usernameInput = document.getElementById("login-username-input");
    const passwordInput = document.getElementById("login-password-input");
    const alertBox = document.getElementById("login-alert");
    if (usernameInput) usernameInput.value = "";
    if (passwordInput) {
      passwordInput.value = "";
      passwordInput.setAttribute("type", "password");
    }
    if (alertBox) {
      alertBox.textContent = "";
      alertBox.classList.add("hidden");
    }

    // Restart website cleanly from the login page across all roles (Originator, Reviewer, Manager)
    const cleanUrl = window.location.origin + window.location.pathname;
    window.location.replace(cleanUrl);
  }
  window.performOptimesLogout = performLogout;

  function applyRoleView(user) {
    const viewLogin = document.getElementById("view-login");
    const viewOriginator = document.getElementById("view-originator");
    const viewDashboard = document.getElementById("view-originator-dashboard");
    const topNav = document.getElementById("top-nav");
    const appWorkspace = document.getElementById("app-workspace");
    const viewValModal = document.getElementById("validation-modal-overlay");
    const modalIds = [
      "dash-doc-modal",
      "import-modal-overlay",
      "bom-category-modal",
      "validation-modal-overlay",
      "revision-checker-modal"
    ];
    const navImportBtn = document.getElementById("nav-import-btn");
    const navApproveBtn = document.getElementById("nav-approve-btn");
    const navUserRoleBadge = document.getElementById("nav-user-role-badge");

    if (!user || !isValidRole(user.role)) {
      // 1. Not logged in -> Show Login View & hide all app/dashboard views
      currentUser = null;
      document.body.removeAttribute("data-role");
      if (viewDashboard) {
        viewDashboard.classList.add("hidden");
        viewDashboard.style.display = "none";
      }
      if (viewOriginator) {
        viewOriginator.classList.add("hidden");
        viewOriginator.style.display = "none";
      }
      if (topNav) {
        topNav.classList.add("hidden");
        topNav.style.display = "none";
      }
      if (appWorkspace) {
        appWorkspace.classList.add("hidden");
        appWorkspace.style.display = "none";
      }
      if (viewValModal) {
        viewValModal.classList.add("hidden");
      }
      modalIds.forEach((id) => {
        const el = document.getElementById(id);
        if (el) {
          el.classList.add("hidden");
          if (el.style && el.style.display && el.style.display !== "none") {
            el.style.display = "none";
          }
        }
      });
      if (viewLogin) {
        viewLogin.classList.remove("hidden");
        viewLogin.style.display = "flex";
      }
      return;
    }

    currentUser = user;
    saveUser(user);

    // Set body role attribute for CSS gating
    document.body.setAttribute("data-role", user.role);

    // Hide login view & ensure originator overlay is hidden
    if (viewLogin) {
      viewLogin.classList.add("hidden");
      viewLogin.style.display = "none";
    }
    if (viewOriginator) {
      viewOriginator.classList.add("hidden");
      viewOriginator.style.display = "none";
    }

    // Configure Import and Dashboard buttons
    const navDashboardBtn = document.getElementById("nav-dashboard-btn");
    if (navDashboardBtn) {
      if (user.role === "Originator" || user.role === "Reviewer" || user.role === "Manager") {
        navDashboardBtn.style.display = "inline-flex";
        navDashboardBtn.title = user.role === "Manager"
          ? "Go to Manager Dashboard"
          : user.role === "Reviewer"
          ? "Go to Reviewer Dashboard"
          : "Go to Originator Dashboard";
      } else {
        navDashboardBtn.style.display = "none";
      }
    }

    // Navigation: Redirect Originator, Reviewer, and Manager to their Dashboard on login
    if (user.role === "Originator" || user.role === "Reviewer" || user.role === "Manager") {
      const directDoc = getQueryParam("doc");
      const directApp = getQueryParam("app");
      if (!directDoc && !directApp && typeof window.showOriginatorDashboard === "function") {
        window.showOriginatorDashboard();
      } else if (typeof window.hideOriginatorDashboard === "function") {
        window.hideOriginatorDashboard();
      }
    } else {
      if (typeof window.hideOriginatorDashboard === "function") {
        window.hideOriginatorDashboard();
      } else {
        if (viewDashboard) {
          viewDashboard.classList.add("hidden");
          viewDashboard.style.display = "none";
        }
        if (topNav) {
          topNav.classList.remove("hidden");
          topNav.style.display = "";
        }
        if (appWorkspace) {
          appWorkspace.classList.remove("hidden");
          appWorkspace.style.display = "";
        }
      }
    }

    if (navImportBtn) {
      if (user.role === "Originator") {
        navImportBtn.style.display = "inline-flex";
        navImportBtn.classList.remove("hidden");
        navImportBtn.removeAttribute("disabled");
      } else {
        navImportBtn.style.display = "none";
        navImportBtn.classList.add("hidden");
      }
    }

    // Legacy Approval Button kept hidden (handled by #nav-workflow-btn)
    if (navApproveBtn) {
      navApproveBtn.style.display = "none";
      navApproveBtn.classList.add("hidden");
    }

    // Update Nav User Badge for all roles
    if (navUserRoleBadge) {
      const icon = user.role === "Manager" ? "👑" : "👤";
      navUserRoleBadge.textContent = `${icon} ${user.displayName || `${user.role} : ${user.name}`}`;
    }

    // Update Header User Profile Card
    const navProfileName = document.getElementById("nav-profile-name");
    const navProfileRole = document.getElementById("nav-profile-role");
    if (navProfileName) {
      navProfileName.textContent = user.name || user.displayName || user.username || user.role;
    }
    if (navProfileRole) {
      navProfileRole.textContent = user.role;
    }

    // Update Header Role-Specific Workflow Action Button & Toggle Switch
    workflowMode = "forward";
    currentDocWorkflowStage = "draft";
    renderWorkflowActionControls();

    // Initialize main P&ID application modules or refresh documents list for active role
    if (typeof window.triggerMainAppInit === "function") {
      window.triggerMainAppInit();
    } else if (typeof window.fetchDocumentsList === "function") {
      window.fetchDocumentsList();
    }

    // Trigger window resize so canvas fits perfectly
    setTimeout(() => {
      window.dispatchEvent(new Event("resize"));
    }, 100);
  }

  function canUseWorkflowToggle(user) {
    return Boolean(user && (user.role === "Reviewer" || user.role === "Manager"));
  }

  function renderWorkflowActionControls() {
    const navWorkflowBtn = document.getElementById("nav-workflow-btn");
    const navWorkflowBtnText = document.getElementById("nav-workflow-btn-text");
    const navToggleBtn = document.getElementById("nav-workflow-toggle-btn");
    if (!navWorkflowBtn) return;

    const allowToggle = canUseWorkflowToggle(currentUser);
    if (!allowToggle) {
      workflowMode = "forward";
    }

    if (navToggleBtn) {
      navToggleBtn.classList.toggle("hidden", !allowToggle);
      navToggleBtn.style.display = allowToggle ? "inline-flex" : "none";
      const isSendBack = allowToggle && workflowMode === "sendback";
      navToggleBtn.classList.toggle("active-sendback", isSendBack);
      navToggleBtn.setAttribute("aria-pressed", isSendBack ? "true" : "false");
      if (currentUser && currentUser.role === "Reviewer") {
        navToggleBtn.title = isSendBack
          ? "Switch back to Submit Document To Manager"
          : "Switch to Send Back Document To Originator";
      } else if (currentUser && currentUser.role === "Manager") {
        navToggleBtn.title = isSendBack
          ? "Switch back to Approve The PDF"
          : "Switch to Send Back Document To Reviewer";
      }
    }

    navWorkflowBtn.classList.remove("submitted", "approved", "sendback-mode");
    navWorkflowBtn.disabled = false;

    if (!currentUser) {
      if (navWorkflowBtnText) navWorkflowBtnText.textContent = "Save & Submit";
      return;
    }

    if (allowToggle && workflowMode === "sendback") {
      navWorkflowBtn.classList.add("sendback-mode");
      if (currentUser.role === "Reviewer") {
        if (navWorkflowBtnText) navWorkflowBtnText.textContent = "Send Back";
        navWorkflowBtn.title = "Send Document Back to Originator";
      } else {
        if (navWorkflowBtnText) navWorkflowBtnText.textContent = "Send Back";
        navWorkflowBtn.title = "Send Document Back to Reviewer";
      }
      return;
    }

    const stage = currentDocWorkflowStage || "draft";
    if (currentUser.role === "Originator") {
      if (stage === "submitted_to_reviewer" || stage === "submitted_to_manager" || stage === "approved") {
        navWorkflowBtn.classList.add("submitted");
        if (navWorkflowBtnText) navWorkflowBtnText.textContent = "Save & Submitted";
      } else {
        if (navWorkflowBtnText) navWorkflowBtnText.textContent = "Save & Submit";
      }
      navWorkflowBtn.title = "Save & Submit Document to Reviewer";
    } else if (currentUser.role === "Reviewer") {
      if (stage === "submitted_to_manager" || stage === "approved") {
        navWorkflowBtn.classList.add("submitted");
        if (navWorkflowBtnText) navWorkflowBtnText.textContent = "Save & Submitted";
      } else {
        if (navWorkflowBtnText) navWorkflowBtnText.textContent = "Save & Submit";
      }
      navWorkflowBtn.title = "Save & Submit Document to Manager";
    } else if (currentUser.role === "Manager") {
      if (stage === "approved") {
        navWorkflowBtn.classList.add("approved");
        navWorkflowBtn.disabled = true;
        if (navWorkflowBtnText) navWorkflowBtnText.innerHTML = "✅ Approved";
      } else {
        if (navWorkflowBtnText) navWorkflowBtnText.innerHTML = "Approve The PDF &#x2705;";
      }
      navWorkflowBtn.title = "Approve The PDF Document";
    } else {
      if (navWorkflowBtnText) navWorkflowBtnText.textContent = "Save & Submit";
    }
  }

  function updateWorkflowButtonForStage(stage) {
    currentDocWorkflowStage = stage || "draft";
    workflowMode = "forward";
    renderWorkflowActionControls();
  }
  window.updateWorkflowButtonForStage = updateWorkflowButtonForStage;

  function setupLoginEvents() {
    const loginForm = document.getElementById("advs-login-form");
    const roleSelect = document.getElementById("login-role-select");
    const usernameInput = document.getElementById("login-username-input");
    const passwordInput = document.getElementById("login-password-input");
    const alertBox = document.getElementById("login-alert");
    const tabLogin = document.getElementById("login-tab-login");
    const tabSignup = document.getElementById("login-tab-signup");

    if (roleSelect && usernameInput) {
      roleSelect.addEventListener("change", (e) => {
        usernameInput.value = e.target.value;
      });
    }

    // Quick fill pills
    document.querySelectorAll(".role-quick-fill").forEach(pill => {
      pill.addEventListener("click", () => {
        const target = pill.getAttribute("data-user");
        if (roleSelect) roleSelect.value = target;
        if (usernameInput) usernameInput.value = target;
        if (passwordInput) passwordInput.value = "123";
        document.querySelectorAll(".role-quick-fill").forEach(p => p.classList.remove("active"));
        pill.classList.add("active");
      });
    });

    const signupForm = document.getElementById("advs-signup-form");
    const signupAlertBox = document.getElementById("signup-alert");
    const formCard = document.querySelector(".login-form-card");
    const welcomeTitle = document.getElementById("login-welcome-title");
    const welcomeSub = document.getElementById("login-welcome-sub");

    function showAuthAlert(el, message, type = "error") {
      if (!el) return;
      el.textContent = message;
      el.classList.remove("hidden", "success");
      if (type === "success") el.classList.add("success");
    }

    function clearAuthAlert(el) {
      if (!el) return;
      el.textContent = "";
      el.classList.add("hidden");
      el.classList.remove("success");
    }

    function switchAuthTab(mode) {
      const isSignup = mode === "signup";
      if (tabLogin) tabLogin.classList.toggle("active", !isSignup);
      if (tabSignup) tabSignup.classList.toggle("active", isSignup);
      if (loginForm) loginForm.classList.toggle("hidden", isSignup);
      if (signupForm) signupForm.classList.toggle("hidden", !isSignup);
      if (formCard) formCard.classList.toggle("signup-active", isSignup);
      if (welcomeTitle) welcomeTitle.textContent = isSignup ? "Create Account" : "Welcome Back";
      if (welcomeSub) {
        welcomeSub.textContent = isSignup
          ? "Enter your employee details to register"
          : "Please enter your credentials";
      }
      clearAuthAlert(alertBox);
      clearAuthAlert(signupAlertBox);
    }

    const signupPasswordInput = document.getElementById("signup-password");
    const pwdChecklistBadge = document.getElementById("pwd-checklist-badge");
    const PASSWORD_RULES = [
      { key: "length", label: "at least 8 characters", test: (v) => v.length >= 8 },
      { key: "upper", label: "an uppercase letter (A-Z)", test: (v) => /[A-Z]/.test(v) },
      { key: "lower", label: "a lowercase letter (a-z)", test: (v) => /[a-z]/.test(v) },
      { key: "number", label: "a number (0-9)", test: (v) => /[0-9]/.test(v) },
      { key: "special", label: "a special character (!@#$...)", test: (v) => /[^A-Za-z0-9\s]/.test(v) }
    ];

    function updatePasswordChecklist(rawPassword, highlightUnmet = false) {
      const val = String(rawPassword || "");
      const unmetLabels = [];
      let metCount = 0;

      PASSWORD_RULES.forEach((rule) => {
        const passed = rule.test(val);
        if (passed) {
          metCount += 1;
        } else {
          unmetLabels.push(rule.label);
        }
        const itemEl = document.querySelector(`[data-pwd-rule="${rule.key}"]`);
        if (itemEl) {
          itemEl.classList.toggle("is-met", passed);
          itemEl.classList.toggle("is-invalid", Boolean(highlightUnmet && !passed));
        }
      });

      if (pwdChecklistBadge) {
        const allMet = metCount === PASSWORD_RULES.length;
        pwdChecklistBadge.textContent = allMet ? "Valid ✓" : `${metCount}/${PASSWORD_RULES.length} met`;
        pwdChecklistBadge.classList.toggle("all-met", allMet);
      }

      return unmetLabels;
    }

    if (signupPasswordInput) {
      signupPasswordInput.addEventListener("input", () => {
        const missing = updatePasswordChecklist(signupPasswordInput.value, false);
        if (missing.length === 0 && signupAlertBox && !signupAlertBox.classList.contains("hidden")) {
          clearAuthAlert(signupAlertBox);
        }
      });
    }

    if (tabSignup) {
      tabSignup.addEventListener("click", () => {
        switchAuthTab("signup");
        updatePasswordChecklist(signupPasswordInput ? signupPasswordInput.value : "", false);
        const empIdInput = document.getElementById("signup-employee-id");
        if (empIdInput) empIdInput.focus();
      });
    }
    if (tabLogin) {
      tabLogin.addEventListener("click", () => {
        switchAuthTab("login");
      });
    }

    function wirePasswordToggle(btnId, inputId, showIconId, hideIconId) {
      const toggleBtn = document.getElementById(btnId);
      const targetInput = document.getElementById(inputId);
      const showIcon = document.getElementById(showIconId);
      const hideIcon = document.getElementById(hideIconId);
      if (!toggleBtn || !targetInput) return;

      toggleBtn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        const isPassword = targetInput.getAttribute("type") === "password";
        targetInput.setAttribute("type", isPassword ? "text" : "password");
        if (showIcon && hideIcon) {
          showIcon.classList.toggle("hidden", isPassword);
          hideIcon.classList.toggle("hidden", !isPassword);
        }
        toggleBtn.setAttribute("title", isPassword ? "Hide Password" : "Show Password");
        toggleBtn.setAttribute("aria-label", isPassword ? "Hide Password" : "Show Password");
        targetInput.focus();
      });
    }

    wirePasswordToggle("toggle-password-visibility-btn", "login-password-input", "eye-icon-show", "eye-icon-hide");
    wirePasswordToggle("toggle-signup-password-btn", "signup-password", "signup-eye-icon-show", "signup-eye-icon-hide");

    if (signupForm) {
      const signupSubmitBtn = document.getElementById("signup-submit-btn");
      signupForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        clearAuthAlert(signupAlertBox);

        const employee_id = (document.getElementById("signup-employee-id")?.value || "").trim();
        const employee_name = (document.getElementById("signup-employee-name")?.value || "").trim();
        const designation = (document.getElementById("signup-designation")?.value || "").trim();
        const department = (document.getElementById("signup-department")?.value || "").trim();
        const email_id = (document.getElementById("signup-email")?.value || "").trim();
        const phone_no = (document.getElementById("signup-phone")?.value || "").trim();
        const password = (signupPasswordInput?.value || "").trim();

        if (!employee_id || !employee_name || !designation || !department || !email_id || !phone_no || !password) {
          showAuthAlert(signupAlertBox, "Please fill in all required employee details.");
          return;
        }
        const missingPwdRules = updatePasswordChecklist(password, true);
        if (missingPwdRules.length > 0) {
          showAuthAlert(signupAlertBox, `Password must contain ${missingPwdRules.join(", ")}.`);
          if (signupPasswordInput) signupPasswordInput.focus();
          return;
        }

        if (signupSubmitBtn) {
          signupSubmitBtn.disabled = true;
          signupSubmitBtn.innerHTML = "<span>Creating Account...</span>";
        }

        try {
          const res = await fetch(`${API_BASE}/api/auth/signup`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              employee_id,
              employee_name,
              designation,
              department,
              email_id,
              phone_no,
              password
            })
          });
          const data = await res.json().catch(() => ({}));
          if (!res.ok) {
            throw new Error(data.detail || "Registration failed. Please check your details.");
          }

          signupForm.reset();
          updatePasswordChecklist("", false);
          if (signupPasswordInput) signupPasswordInput.setAttribute("type", "password");
          switchAuthTab("login");
          if (usernameInput) usernameInput.value = data.user?.email_id || email_id;
          if (passwordInput) {
            passwordInput.value = "";
            passwordInput.focus();
          }
          showAuthAlert(
            alertBox,
            `${data.message || "Account created successfully!"} Enter your password to sign in.`,
            "success"
          );
        } catch (err) {
          showAuthAlert(signupAlertBox, err.message || "Could not create account.");
        } finally {
          if (signupSubmitBtn) {
            signupSubmitBtn.disabled = false;
            signupSubmitBtn.innerHTML = "<span>Create Account &rarr;</span>";
          }
        }
      });
    }

    if (loginForm) {
      const submitBtn = document.getElementById("login-submit-btn");
      console.log("[RoleAuth] loginForm found, attaching submit listener");
      loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        console.log("[RoleAuth] loginForm submitted!");
        const role = roleSelect ? roleSelect.value : null;
        const username = usernameInput ? usernameInput.value.trim() : "";
        const password = passwordInput ? passwordInput.value.trim() : "";

        if (!username || !password) {
          showAuthAlert(alertBox, !username ? "Please enter your username or email." : "Please enter your password.");
          return;
        }

        clearAuthAlert(alertBox);
        if (submitBtn) {
          submitBtn.disabled = true;
          submitBtn.innerHTML = "<span>Signing In...</span>";
        }

        try {
          console.log("[RoleAuth] Sending login request for:", { username, role });
          const payload = { username, password };
          if (role) payload.role = role;
          const res = await fetch(`${API_BASE}/api/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
          });
          console.log("[RoleAuth] Login response status:", res.status);
          if (!res.ok) {
            let errMsg = "Authentication failed";
            try {
              const errData = await res.json();
              errMsg = errData.detail || errMsg;
            } catch (jsonErr) {
              const text = await res.text();
              errMsg = text || errMsg;
            }
            throw new Error(errMsg);
          }

          const data = await res.json();
          const userObj = {
            username: data.username,
            email: data.email || "",
            name: data.name,
            role: data.role,
            employee_id: data.employee_id || "",
            department: data.department || "",
            displayName: data.role === "Originator" ? `Originator (${data.name})` : `${data.role} : ${data.name}`,
            permissions: data.permissions || [],
            token: data.token || ""
          };
          console.log("[RoleAuth] Login successful from MongoDB, user:", userObj);
          if (passwordInput) {
            passwordInput.value = "";
            passwordInput.setAttribute("type", "password");
          }
          saveUser(userObj);
          applyRoleView(userObj);
        } catch (err) {
          console.error("[RoleAuth] Login exception:", err.message);
          showAuthAlert(alertBox, err.message || "Authentication failed.");
        } finally {
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = "<span>Continue &rarr;</span>";
          }
        }
      });
    }
  }

  function setupOriginatorDropzones() {
    function wireDropzone(zoneId, inputId, statusId, fileKey) {
      const zone = document.getElementById(zoneId);
      const input = document.getElementById(inputId);
      const status = document.getElementById(statusId);
      if (!zone || !input) return;

      zone.addEventListener("click", () => input.click());

      zone.addEventListener("dragover", (e) => {
        e.preventDefault();
        zone.classList.add("dragover");
      });
      zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
      zone.addEventListener("drop", (e) => {
        e.preventDefault();
        zone.classList.remove("dragover");
        if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
          handleFile(e.dataTransfer.files[0]);
        }
      });

      input.addEventListener("change", (e) => {
        if (e.target.files && e.target.files.length > 0) {
          handleFile(e.target.files[0]);
        }
      });

      function handleFile(file) {
        originatorFiles[fileKey] = file;
        zone.classList.add("has-file");
        if (status) {
          status.textContent = `✓ ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
        }
        checkReadyToSubmit();

        // If P&ID PDF was selected, auto-fill Document ID & Revision from filename and open Import Modal
        if (fileKey === "p_and_id") {
          const docIdInput = document.getElementById("orig-meta-docid");
          const revInput = document.getElementById("orig-meta-rev");
          const baseName = file.name.replace(/\.[^/.]+$/, "");
          if (docIdInput && (!docIdInput.value || docIdInput.value === "P24006-ENG-001")) {
            docIdInput.value = baseName;
          }
          if (revInput && (!revInput.value || revInput.value === "REV-01")) {
            const m = baseName.match(/(?:[_-]|\b)(?:rev(?:ision)?\.?|r)\s*([0-9a-zA-Z._-]+)/i);
            if (m) revInput.value = `REV_${m[1].replace(/^[._-]+/, "")}`;
          }
          // Step 1 -> Step 2: Open Import Animated Modal for page selection
          if (typeof window.handleFileImport === "function") {
            window.handleFileImport(file).catch(() => {});
          }
          openImportSelectionModal(file);
        }
      }
    }

    wireDropzone("orig-drop-datasheet", "orig-file-datasheet", "orig-status-datasheet", "datasheet");
    wireDropzone("orig-drop-checklist", "orig-file-checklist", "orig-status-checklist", "checklist");
    wireDropzone("orig-drop-pid", "orig-file-pid", "orig-status-pid", "p_and_id");

    const submitBtn = document.getElementById("orig-submit-pipeline-btn");
    const statusMsg = document.getElementById("orig-pipeline-status");

    function checkReadyToSubmit() {
      if (submitBtn) {
        submitBtn.disabled = !originatorFiles.p_and_id;
      }
    }

    // ============================================================
    // IMPORT SECTION 5-STEP PROCESSING ENGINE
    // Step 1: User selects PDF
    // Step 2: Modal appears with selected PDF & page thumbnails
    // Step 3: User selects how many pages to render/process
    // Step 4: After clicking Finish, working process starts & timer denotes time
    // Step 5: Give completion message when finished
    // Special Mention: Cross button cancels / cuts down process immediately
    // ============================================================
    const importFlow = {
      file: null,
      meta: {},
      totalPages: 4,
      selectedPages: new Set([1, 2, 3, 4]),
      isProcessing: false,
      startTime: null,
      timerInterval: null,
      stepTimeoutIds: [],
      abortController: null
    };

    function openImportSelectionModal(file) {
      if (!file) return;
      importFlow.file = file;

      const overlay = document.getElementById("import-modal-overlay");
      const scanPanel = document.getElementById("import-scanning-side-panel");
      const modalContainer = overlay ? overlay.querySelector(".import-modal-container") : null;
      const docNameEl = document.getElementById("modal-doc-name");
      const docIdInput = document.getElementById("import-doc-id-input");
      const revInput = document.getElementById("import-revision-input");
      const timerEl = document.getElementById("scanning-elapsed-time");
      const finishBtn = document.getElementById("import-finish-btn");
      const thumbnailsGrid = document.getElementById("thumbnails-grid");
      const selectedCount = document.getElementById("selected-pages-count");
      const pagesBadge = document.getElementById("pages-selected-badge");
      const selectAllBtn = document.getElementById("import-select-all-btn");
      const closeBtn = document.getElementById("import-modal-close-btn");
      const modalFileInput = document.getElementById("custom-file-input");

      if (!overlay) return;

      // Reset any active processing
      if (importFlow.isProcessing) {
        cancelImportProcess(false);
      }
      importFlow.isProcessing = false;
      importFlow.abortController = null;
      if (modalContainer) modalContainer.classList.remove("processing-active");

      // Extract metadata
      const baseName = file.name.replace(/\.[^/.]+$/, "");
      let rev = "REV-01";
      const m = baseName.match(/(?:[_-]|\b)(?:rev(?:ision)?\.?|r)\s*([0-9a-zA-Z._-]+)/i);
      if (m) rev = `REV_${m[1].replace(/^[._-]+/, "")}`;

      importFlow.meta = {
        document_id: (document.getElementById("orig-meta-docid") || {}).value || baseName,
        revision_no: (document.getElementById("orig-meta-rev") || {}).value || rev,
        originator_name: (document.getElementById("orig-meta-originator") || {}).value || "John Doe",
        reviewer_name: (document.getElementById("orig-meta-reviewer") || {}).value || "Jane Doe",
        manager_name: (document.getElementById("orig-meta-manager") || {}).value || "Jaden Doe",
        discipline: (document.getElementById("orig-meta-discipline") || {}).value || "Mechanical"
      };

      // Step 2: Show modal & side scanning panel
      overlay.classList.remove("hidden");
      overlay.style.display = "flex";
      if (scanPanel) scanPanel.style.display = "flex";

      // Populate Header & inputs
      if (docNameEl) docNameEl.textContent = file.name;
      if (docIdInput) docIdInput.value = importFlow.meta.document_id;
      if (revInput) revInput.value = importFlow.meta.revision_no;

      if (typeof window.updateDocIdStatus === "function" && docIdInput) {
        window.updateDocIdStatus(docIdInput.value);
      }
      if (typeof window.updateRevisionStatus === "function" && revInput && docIdInput) {
        window.updateRevisionStatus(docIdInput.value, revInput.value);
      }

      // Reset timer to 00 : 00
      if (timerEl) timerEl.textContent = "00 : 00";

      // Reset scanning steps in side panel (idle before finish clicked)
      const steps = [
        document.getElementById("step-branching"),
        document.getElementById("step-ocr-yolo"),
        document.getElementById("step-annotation"),
        document.getElementById("step-auto-balloon"),
        document.getElementById("step-master-pdf")
      ];
      steps.forEach(st => {
        if (st) st.classList.remove("active", "completed");
      });

      // Determine initial page count heuristic
      let pageCount = 1;
      const lowerName = file.name.toLowerCase();
      if (lowerName === "1.pdf" || lowerName === "1") {
        pageCount = 1;
      } else if (lowerName.includes("mam's_pid") || lowerName.includes("mams_pid")) {
        pageCount = 2;
      } else if (lowerName.includes("062")) {
        pageCount = 3;
      } else if (lowerName.includes("061")) {
        pageCount = 4;
      }
      importFlow.totalPages = pageCount;

      function updateSelectionUI() {
        const count = importFlow.selectedPages.size;
        if (selectedCount) selectedCount.textContent = count;
        if (pagesBadge) pagesBadge.innerHTML = `<span id="selected-pages-count">${count}</span> pages selected`;

        if (selectAllBtn) {
          if (count === importFlow.totalPages) {
            selectAllBtn.textContent = "Deselect All";
          } else {
            selectAllBtn.textContent = "Select All Pages";
          }
        }

        if (finishBtn && !importFlow.isProcessing) {
          finishBtn.disabled = count === 0;
          finishBtn.title = count === 0 ? "Please select at least 1 page to process" : "Start processing selected pages";
        }
      }

      function renderThumbnails(count, docId, customThumbs) {
        importFlow.totalPages = count;
        importFlow.selectedPages = new Set();
        for (let i = 1; i <= count; i++) {
          importFlow.selectedPages.add(i);
        }

        if (thumbnailsGrid) {
          let gridHtml = "";
          for (let i = 1; i <= count; i++) {
            const thumbSrc = (customThumbs && customThumbs[String(i)])
              ? customThumbs[String(i)]
              : `${API_BASE}/api/thumbnail/${encodeURIComponent(docId)}/${i}?t=${Date.now()}`;
            gridHtml += `
              <div class="import-page-card selected" data-page="${i}" title="Click to toggle Page ${i}">
                <div class="thumb-preview-box">
                  <div class="thumb-scanner-beam"></div>
                  <div class="thumb-checkbox-overlay">
                    <svg viewBox="0 0 24 24" fill="none" class="thumb-check-svg">
                      <circle cx="12" cy="12" r="10" fill="#2F88FF"/>
                      <path d="M7 12.5L10.5 16L17 8.5" stroke="white" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                  </div>
                  <img src="${thumbSrc}" alt="Page ${i}" class="thumb-image" onerror="this.onerror=null; this.src='assets/pid_diagram_clean.png';" />
                </div>
                <span class="thumb-page-label">Page ${i}</span>
              </div>
            `;
          }
          thumbnailsGrid.innerHTML = gridHtml;

          // Wire page card click listeners (Step 3: User selects how many pages to render/process)
          thumbnailsGrid.querySelectorAll(".import-page-card").forEach(card => {
            card.addEventListener("click", () => {
              if (importFlow.isProcessing) return; // Locked during active processing
              const pageNum = parseInt(card.getAttribute("data-page"), 10);
              if (importFlow.selectedPages.has(pageNum)) {
                importFlow.selectedPages.delete(pageNum);
                card.classList.remove("selected");
              } else {
                importFlow.selectedPages.add(pageNum);
                card.classList.add("selected");
              }
              updateSelectionUI();
            });
          });
        }
        updateSelectionUI();
      }

      // Step 3: Initial rendering of thumbnails
      renderThumbnails(pageCount, importFlow.meta.document_id || baseName);

      // Inspect file on backend to get real sheet count & server-rendered thumbnails
      const inspectFormData = new FormData();
      inspectFormData.append("file", file);
      fetch(`${API_BASE}/api/import/inspect`, { method: "POST", body: inspectFormData })
        .then(r => r.ok ? r.json() : null)
        .then(data => {
          if (data && data.total_pages) {
            console.log(`[ImportInspect] File inspected: ${data.filename}, total pages: ${data.total_pages}`);
            if (data.doc_id) {
              importFlow.meta.document_id = data.doc_id;
              if (window.t) {
                window.t.importDocId = data.doc_id;
                window.t.importDocName = data.filename;
                window.t.importTotalPages = data.total_pages;
              }
              if (docIdInput && (!docIdInput.value || docIdInput.value === baseName)) {
                docIdInput.value = data.doc_id;
              }
            }
            renderThumbnails(data.total_pages, data.doc_id || baseName, data.thumbnails);
          }
        })
        .catch(err => console.warn("[ImportInspect] Background inspection note:", err));

      // Wire Select All / Deselect All Button
      if (selectAllBtn) {
        selectAllBtn.onclick = () => {
          if (importFlow.isProcessing) return;
          if (importFlow.selectedPages.size === importFlow.totalPages) {
            importFlow.selectedPages.clear();
            thumbnailsGrid.querySelectorAll(".import-page-card").forEach(c => c.classList.remove("selected"));
          } else {
            for (let i = 1; i <= importFlow.totalPages; i++) importFlow.selectedPages.add(i);
            thumbnailsGrid.querySelectorAll(".import-page-card").forEach(c => c.classList.add("selected"));
          }
          updateSelectionUI();
        };
      }

      updateSelectionUI();

      // Configure Finish button for Step 4 (Processing starts ONLY when Finish is clicked)
      if (finishBtn) {
        finishBtn.disabled = false;
        finishBtn.textContent = "Finish";
        finishBtn.classList.remove("completed-btn");
        finishBtn.onclick = () => startImportProcessing();
      }

      // Wire Cross button (Special Mention: click cross button during processing cancels process)
      if (closeBtn) {
        closeBtn.onclick = () => cancelImportProcess(true);
      }

      // Wire Backdrop click
      overlay.onclick = (e) => {
        if (e.target === overlay) {
          cancelImportProcess(true);
        }
      };

      // Wire internal dropzone inside modal
      if (modalFileInput) {
        modalFileInput.onchange = (e) => {
          if (e.target.files && e.target.files.length > 0) {
            openImportSelectionModal(e.target.files[0]);
          }
        };
      }
    }

    // Step 4: After the user clicks the finish button then only the working process should start
    async function startImportProcessing() {
      if (importFlow.selectedPages.size === 0) {
        showToast("Please select at least 1 page to process.", "error");
        return;
      }
      if (importFlow.isProcessing) return;

      const overlay = document.getElementById("import-modal-overlay");
      const modalContainer = overlay ? overlay.querySelector(".import-modal-container") : null;
      const finishBtn = document.getElementById("import-finish-btn");
      const timerEl = document.getElementById("scanning-elapsed-time");
      const sortedPages = Array.from(importFlow.selectedPages).sort((a, b) => a - b);
      const pagesStr = sortedPages.join(",");

      importFlow.isProcessing = true;
      if (modalContainer) modalContainer.classList.add("processing-active");

      if (finishBtn) {
        finishBtn.disabled = true;
        finishBtn.textContent = `⏳ Processing Pages [${sortedPages.join(", ")}]...`;
      }
      if (statusMsg) {
        statusMsg.innerHTML = `⏳ Ingesting and analyzing pages [${sortedPages.join(", ")}]...`;
      }

      showToast(`🚀 Pipeline started for pages [${sortedPages.join(", ")}]!`, "info");

      // Start live elapsed timer denoting the timing it takes
      importFlow.startTime = Date.now();
      if (timerEl) timerEl.textContent = "00 : 00";
      importFlow.timerInterval = setInterval(() => {
        const sec = Math.floor((Date.now() - importFlow.startTime) / 1000);
        const mm = String(Math.floor(sec / 60)).padStart(2, "0");
        const ss = String(sec % 60).padStart(2, "0");
        if (timerEl) timerEl.textContent = `${mm} : ${ss}`;
      }, 1000);

      // Animate 5 scanning stages in side panel
      const steps = [
        document.getElementById("step-branching"),
        document.getElementById("step-ocr-yolo"),
        document.getElementById("step-annotation"),
        document.getElementById("step-auto-balloon"),
        document.getElementById("step-master-pdf")
      ];
      steps.forEach(st => { if (st) st.classList.remove("active", "completed"); });

      if (steps[0]) steps[0].classList.add("active"); // Branching active

      importFlow.stepTimeoutIds = [
        setTimeout(() => {
          if (steps[0]) { steps[0].classList.remove("active"); steps[0].classList.add("completed"); }
          if (steps[1]) steps[1].classList.add("active"); // OCR + YOLO
        }, 1200),
        setTimeout(() => {
          if (steps[1]) { steps[1].classList.remove("active"); steps[1].classList.add("completed"); }
          if (steps[2]) steps[2].classList.add("active"); // Annotation
        }, 2800),
        setTimeout(() => {
          if (steps[2]) { steps[2].classList.remove("active"); steps[2].classList.add("completed"); }
          if (steps[3]) steps[3].classList.add("active"); // Auto Balloon
        }, 4500),
        setTimeout(() => {
          if (steps[3]) { steps[3].classList.remove("active"); steps[3].classList.add("completed"); }
          if (steps[4]) steps[4].classList.add("active"); // Master PDF
        }, 6200)
      ];

      // Setup AbortController for fetch
      importFlow.abortController = new AbortController();

      const docIdInput = document.getElementById("import-doc-id-input");
      const revInput = document.getElementById("import-revision-input");
      const origInput = document.getElementById("import-originator-input");
      const revwInput = document.getElementById("import-reviewer-input");
      const mgrInput = document.getElementById("import-manager-input");

      const finalDocId = (docIdInput && docIdInput.value.trim()) || importFlow.meta.document_id || "Mam's_PID";
      const finalRev = (revInput && revInput.value.trim()) || importFlow.meta.revision_no || "REV-01";
      const origName = (origInput && origInput.value.trim()) || "Dhanush";
      const revwName = (revwInput && revwInput.value.trim()) || "";
      const mgrName = (mgrInput && mgrInput.value.trim()) || "";

      let queryParams = `pages=${encodeURIComponent(pagesStr)}&use_yolo=true&custom_doc_id=${encodeURIComponent(finalDocId)}&revision=${encodeURIComponent(finalRev)}`;
      if (origName) queryParams += `&originator_name=${encodeURIComponent(origName)}`;
      if (revwName) queryParams += `&reviewer_name=${encodeURIComponent(revwName)}`;
      if (mgrName) queryParams += `&manager_name=${encodeURIComponent(mgrName)}`;

      try {
        const res = await fetch(`${API_BASE}/api/process/${encodeURIComponent(finalDocId)}?${queryParams}`, {
          method: "POST",
          signal: importFlow.abortController.signal
        });

        if (!res.ok) {
          const errData = await res.json().catch(() => ({}));
          throw new Error(errData.detail || "Processing failed");
        }

        // Auto-persist Bill of Materials into MongoDB upon completion
        try {
          const mongoRes = await fetch(`${API_BASE}/api/pid/bom/store-mongo/${encodeURIComponent(finalDocId)}`, {
            method: "POST"
          });
          if (mongoRes.ok) {
            console.log(`[MongoAutoSync] BOM for ${finalDocId} successfully stored in MongoDB.`);
          }
        } catch (mErr) {
          console.warn("[MongoAutoSync] Notice:", mErr);
        }

        // Step 5: Give completion message and enable inspect action
        onImportProcessingComplete(finalDocId);
      } catch (err) {
        if (err.name === "AbortError") {
          console.log("[ImportFlow] Fetch was aborted by user.");
          return;
        }
        console.error("[ImportFlow] Processing error:", err);
        showToast(`❌ Processing error: ${err.message}`, "error");
        if (statusMsg) statusMsg.textContent = `❌ Error: ${err.message}`;

        // Reset state on failure
        if (importFlow.timerInterval) {
          clearInterval(importFlow.timerInterval);
          importFlow.timerInterval = null;
        }
        importFlow.stepTimeoutIds.forEach(clearTimeout);
        importFlow.stepTimeoutIds = [];
        importFlow.isProcessing = false;
        if (modalContainer) modalContainer.classList.remove("processing-active");
        if (finishBtn) {
          finishBtn.disabled = false;
          finishBtn.textContent = "Finish";
        }
      }
    }

    // Step 5: Give the message when the pdf process is completed
    function onImportProcessingComplete(docId) {
      const overlay = document.getElementById("import-modal-overlay");
      const modalContainer = overlay ? overlay.querySelector(".import-modal-container") : null;
      const finishBtn = document.getElementById("import-finish-btn");
      const timerEl = document.getElementById("scanning-elapsed-time");
      const sortedPages = Array.from(importFlow.selectedPages).sort((a, b) => a - b);

      // Stop timeouts and mark all 5 scanning steps completed
      importFlow.stepTimeoutIds.forEach(clearTimeout);
      importFlow.stepTimeoutIds = [];

      const steps = [
        document.getElementById("step-branching"),
        document.getElementById("step-ocr-yolo"),
        document.getElementById("step-annotation"),
        document.getElementById("step-auto-balloon"),
        document.getElementById("step-master-pdf")
      ];
      steps.forEach(st => {
        if (st) {
          st.classList.remove("active");
          st.classList.add("completed");
        }
      });

      // Stop timer and record final elapsed time
      if (importFlow.timerInterval) {
        clearInterval(importFlow.timerInterval);
        importFlow.timerInterval = null;
      }
      const finalTime = timerEl ? timerEl.textContent : "00 : 07";

      // Display completion message
      const completionMsg = `✅ PDF Processing Completed in ${finalTime}! BOM automatically stored in MongoDB. Successfully analyzed ${importFlow.selectedPages.size} page(s).`;
      showToast(completionMsg, "success", 5000);

      if (statusMsg) {
        statusMsg.innerHTML = `✅ <b>PDF Processing Completed in ${finalTime}!</b> BOM stored in MongoDB. Handed over for Reviewer inspection.`;
      }

      if (submitBtn) {
        submitBtn.textContent = "✅ Processing Complete";
        submitBtn.disabled = false;
      }

      // Configure finish button for inspection transition
      if (finishBtn) {
        finishBtn.disabled = false;
        finishBtn.textContent = "Finish & Inspect Drawing →";
        finishBtn.classList.add("completed-btn");
        finishBtn.onclick = () => {
          if (overlay) {
            overlay.classList.add("hidden");
            overlay.style.display = "none";
          }
          if (modalContainer) modalContainer.classList.remove("processing-active");
          const activeUser = getStoredUser() || currentUser;
          if (activeUser) applyRoleView(activeUser);
          if (typeof window.hideOriginatorDashboard === "function") {
            window.hideOriginatorDashboard(docId);
          }
          if (window.t) {
            window.t.currentDocId = docId;
            window.t.currentDocName = `${docId}.pdf`;
            const docNameEl = document.getElementById("current-doc-name");
            if (docNameEl) docNameEl.textContent = `${docId}.pdf`;
          }
          if (typeof window.Z === "function") window.Z(docId);
          if (typeof window.c === "function") window.c(docId);
          if (typeof window.u === "function") window.u(docId, 1);
        };
      }

      importFlow.isProcessing = false;
    }

    // Special Mention: Whenever the user clicks the cross button while in PDF processing time,
    // the whole process should cut down immediately.
    function cancelImportProcess(isUserClose = true) {
      console.log(`[ImportFlow] cancelImportProcess invoked (isUserClose=${isUserClose}, isProcessing=${importFlow.isProcessing})`);
      const overlay = document.getElementById("import-modal-overlay");
      const modalContainer = overlay ? overlay.querySelector(".import-modal-container") : null;
      const finishBtn = document.getElementById("import-finish-btn");
      const timerEl = document.getElementById("scanning-elapsed-time");

      if (importFlow.isProcessing) {
        // 1. Abort in-flight network request
        if (importFlow.abortController) {
          try {
            importFlow.abortController.abort();
          } catch (_) {}
          importFlow.abortController = null;
        }

        // 2. Halt backend Python pipeline execution
        fetch(`${API_BASE}/api/process/cancel`, { method: "POST" }).catch(() => {});

        // 3. Clear all scanning step timeouts
        importFlow.stepTimeoutIds.forEach(clearTimeout);
        importFlow.stepTimeoutIds = [];

        // 4. Stop and reset elapsed timer
        if (importFlow.timerInterval) {
          clearInterval(importFlow.timerInterval);
          importFlow.timerInterval = null;
        }
        if (timerEl) timerEl.textContent = "00 : 00";

        // 5. Reset all 5 scanning steps
        const steps = [
          document.getElementById("step-branching"),
          document.getElementById("step-ocr-yolo"),
          document.getElementById("step-annotation"),
          document.getElementById("step-auto-balloon"),
          document.getElementById("step-master-pdf")
        ];
        steps.forEach(st => {
          if (st) st.classList.remove("active", "completed");
        });

        // 6. Reset container & button
        if (modalContainer) modalContainer.classList.remove("processing-active");
        if (finishBtn) {
          finishBtn.disabled = false;
          finishBtn.textContent = "Finish";
          finishBtn.classList.remove("completed-btn");
          finishBtn.onclick = () => startImportProcessing();
        }

        // 7. Show cancellation message
        showToast("⚠️ Processing cancelled by user.", "error");
        if (statusMsg) {
          statusMsg.innerHTML = "⚠️ <b>Processing cancelled by user.</b>";
        }
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = "🚀 Execute P&ID Processing Pipeline";
        }

        importFlow.isProcessing = false;
      }

      // Hide modal
      if (overlay) {
        overlay.classList.add("hidden");
        overlay.style.display = "none";
      }
    }

    // Escape key closes/cancels modal
    window.addEventListener("keydown", (e) => {
      const overlay = document.getElementById("import-modal-overlay");
      if (e.key === "Escape" && overlay && !overlay.classList.contains("hidden")) {
        cancelImportProcess(true);
      }
    });

    // Expose functions globally for testing and integration
    window.openImportSelectionModal = openImportSelectionModal;
    window.startImportProcessing = startImportProcessing;
    window.cancelImportProcess = cancelImportProcess;
    window.openValidationReportPage = openValidationReportPage;
    window.closeValidationReportPage = closeValidationReportPage;
    window.renderValidationModalUI = renderValidationModalUI;
    window.renderValidationTable = renderValidationModalUI;
    window.openRevisionCheckerPage = openRevisionCheckerPage;
    window.closeRevisionCheckerPage = closeRevisionCheckerPage;
    window.executeRevisionComparison = executeRevisionComparison;
    window.renderRevisionCheckerUI = renderRevisionCheckerUI;
    window.executeReconciliation = async (file) => {
      if (file) uploadedValidatorFile = file;
      await executeReconciliation();
    };
    window.importFlow = importFlow;
    window.saveUser = saveUser;
    window.applyRoleView = applyRoleView;
    window.ROLES = ROLES;

    if (submitBtn) {
      submitBtn.addEventListener("click", () => {
        if (!originatorFiles.p_and_id) {
          const pidInput = document.getElementById("orig-file-pid");
          if (pidInput) pidInput.click();
          return;
        }
        openImportSelectionModal(originatorFiles.p_and_id);
      });
    }
  }

  function setupManagerApproval() {
    const approveBtn = document.getElementById("nav-approve-btn");
    if (!approveBtn) return;

    approveBtn.addEventListener("click", async () => {
      // Find current doc id from selector button or window state
      const docNameEl = document.getElementById("current-doc-name");
      let docId = docNameEl ? docNameEl.textContent.trim().replace(/\.pdf$/i, "") : "Mam's_PID";

      if (!confirm(`Are you sure you want to approve document "${docId}" as Manager?`)) {
        return;
      }

      approveBtn.disabled = true;
      approveBtn.textContent = "⏳ Approving...";

      try {
        const res = await fetch(`${API_BASE}/api/document/${encodeURIComponent(docId)}/approve`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            manager_name: "Jaden Doe",
            notes: "Approved drawing for production release."
          })
        });

        if (!res.ok) throw new Error("Approval request failed");
        const data = await res.json();

        approveBtn.textContent = "✅ Approved";
        approveBtn.classList.add("approved");
        alert(`Drawing "${docId}" successfully approved by Manager!\nApproval timestamp: ${data.approved_at}`);
      } catch (err) {
        alert(`Error approving drawing: ${err.message}`);
        approveBtn.disabled = false;
        approveBtn.textContent = "✅ Approve Drawing";
      }
    });
  }

  function normalizePriorityChoice(value) {
    const raw = String(value || "").trim().toLowerCase();
    if (raw === "low") return "Low";
    if (raw === "medium") return "Medium";
    if (raw === "high") return "High";
    return "";
  }

  function openWorkflowProceedModal({ docId, docName, pages, defaultPriority } = {}) {
    const modal = document.getElementById("workflow-proceed-modal");
    if (!modal) {
      return Promise.resolve({ comments: "", priority: normalizePriorityChoice(defaultPriority) || "Medium" });
    }

    const titleEl = document.getElementById("proceed-modal-title");
    const pagesEl = document.getElementById("proceed-modal-pages");
    const docIdEl = document.getElementById("proceed-modal-docid");
    const commentsEl = document.getElementById("proceed-modal-comments");
    const closeBtn = document.getElementById("proceed-modal-close-btn");
    const submitBtn = document.getElementById("proceed-modal-submit-btn");
    const alertEl = document.getElementById("proceed-modal-alert");
    const optionLabels = Array.from(modal.querySelectorAll(".proceed-priority-option"));
    const radios = Array.from(modal.querySelectorAll('input[name="proceedPriority"]'));

    if (titleEl) titleEl.textContent = docName || docId || "Document";
    if (pagesEl) pagesEl.textContent = pages ? `${pages} pages` : "";
    if (docIdEl) docIdEl.textContent = `Document ID - ${docId || "-"}`;
    if (commentsEl) commentsEl.value = "";
    if (alertEl) alertEl.classList.add("hidden");

    const initialPriority = normalizePriorityChoice(defaultPriority);

    function syncSelectionUI(selectedVal) {
      radios.forEach((radio) => {
        radio.checked = radio.value === selectedVal;
      });
      optionLabels.forEach((label) => {
        const optVal = label.getAttribute("data-priority");
        label.classList.toggle("is-selected", Boolean(selectedVal && optVal === selectedVal));
      });
      if (selectedVal && alertEl) {
        alertEl.classList.add("hidden");
      }
    }

    syncSelectionUI(initialPriority);
    modal.classList.remove("hidden");
    setTimeout(() => {
      if (commentsEl) commentsEl.focus();
    }, 20);

    return new Promise((resolve) => {
      let settled = false;

      function cleanup(result) {
        if (settled) return;
        settled = true;
        modal.classList.add("hidden");
        radios.forEach((radio) => radio.removeEventListener("change", onRadioChange));
        if (closeBtn) closeBtn.removeEventListener("click", onCancel);
        if (submitBtn) submitBtn.removeEventListener("click", onSubmit);
        modal.removeEventListener("click", onBackdropClick);
        document.removeEventListener("keydown", onKeyDown);
        resolve(result);
      }

      function onRadioChange(e) {
        syncSelectionUI(e.target.value);
      }

      function onCancel() {
        cleanup(null);
      }

      function onBackdropClick(e) {
        if (e.target === modal) {
          cleanup(null);
        }
      }

      function onKeyDown(e) {
        if (e.key === "Escape") {
          cleanup(null);
        }
      }

      function onSubmit() {
        const checkedRadio = radios.find((radio) => radio.checked);
        const priority = checkedRadio ? checkedRadio.value : "";
        if (!priority) {
          if (alertEl) alertEl.classList.remove("hidden");
          if (radios[0]) radios[0].focus();
          return;
        }
        const comments = commentsEl ? commentsEl.value.trim() : "";
        cleanup({ comments, priority });
      }

      radios.forEach((radio) => radio.addEventListener("change", onRadioChange));
      if (closeBtn) closeBtn.addEventListener("click", onCancel);
      if (submitBtn) submitBtn.addEventListener("click", onSubmit);
      modal.addEventListener("click", onBackdropClick);
      document.addEventListener("keydown", onKeyDown);
    });
  }
  window.openWorkflowProceedModal = openWorkflowProceedModal;

  async function executeNavWorkflowRequest({
    docId,
    endpointPath,
    payload,
    loadingLabel,
    fallbackErrorLabel,
    successToast,
    successAlert,
    resetToForward,
    nextStageOnSuccess,
    prioritySelected,
    workflowBtn,
    workflowBtnText
  }) {
    workflowBtn.disabled = true;
    if (workflowBtnText) workflowBtnText.textContent = loadingLabel;
    try {
      // Flush active report characteristics before workflow submission so MongoDB BOM reflects latest edits
      if (
        window.t &&
        window.t.currentDocId === docId &&
        window.t.reportData &&
        window.t.reportData.doc_id === docId &&
        Array.isArray(window.t.reportData.characteristics)
      ) {
        try {
          await fetch(`${API_BASE}/api/characteristics/${encodeURIComponent(docId)}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ characteristics: window.t.reportData.characteristics })
          });
        } catch (syncErr) {
          console.warn("[BOM Pre-Save Warning]", syncErr);
        }
      }

      const res = await fetch(`${API_BASE}/api/document/${encodeURIComponent(docId)}/${endpointPath}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      if (!res.ok) {
        if (res.status === 404) {
          throw new Error(`Endpoint '/api/document/.../${endpointPath}' not found on running server. Please restart 'python server.py'.`);
        }
        throw new Error(fallbackErrorLabel);
      }
      const data = await res.json();
      if (window.t && window.t.reportData && prioritySelected) {
        window.t.reportData.priority = prioritySelected;
      }
      if (resetToForward) {
        workflowMode = "forward";
        renderWorkflowActionControls();
      } else if (nextStageOnSuccess) {
        updateWorkflowButtonForStage(nextStageOnSuccess);
      }
      if (successToast) showToast(successToast, "success");
      const resolvedAlert = typeof successAlert === "function" ? successAlert(data) : successAlert;
      if (resolvedAlert) alert(resolvedAlert);
      if (typeof window.fetchDocumentsList === "function") window.fetchDocumentsList(docId);
      if (typeof window.refreshOriginatorDashboardData === "function") {
        await window.refreshOriginatorDashboardData();
      }
    } catch (err) {
      alert(`${fallbackErrorLabel}: ${err.message}`);
      renderWorkflowActionControls();
    }
  }

  async function executeNavSendBack({
    docId,
    endpointPath,
    role,
    userName,
    targetLabel,
    comments,
    priority,
    workflowBtn,
    workflowBtnText
  }) {
    const revNo = (window.t && window.t.reportData && window.t.reportData.revision_no) || undefined;
    await executeNavWorkflowRequest({
      docId,
      endpointPath,
      payload: {
        doc_id: docId,
        user_name: userName,
        email: (currentUser && currentUser.email) || "",
        role,
        revision: revNo,
        reason: `Sent back to ${targetLabel} from P&ID Analyser`,
        comments: comments || `Sent back to ${targetLabel} by ${role}.`,
        priority
      },
      loadingLabel: `⏳ Sending Back to ${targetLabel}...`,
      fallbackErrorLabel: `Failed to send document back to ${targetLabel}`,
      successToast: `Document "${docId}" sent back to ${targetLabel} and logged to Audit Log.`,
      successAlert: `Document "${docId}" has been sent back to ${targetLabel} and recorded in the Audit Log!`,
      resetToForward: true,
      prioritySelected: priority,
      workflowBtn,
      workflowBtnText
    });
  }

  function setupWorkflowButton() {
    const workflowBtn = document.getElementById("nav-workflow-btn");
    const workflowBtnText = document.getElementById("nav-workflow-btn-text");
    const toggleBtn = document.getElementById("nav-workflow-toggle-btn");
    if (!workflowBtn) return;

    if (toggleBtn) {
      toggleBtn.addEventListener("click", (e) => {
        e.preventDefault();
        if (!canUseWorkflowToggle(currentUser)) return;
        workflowMode = workflowMode === "forward" ? "sendback" : "forward";
        renderWorkflowActionControls();
      });
    }

    workflowBtn.addEventListener("click", async () => {
      const docNameEl = document.getElementById("current-doc-name");
      let docText = docNameEl ? docNameEl.textContent.trim() : "";
      let docId = (window.t && window.t.currentDocId)
        ? window.t.currentDocId
        : (docText && !docText.includes("Loading") && !docText.includes("Select") && !docText.includes("No Accessible"))
        ? docText.replace(/\.pdf$/i, "").trim()
        : "";

      if (!docId) {
        alert("No accessible P&ID drawing is currently loaded.");
        return;
      }

      const role = currentUser ? currentUser.role : "Originator";
      const userName = (currentUser && currentUser.name) ? currentUser.name : (role === "Originator" ? "Dhanush" : role);
      const defaultPriority = (window.t && window.t.reportData && window.t.reportData.priority) || "";

      // Manager final approval must NOT show the comments/priority popup;
      // Originator, Reviewer, and Manager Send Back all use "Before you proceed,".
      if (role === "Manager" && workflowMode !== "sendback") {
        if (!confirm(`Are you sure you want to approve PDF document "${docId}"?`)) return;
        await executeNavWorkflowRequest({
          docId,
          endpointPath: "approve",
          payload: {
            doc_id: docId,
            manager_name: userName,
            comments: "Approved for construction and issue.",
            priority: defaultPriority || undefined
          },
          loadingLabel: "⏳ Saving BOM & Approving...",
          fallbackErrorLabel: "Approval request failed",
          successAlert: (data) => {
            const approvedAt = data.approval ? data.approval.approved_at : new Date().toLocaleString();
            return `PDF Document "${docId}" successfully approved by Manager!\nLatest edited Bill of Materials (BOM) updated in MongoDB.\nApproval timestamp: ${approvedAt}`;
          },
          nextStageOnSuccess: "approved",
          prioritySelected: defaultPriority || undefined,
          workflowBtn,
          workflowBtnText
        });
        return;
      }

      const rawDisplayName = (window.t && window.t.currentDocName) || docText || docId;
      const cleanDocName = String(rawDisplayName).replace(/\.pdf$/i, "").trim() || docId;
      const pages = (window.t && (window.t.totalPages || (window.t.reportData && window.t.reportData.total_pages))) || "";

      const proceedResult = await openWorkflowProceedModal({
        docId,
        docName: cleanDocName,
        pages,
        defaultPriority
      });
      if (!proceedResult) return;

      const { comments, priority } = proceedResult;

      if (role === "Reviewer" && workflowMode === "sendback") {
        await executeNavSendBack({
          docId,
          endpointPath: "send_back_to_originator",
          role: "Reviewer",
          userName,
          targetLabel: "Originator",
          comments,
          priority,
          workflowBtn,
          workflowBtnText
        });
        return;
      }

      if (role === "Manager" && workflowMode === "sendback") {
        await executeNavSendBack({
          docId,
          endpointPath: "send_back_to_reviewer",
          role: "Manager",
          userName,
          targetLabel: "Reviewer",
          comments,
          priority,
          workflowBtn,
          workflowBtnText
        });
        return;
      }

      if (role === "Originator") {
        await executeNavWorkflowRequest({
          docId,
          endpointPath: "submit_to_reviewer",
          payload: {
            doc_id: docId,
            user_name: userName,
            role: "Originator",
            comments: comments || undefined,
            priority
          },
          loadingLabel: "⏳ Submitting & Saving to MongoDB...",
          fallbackErrorLabel: "Failed to submit document to Reviewer",
          successAlert: `Document "${docId}" has been successfully submitted to Reviewer!\nLatest edited Bill of Materials (BOM) uploaded to MongoDB.`,
          nextStageOnSuccess: "submitted_to_reviewer",
          prioritySelected: priority,
          workflowBtn,
          workflowBtnText
        });
      } else if (role === "Reviewer") {
        await executeNavWorkflowRequest({
          docId,
          endpointPath: "submit_to_manager",
          payload: {
            doc_id: docId,
            user_name: userName,
            role: "Reviewer",
            comments: comments || "Please Approve this file",
            priority
          },
          loadingLabel: "⏳ Saving BOM & Submitting to Manager...",
          fallbackErrorLabel: "Failed to submit document to Manager",
          successAlert: `Document "${docId}" has been successfully reviewed and forwarded to Manager!\nLatest edited Bill of Materials (BOM) updated in MongoDB.`,
          nextStageOnSuccess: "submitted_to_manager",
          prioritySelected: priority,
          workflowBtn,
          workflowBtnText
        });
      }
    });
  }

  function setupLogoutButtons() {
    const logoutBtns = [
      document.getElementById("nav-logout-btn"),
      document.getElementById("orig-logout-btn")
    ];

    logoutBtns.forEach(btn => {
      if (btn) {
        btn.addEventListener("click", (e) => {
          e.preventDefault();
          performLogout();
        });
      }
    });
  }

  function setupProcessedDocFilter() {
    const docMenuList = document.getElementById("doc-menu-list");
    if (!docMenuList) return;
    const filterRaw = () => {
      Array.from(docMenuList.children).forEach(child => {
        const text = child.textContent || "";
        if (text.includes("Raw") || text.includes("(Raw)")) {
          child.style.display = "none";
        }
      });
    };
    filterRaw();
    const observer = new MutationObserver(filterRaw);
    observer.observe(docMenuList, { childList: true, subtree: true });
  }

  // ============================================================
  // BILL OF MATERIAL & VALIDATOR SHEET RECONCILIATION REPORT MODULE
  // (Screenshot 1: Sleek Modal Dialog Recreated)
  // ============================================================
  let currentValidationReport = null;
  let activeValidationSheet = "ALL";
  let uploadedValidatorFile = null;

  function getLiveBomRecords() {
    const t = window.t || {};
    const records = [];
    const assocs = (t.associationData && t.associationData.associations) || [];
    assocs.forEach(a => {
      const tag = a.canonical_name || a.tag_text || a.tag_id || "";
      if (tag && tag !== "—") {
        records.push({
          tag: String(tag).trim(),
          category: (a.component_category || a.symbol_type || "VALVE").toUpperCase(),
          description: a.description || a.canonical_name || "",
          spec: a.spec || a.size || "",
          sheet: parseInt(a.sheet || a.page || t.currentPage || 1, 10),
          location: a.symbol_bbox ? `(${a.symbol_bbox[0]}, ${a.symbol_bbox[1]})` : "",
          source_section: "FUSED_ASSOCIATIONS"
        });
      }
    });
    const chars = (t.reportData && t.reportData.characteristics) || [];
    chars.forEach(c => {
      const tag = (c.cleaned_text || c.assigned_tag || c.raw_ocr_text || "").trim();
      if (tag && tag.length >= 2 && !tag.match(/^(VALVE|INSTRUMENT|EQUIPMENT|NOTE|LINE|TAG)$/i)) {
        records.push({
          tag: tag,
          category: (c.characteristic_type || "VALVE").toUpperCase(),
          description: c.notes || "",
          spec: c.fit_class || "",
          sheet: parseInt(c.sheet || c.page_number || 1, 10),
          location: c.bounding_box ? `(${c.bounding_box[0]}, ${c.bounding_box[1]})` : "",
          source_section: "CHARACTERISTICS"
        });
      }
    });
    return records;
  }

  function renderPageTiles() {
    const t = window.t || {};
    const totalPages = parseInt(t.totalPages || 4, 10);
    const grid = document.getElementById("val-page-grid-2x2");
    if (!grid) return;
    grid.innerHTML = "";
    const tileCount = Math.min(Math.max(totalPages, 4), 4);
    for (let p = 1; p <= tileCount; p++) {
      const btn = document.createElement("button");
      btn.type = "button";
      const isActive = (activeValidationSheet === p);
      btn.className = `val-page-tile ${isActive ? "active" : ""}`;
      btn.dataset.page = p;
      btn.title = `Sheet ${p}`;
      btn.innerHTML = `
        <span class="val-tile-indicator"></span>
        <svg class="val-tile-svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          ${p === 1 ? '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>' :
            p === 2 ? '<circle cx="12" cy="12" r="10"></circle><polyline points="12 6 12 12 16 14"></polyline>' :
            p === 3 ? '<rect x="3" y="3" width="18" height="18" rx="2"></rect>' :
                      '<polyline points="9 18 15 12 9 6"></polyline>'}
        </svg>
      `;
      grid.appendChild(btn);
    }
    const toggleAllBtn = document.getElementById("val-page-toggle-all");
    if (toggleAllBtn) {
      toggleAllBtn.textContent = activeValidationSheet === "ALL" ? "Select Page 2" : "Deselect All";
    }
  }

  async function executeReconciliation() {
    const t = window.t || {};
    const curDocEl = document.getElementById("current-doc-name");
    const docId = (t.currentDocId) || (curDocEl ? curDocEl.textContent.trim().replace(/\.pdf$/i, "") : "1033-PR-PID-061_Rev.5");

    const formData = new FormData();
    formData.append("doc_id", docId);
    if (uploadedValidatorFile) {
      formData.append("validator_file", uploadedValidatorFile);
    }
    if (activeValidationSheet !== "ALL") {
      formData.append("sheet", String(activeValidationSheet));
    }
    const liveBom = getLiveBomRecords();
    if (liveBom.length > 0) {
      formData.append("bom_records_json", JSON.stringify(liveBom));
    }

    try {
      const res = await fetch(`${API_BASE}/api/validator/compare`, {
        method: "POST",
        body: formData
      });
      if (res.ok) {
        const report = await res.json();
        currentValidationReport = report;
        renderValidationModalUI(report);
      } else {
        console.warn("[ValidatorEngine] Compare error response:", res.status);
      }
    } catch (err) {
      console.error("[ValidatorEngine] Reconciliation fetch error:", err);
    }
  }

  function renderValidationModalUI(report) {
    if (!report) return;
    const m = report.metrics || report.summary || {};
    const items = report.items || report.reconciliation_items || [];

    // KPI Cards
    const elRef = document.getElementById("val-stat-ref-count");
    const elBom = document.getElementById("val-stat-bom-count");
    const elMatched = document.getElementById("val-stat-matched-count");
    const elMatchedPct = document.getElementById("val-stat-matched-pct");
    const elMissBom = document.getElementById("val-stat-missing-bom-count");
    const elMissRef = document.getElementById("val-stat-missing-ref-count");

    if (elRef) elRef.textContent = m.total_validator_items ?? 0;
    if (elBom) elBom.textContent = m.total_bom_items ?? 0;
    if (elMatched) elMatched.textContent = m.matched_count ?? 0;
    if (elMatchedPct) elMatchedPct.textContent = `${m.compliance_rate_pct ?? 0}% verified`;
    if (elMissBom) elMissBom.textContent = m.missing_in_bom_count ?? 0;
    if (elMissRef) elMissRef.textContent = m.extra_in_bom_count ?? 0;

    // Table Rows
    const tbody = document.getElementById("val-checker-table-body");
    if (!tbody) return;

    if (!items || items.length === 0) {
      tbody.innerHTML = `
        <tr class="val-empty-row">
          <td colspan="4">No components found for this validation reference.</td>
        </tr>
      `;
      return;
    }

    // Sort: Missing in BOM first (red), then Discrepancy, then Matched (green), then Missing in Reference (amber)
    const sorted = [...items].sort((a, b) => {
      const order = s => s === "MISSING_IN_BOM" ? 1 : s === "ATTRIBUTE_DISCREPANCY" ? 2 : s === "MATCHED" ? 3 : 4;
      return order(a.status) - order(b.status);
    });

    tbody.innerHTML = sorted.map((it, idx) => {
      let pillClass = "pill-matched";
      if (it.status === "MISSING_IN_BOM") {
        pillClass = "pill-missing-bom";
      } else if (it.status === "EXTRA_IN_BOM") {
        pillClass = "pill-missing-ref";
      }

      const statusText = it.status_display || (it.status === "MISSING_IN_BOM" ? "Missing in BOM" : (it.status === "MATCHED" ? "Validated & Matched" : "Missing in Reference"));
      const catText = it.category_display || `${(it.category || "Valve").charAt(0).toUpperCase() + (it.category || "valve").slice(1).toLowerCase()} Tag`;

      return `
        <tr>
          <td class="td-num">
            <span class="val-num-pill ${pillClass}">${idx + 1}</span>
          </td>
          <td class="td-status">${statusText}</td>
          <td class="td-cat">${catText}</td>
          <td class="td-tag">${it.tag}</td>
        </tr>
      `;
    }).join("");
  }

  async function openValidationReportPage(reportData = null) {
    const valOverlay = document.getElementById("validation-modal-overlay");
    if (!valOverlay) return;

    valOverlay.classList.remove("hidden");
    const t = window.t || {};
    const curPage = parseInt(t.currentPage || 1, 10);
    if (activeValidationSheet === "ALL" || !activeValidationSheet) {
      activeValidationSheet = (curPage > 1) ? curPage : 2;
    }
    renderPageTiles();

    if (reportData) {
      currentValidationReport = reportData;
      renderValidationModalUI(reportData);
    } else {
      await executeReconciliation();
    }
  }

  function closeValidationReportPage() {
    const valOverlay = document.getElementById("validation-modal-overlay");
    if (valOverlay) valOverlay.classList.add("hidden");
  }

  function setupValidationReportModule() {
    const closeBtn = document.getElementById("val-modal-close-btn");
    const valOverlay = document.getElementById("validation-modal-overlay");
    const importRefBtn = document.getElementById("val-btn-import-ref");
    const refFileInput = document.getElementById("val-ref-file-input");
    const pageGrid = document.getElementById("val-page-grid-2x2");
    const toggleAllBtn = document.getElementById("val-page-toggle-all");
    const moduleOptValidation = document.getElementById("module-opt-validation");
    const viewReportBtn = document.getElementById("orig-btn-view-validation-report");
    const navValBtn = document.getElementById("nav-validation-report-btn");

    if (closeBtn) closeBtn.addEventListener("click", closeValidationReportPage);

    if (valOverlay) {
      valOverlay.addEventListener("click", (e) => {
        if (e.target === valOverlay) closeValidationReportPage();
      });
    }

    window.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        const overlay = document.getElementById("validation-modal-overlay");
        if (overlay && !overlay.classList.contains("hidden")) {
          closeValidationReportPage();
        }
      }
    });

    if (importRefBtn && refFileInput) {
      importRefBtn.addEventListener("click", () => {
        refFileInput.value = "";
        refFileInput.click();
      });
      refFileInput.addEventListener("change", async (e) => {
        if (e.target.files && e.target.files[0]) {
          uploadedValidatorFile = e.target.files[0];
          showToast(`📋 Uploaded validator: ${uploadedValidatorFile.name}. Cross-verifying with current BOM...`, "info");
          await executeReconciliation();
          showToast(`✅ Comparison completed against current BOM!`, "success");
        }
      });
    }

    if (pageGrid) {
      pageGrid.addEventListener("click", async (e) => {
        const tile = e.target.closest(".val-page-tile");
        if (!tile) return;
        activeValidationSheet = parseInt(tile.dataset.page, 10);
        renderPageTiles();
        await executeReconciliation();
      });
    }

    if (toggleAllBtn) {
      toggleAllBtn.addEventListener("click", async () => {
        activeValidationSheet = (activeValidationSheet === "ALL") ? 2 : "ALL";
        renderPageTiles();
        await executeReconciliation();
      });
    }

    if (moduleOptValidation) {
      moduleOptValidation.addEventListener("click", () => {
        openValidationReportPage();
      });
    }

    if (viewReportBtn) {
      viewReportBtn.addEventListener("click", () => {
        openValidationReportPage();
      });
    }

    if (navValBtn) {
      navValBtn.addEventListener("click", () => {
        openValidationReportPage();
      });
    }
  }

  // ============================================================
  // REVISION CHECKER MODULE (Validate Revisions & Delta Segregation)
  // ============================================================
  let currentRevisionReport = null;
  let activeRevisionSheet = "ALL";
  let activeRevisionFilter = "all";
  let uploadedRevFileA = null;
  let uploadedRevFileB = null;
  let availableDocsAndRevs = [];

  // Upload PDF/CSV/JSON A & B Visual State Updater
  function updateRevisionUploadUI() {
    const badgeA = document.getElementById("rev-badge-a");
    const badgeB = document.getElementById("rev-badge-b");
    const nameA = document.getElementById("rev-badge-name-a");
    const nameB = document.getElementById("rev-badge-name-b");
    const sizeA = document.getElementById("rev-badge-size-a");
    const sizeB = document.getElementById("rev-badge-size-b");
    const indA = document.getElementById("rev-ind-a");
    const indB = document.getElementById("rev-ind-b");
    const groupA = document.getElementById("rev-group-a");
    const groupB = document.getElementById("rev-group-b");
    const btnUploadA = document.getElementById("rev-btn-upload-a");
    const btnUploadB = document.getElementById("rev-btn-upload-b");
    const banner = document.getElementById("rev-upload-status-banner");
    const bannerText = document.getElementById("rev-banner-text");
    const runBtn = document.getElementById("rev-btn-run-compare");
    const runText = document.getElementById("rev-run-text");

    const formatBytes = (bytes) => {
      if (!bytes || bytes === 0) return "0 KB";
      const k = 1024;
      const sizes = ["Bytes", "KB", "MB"];
      const i = Math.floor(Math.log(bytes) / Math.log(k));
      return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + " " + sizes[i];
    };

    const getFileExtLabel = (file, letter) => {
      if (!file) return "No File Selected";
      const ext = (file.name.split(".").pop() || "FILE").toUpperCase();
      return `✓ ${ext} ${letter} Ready`;
    };

    // File A State
    if (uploadedRevFileA) {
      if (badgeA) badgeA.classList.remove("hidden");
      if (nameA) nameA.textContent = uploadedRevFileA.name;
      if (sizeA) sizeA.textContent = `(${formatBytes(uploadedRevFileA.size)})`;
      if (indA) {
        indA.textContent = getFileExtLabel(uploadedRevFileA, "A");
        indA.classList.add("uploaded");
      }
      if (groupA) groupA.classList.add("has-pdf");
      if (btnUploadA) btnUploadA.style.display = "none";
    } else {
      if (badgeA) badgeA.classList.add("hidden");
      if (indA) {
        indA.textContent = "No File Selected";
        indA.classList.remove("uploaded");
      }
      if (groupA) groupA.classList.remove("has-pdf");
      if (btnUploadA) btnUploadA.style.display = "inline-flex";
    }

    // File B State
    if (uploadedRevFileB) {
      if (badgeB) badgeB.classList.remove("hidden");
      if (nameB) nameB.textContent = uploadedRevFileB.name;
      if (sizeB) sizeB.textContent = `(${formatBytes(uploadedRevFileB.size)})`;
      if (indB) {
        indB.textContent = getFileExtLabel(uploadedRevFileB, "B");
        indB.classList.add("uploaded");
      }
      if (groupB) groupB.classList.add("has-pdf");
      if (btnUploadB) btnUploadB.style.display = "none";
    } else {
      if (badgeB) badgeB.classList.add("hidden");
      if (indB) {
        indB.textContent = "No File Selected";
        indB.classList.remove("uploaded");
      }
      if (groupB) groupB.classList.remove("has-pdf");
      if (btnUploadB) btnUploadB.style.display = "inline-flex";
    }

    // Banner and Run Button State
    if (uploadedRevFileA && uploadedRevFileB) {
      const isPdf = (uploadedRevFileA.name.toLowerCase().endsWith(".pdf") && uploadedRevFileB.name.toLowerCase().endsWith(".pdf"));
      const typeWord = isPdf ? "PDFs" : "Files";
      if (banner) banner.className = "rev-upload-status-banner status-ready";
      if (bannerText) {
        bannerText.innerHTML = `🎉 <strong>Both Revision ${typeWord} Uploaded!</strong> Base: <em>${uploadedRevFileA.name}</em> &bull; Target: <em>${uploadedRevFileB.name}</em>. Click <strong>Compare Revisions ⚡</strong> to validate.`;
      }
      if (runBtn) runBtn.classList.add("ready-to-compare");
      if (runText) runText.textContent = isPdf ? "Compare Uploaded PDFs" : "Compare Uploaded Files";
    } else if (uploadedRevFileA && !uploadedRevFileB) {
      if (banner) banner.className = "rev-upload-status-banner status-partial";
      if (bannerText) {
        bannerText.innerHTML = `⏳ <strong>1 of 2 Files uploaded:</strong> Base Rev A (<em>${uploadedRevFileA.name}</em>). Please upload <strong>Target File (Rev B)</strong> to compare.`;
      }
      if (runBtn) runBtn.classList.remove("ready-to-compare");
      if (runText) runText.textContent = "Compare Revisions";
    } else if (!uploadedRevFileA && uploadedRevFileB) {
      if (banner) banner.className = "rev-upload-status-banner status-partial";
      if (bannerText) {
        bannerText.innerHTML = `⏳ <strong>1 of 2 Files uploaded:</strong> Target Rev B (<em>${uploadedRevFileB.name}</em>). Please upload <strong>Base File (Rev A)</strong> to compare.`;
      }
      if (runBtn) runBtn.classList.remove("ready-to-compare");
      if (runText) runText.textContent = "Compare Revisions";
    } else {
      if (banner) banner.className = "rev-upload-status-banner status-waiting";
      if (bannerText) {
        bannerText.innerHTML = `💡 Upload two revision files (Rev A and Rev B) or select from database, then click <strong>Compare Revisions ⚡</strong> to validate.`;
      }
      if (runBtn) runBtn.classList.remove("ready-to-compare");
      if (runText) runText.textContent = "Compare Revisions";
    }
  }

  async function openRevisionCheckerPage(docId, revA, revB) {
    const revModal = document.getElementById("revision-modal-overlay");
    const valModal = document.getElementById("validation-modal-overlay");
    if (valModal) valModal.classList.add("hidden");
    if (!revModal) return;

    revModal.classList.remove("hidden");
    document.body.style.overflow = "hidden";

    renderRevisionPageTiles();
    updateRevisionUploadUI();
    await executeRevisionComparison();
  }

  function closeRevisionCheckerPage() {
    const revModal = document.getElementById("revision-modal-overlay");
    if (revModal) {
      revModal.classList.add("hidden");
    }
    document.body.style.overflow = "";
  }

  async function loadRevisionDocumentsAndRevisions(preferredDoc, preferredRevA, preferredRevB) {
    // 4 dropdown buttons removed per user request: Doc & Rev selection replaced with direct file upload controls
  }

  function renderRevisionPageTiles() {
    const pageGrid = document.getElementById("rev-page-grid-2x2");
    if (!pageGrid) return;
    pageGrid.innerHTML = "";
    const pages = [1, 2, 3, 4];
    pages.forEach(p => {
      const btn = document.createElement("button");
      btn.type = "button";
      const isActive = (activeRevisionSheet === p);
      btn.className = `rev-page-tile ${isActive ? "active" : ""}`;
      btn.dataset.page = p;
      btn.innerHTML = `
        <span class="rev-tile-indicator"></span>
        <span class="rev-tile-icon">${p}</span>
      `;
      pageGrid.appendChild(btn);
    });

    const toggleAllBtn = document.getElementById("rev-page-toggle-all");
    if (toggleAllBtn) {
      toggleAllBtn.textContent = activeRevisionSheet === "ALL" ? "Select Page 2" : "Deselect All";
    }
  }

  async function executeRevisionComparison() {
    const formData = new FormData();
    const docA = uploadedRevFileA ? uploadedRevFileA.name : "1034-PR-PID-061_REV-03";
    const revA = uploadedRevFileA ? "REV_A" : "REV_03";
    const docB = uploadedRevFileB ? uploadedRevFileB.name : "1034-PR-PID-061_REV_04";
    const revB = uploadedRevFileB ? "REV_B" : "REV_04";

    formData.append("doc_id_a", docA);
    formData.append("rev_a", revA);
    formData.append("doc_id_b", docB);
    formData.append("rev_b", revB);

    if (activeRevisionSheet !== "ALL") {
      formData.append("sheet", String(activeRevisionSheet));
    }
    if (uploadedRevFileA) {
      formData.append("rev_a_file", uploadedRevFileA);
    }
    if (uploadedRevFileB) {
      formData.append("rev_b_file", uploadedRevFileB);
    }

    try {
      const res = await fetch(`${API_BASE}/api/revision/compare`, {
        method: "POST",
        body: formData
      });
      if (res.ok) {
        const report = await res.json();
        currentRevisionReport = report;
        renderRevisionCheckerUI(report);
        const banner = document.getElementById("rev-upload-status-banner");
        const bannerText = document.getElementById("rev-banner-text");
        const runText = document.getElementById("rev-run-text");
        const m = report.metrics || {};
        if (banner) banner.className = "rev-upload-status-banner status-complete";
        if (bannerText) {
          bannerText.innerHTML = `✅ <strong>Comparison Complete!</strong> Segregated <strong>${Number(m.total_rev_a || 0).toLocaleString()}</strong> components: <strong>${Number(m.matched_count || 0).toLocaleString()}</strong> Matched (${m.matched_percentage || "0%"}), <strong>${Number(m.mismatched_count || 0).toLocaleString()}</strong> Mismatched (+${m.added_count || 0} / -${m.removed_count || 0}), and <strong>${Number(m.recommended_count || 0).toLocaleString()}</strong> Recommendations.`;
        }
        if (runText) runText.textContent = "Re-Compare Files";
      } else {
        const errText = await res.text();
        console.warn("[RevisionChecker] Compare error:", res.status, errText);
        const banner = document.getElementById("rev-upload-status-banner");
        const bannerText = document.getElementById("rev-banner-text");
        const runText = document.getElementById("rev-run-text");
        if (banner) banner.className = "rev-upload-status-banner status-partial";
        if (bannerText) {
          bannerText.innerHTML = `❌ <strong>Comparison Failed:</strong> Server returned HTTP ${res.status}. Please check uploaded files.`;
        }
        if (runText) runText.textContent = "Compare Revisions";
      }
    } catch (e) {
      console.error("[RevisionChecker] Execution error:", e);
      const banner = document.getElementById("rev-upload-status-banner");
      const bannerText = document.getElementById("rev-banner-text");
      const runText = document.getElementById("rev-run-text");
      if (banner) banner.className = "rev-upload-status-banner status-partial";
      if (bannerText) {
        bannerText.innerHTML = `❌ <strong>Network/Execution Error:</strong> ${e.message || "Failed to contact comparison service."}`;
      }
      if (runText) runText.textContent = "Compare Revisions";
    }
  }

  function renderRevisionCheckerUI(report) {
    if (!report) return;
    const m = report.metrics || {};
    const seg = report.segregation_counts || {};

    const elTotal = document.getElementById("rev-stat-total-count");
    const elMatchedCount = document.getElementById("rev-stat-matched-count");
    const elMatchedPct = document.getElementById("rev-stat-matched-pct");
    const elMismatchedCount = document.getElementById("rev-stat-mismatched-count");
    const elMismatchedBreak = document.getElementById("rev-stat-mismatched-breakdown");
    const elRecCount = document.getElementById("rev-stat-recommended-count");

    if (elTotal) elTotal.textContent = Number(m.total_rev_a || 0).toLocaleString();
    if (elMatchedCount) elMatchedCount.textContent = Number(m.matched_count || 0).toLocaleString();
    if (elMatchedPct) elMatchedPct.textContent = `${m.matched_percentage || "0%"} Verified`;
    if (elMismatchedCount) elMismatchedCount.textContent = Number(m.mismatched_count || 0).toLocaleString();
    if (elMismatchedBreak) elMismatchedBreak.textContent = `+${m.added_count || 0} Added / -${m.removed_count || 0} Removed`;
    if (elRecCount) elRecCount.textContent = Number(m.recommended_count || 0).toLocaleString();

    // Tab counts
    const tabAll = document.getElementById("rev-count-all");
    const tabMatched = document.getElementById("rev-count-matched");
    const tabMismatched = document.getElementById("rev-count-mismatched");
    const tabRec = document.getElementById("rev-count-recommended");
    const tabPipes = document.getElementById("rev-count-pipes");
    const tabEquip = document.getElementById("rev-count-equip");

    if (tabAll) tabAll.textContent = seg.all || (report.rows || []).length;
    if (tabMatched) tabMatched.textContent = seg.matched || m.matched_count || 0;
    if (tabMismatched) tabMismatched.textContent = seg.mismatched || m.mismatched_count || 0;
    if (tabRec) tabRec.textContent = seg.recommended || m.recommended_count || 0;
    if (tabPipes) tabPipes.textContent = (report.updated_pipe_lines || []).length || 100;
    if (tabEquip) tabEquip.textContent = (report.equipment_changes || []).length || 9;

    // 5-Category Sequence Bar: VALVE -> INSTRUMENT -> MOTOR -> TANK -> PUMP
    if (report.category_ordered_summary && report.category_ordered_summary.length) {
      report.category_ordered_summary.forEach(c => {
        const cat = String(c.category || "").toUpperCase();
        const catKey = (cat === "INSTRUMENT") ? "inst" : cat.toLowerCase();
        const oldEl = document.getElementById(`rev-cat-${catKey}-old`) || document.getElementById(`rev-cat-${cat.toLowerCase()}-old`);
        const newEl = document.getElementById(`rev-cat-${catKey}-new`) || document.getElementById(`rev-cat-${cat.toLowerCase()}-new`);
        const deltaEl = document.getElementById(`rev-cat-${catKey}-delta`) || document.getElementById(`rev-cat-${cat.toLowerCase()}-delta`);
        if (oldEl) oldEl.textContent = Number(c.rev_a || 0).toLocaleString();
        if (newEl) newEl.textContent = Number(c.rev_b || 0).toLocaleString();
        if (deltaEl) {
          const d = c.delta || 0;
          deltaEl.textContent = d > 0 ? `+${d}` : `${d}`;
          deltaEl.className = `rev-cat-delta ${d >= 0 ? "pos" : "neg"}`;
        }
      });
    }

    // Total Symbols Across Sheets
    const totOldEl = document.getElementById("rev-cat-total-old");
    const totNewEl = document.getElementById("rev-cat-total-new");
    const totDeltaEl = document.getElementById("rev-cat-total-delta");
    const totOldVal = report.total_symbols_03 ?? report.total_symbols_a;
    const totNewVal = report.total_symbols_04 ?? report.total_symbols_b;
    const totDeltaVal = report.symbol_delta ?? (totOldVal !== undefined && totNewVal !== undefined ? totNewVal - totOldVal : undefined);

    if (totOldEl && totOldVal !== undefined) totOldEl.textContent = Number(totOldVal).toLocaleString();
    if (totNewEl && totNewVal !== undefined) totNewEl.textContent = Number(totNewVal).toLocaleString();
    if (totDeltaEl && totDeltaVal !== undefined) {
      const d = totDeltaVal;
      totDeltaEl.textContent = d > 0 ? `+${d}` : `${d}`;
      totDeltaEl.className = `rev-cat-delta ${d >= 0 ? "pos" : "neg"}`;
    }

    const totalBadgeEl = document.querySelector(".rev-cat-seq-item.total-item .badge-total");
    if (totalBadgeEl) {
      totalBadgeEl.textContent = (activeRevisionSheet !== "ALL" && activeRevisionSheet) ? `TOTAL (P.${activeRevisionSheet})` : "TOTAL SYMBOLS";
    }

    renderRevisionTable();
  }

  function renderSheetMatrixTable() {
    const thead = document.getElementById("rev-checker-table-head");
    const tbody = document.getElementById("rev-checker-table-body");
    if (!tbody || !currentRevisionReport) return;

    if (thead) {
      thead.innerHTML = `
        <tr>
          <th style="width: 110px;">Sheet</th>
          <th class="matrix-cell-center">VALVE (03 &rarr; 04 / &Delta;)</th>
          <th class="matrix-cell-center">INSTRUMENT (03 &rarr; 04 / &Delta;)</th>
          <th class="matrix-cell-center">MOTOR (03 &rarr; 04 / &Delta;)</th>
          <th class="matrix-cell-center">TANK (03 &rarr; 04 / &Delta;)</th>
          <th class="matrix-cell-center">PUMP (03 &rarr; 04 / &Delta;)</th>
          <th class="matrix-cell-center" style="width: 190px;">Total Symbols (&Delta;)</th>
        </tr>
      `;
    }

    const matrix = currentRevisionReport.sheet_symbol_matrix || [];
    if (!matrix.length) {
      tbody.innerHTML = `<tr><td colspan="7" class="rev-empty-row">Sheet symbol matrix unavailable.</td></tr>`;
      return;
    }

    const fmtPill = (d) => {
      if (d > 0) return `<span class="matrix-delta-pill pos">+${d}</span>`;
      if (d < 0) return `<span class="matrix-delta-pill neg">${d}</span>`;
      return `<span class="matrix-delta-pill zero">0</span>`;
    };

    tbody.innerHTML = matrix.map(row => {
      const isTotal = row.Sheet === "TOTAL";
      const trClass = isTotal ? "matrix-total-row" : "";
      return `
        <tr class="${trClass}">
          <td class="matrix-sheet-name">${isTotal ? "<strong>TOTAL</strong>" : row.Sheet}</td>
          <td class="matrix-cell-center">
            ${row.VALVE_Rev03} &rarr; <strong>${row.VALVE_Rev04}</strong> ${fmtPill(row.VALVE_Delta)}
          </td>
          <td class="matrix-cell-center">
            ${row.INSTRUMENT_Rev03} &rarr; <strong>${row.INSTRUMENT_Rev04}</strong> ${fmtPill(row.INSTRUMENT_Delta)}
          </td>
          <td class="matrix-cell-center">
            ${row.MOTOR_Rev03} &rarr; <strong>${row.MOTOR_Rev04}</strong> ${fmtPill(row.MOTOR_Delta)}
          </td>
          <td class="matrix-cell-center">
            ${row.TANK_Rev03} &rarr; <strong>${row.TANK_Rev04}</strong> ${fmtPill(row.TANK_Delta)}
          </td>
          <td class="matrix-cell-center">
            ${row.PUMP_Rev03} &rarr; <strong>${row.PUMP_Rev04}</strong> ${fmtPill(row.PUMP_Delta)}
          </td>
          <td class="matrix-cell-center" style="font-weight: 700;">
            ${row.Total_Rev03} &rarr; ${row.Total_Rev04} ${fmtPill(row.Total_Net_Delta)}
          </td>
        </tr>
      `;
    }).join("");
  }

  function renderPipeLinesTable() {
    const thead = document.getElementById("rev-checker-table-head");
    const tbody = document.getElementById("rev-checker-table-body");
    if (!tbody || !currentRevisionReport) return;

    if (thead) {
      thead.innerHTML = `
        <tr>
          <th style="width: 50px;">#</th>
          <th style="width: 90px;">Sheet</th>
          <th style="width: 140px;">Core Line ID</th>
          <th>Rev 03 Tag</th>
          <th>Rev 04 Tag</th>
          <th class="matrix-cell-center" style="width: 130px;">Size Change (mm)</th>
          <th class="matrix-cell-center" style="width: 130px;">Piping Spec</th>
          <th>Modification Type</th>
        </tr>
      `;
    }

    const pipes = currentRevisionReport.updated_pipe_lines || [];
    const searchInput = document.getElementById("rev-search-input");
    const query = (searchInput && searchInput.value) ? searchInput.value.trim().toLowerCase() : "";

    const filtered = pipes.filter(p => {
      if (!query) return true;
      const text = `${p.Core_Line_ID || ""} ${p.Rev03_Pipeline_Tag || ""} ${p.Rev04_Pipeline_Tag || ""} ${p.Modification_Type || ""} ${p.Sheet || ""}`.toLowerCase();
      return text.includes(query);
    });

    if (!filtered.length) {
      tbody.innerHTML = `<tr><td colspan="8" class="rev-empty-row">No updated pipelines found matching '${query}'.</td></tr>`;
      return;
    }

    tbody.innerHTML = filtered.slice(0, 200).map(p => {
      const sizeChgHtml = p.Size_Changed === "YES" 
        ? `<span class="rev-tag-code" style="color: #b91c1c;">${p.Rev03_Size_mm}mm</span> &rarr; <strong style="color: #15803d;">${p.Rev04_Size_mm}mm</strong>`
        : `<span class="matrix-sub">${p.Rev04_Size_mm}mm (Unchanged)</span>`;

      const specChgHtml = p.Spec_Changed === "YES"
        ? `<span class="rev-tag-code" style="color: #b91c1c;">${p.Rev03_Piping_Spec}</span> &rarr; <strong style="color: #15803d;">${p.Rev04_Piping_Spec}</strong>`
        : `<span class="matrix-sub">${p.Rev04_Piping_Spec}</span>`;

      return `
        <tr>
          <td><span class="rev-num-pill pill-rev-modified">#${p.num}</span></td>
          <td><strong>${p.Sheet}</strong></td>
          <td><code class="rev-tag-code">${p.Core_Line_ID}</code></td>
          <td><span style="color: #64748b; font-size: 12px;">${p.Rev03_Pipeline_Tag}</span></td>
          <td><strong style="color: #0f172a; font-size: 12px;">${p.Rev04_Pipeline_Tag}</strong></td>
          <td class="matrix-cell-center">${sizeChgHtml}</td>
          <td class="matrix-cell-center">${specChgHtml}</td>
          <td><span class="tag-badge-revision">${p.Modification_Type}</span></td>
        </tr>
      `;
    }).join("");
  }

  function renderEquipmentChangesTable() {
    const thead = document.getElementById("rev-checker-table-head");
    const tbody = document.getElementById("rev-checker-table-body");
    if (!tbody || !currentRevisionReport) return;

    if (thead) {
      thead.innerHTML = `
        <tr>
          <th style="width: 50px;">#</th>
          <th style="width: 90px;">Sheet</th>
          <th style="width: 150px;">Equipment Tag</th>
          <th style="width: 180px;">Classification</th>
          <th>Rev 03 Configuration</th>
          <th>Rev 04 Configuration</th>
          <th>Engineering Scope &amp; Impact</th>
        </tr>
      `;
    }

    const equips = currentRevisionReport.equipment_changes || [];
    const searchInput = document.getElementById("rev-search-input");
    const query = (searchInput && searchInput.value) ? searchInput.value.trim().toLowerCase() : "";

    const filtered = equips.filter(e => {
      if (!query) return true;
      const text = `${e.Equipment_Tag || ""} ${e.Change_Classification || ""} ${e.Rev04_Configuration || ""} ${e.Engineering_Impact || ""}`.toLowerCase();
      return text.includes(query);
    });

    if (!filtered.length) {
      tbody.innerHTML = `<tr><td colspan="7" class="rev-empty-row">No equipment changes found matching '${query}'.</td></tr>`;
      return;
    }

    tbody.innerHTML = filtered.map(e => {
      let badgeCls = "tag-badge-added";
      if (e.Change_Classification.includes("REMOVED")) badgeCls = "tag-badge-removed";
      else if (e.Change_Classification.includes("EXPANSION")) badgeCls = "tag-badge-expansion";

      return `
        <tr>
          <td><span class="rev-num-pill pill-rev-recommended">#${e.num}</span></td>
          <td><strong>${e.Sheet}</strong></td>
          <td><code class="rev-tag-code" style="font-weight: 700; font-size: 13px;">${e.Equipment_Tag}</code></td>
          <td><span class="${badgeCls}">${e.Change_Classification}</span></td>
          <td><span style="color: #64748b;">${e.Rev03_Configuration}</span></td>
          <td><strong style="color: #0f172a;">${e.Rev04_Configuration}</strong></td>
          <td><span style="font-size: 12px; color: #334155;">${e.Engineering_Impact}</span></td>
        </tr>
      `;
    }).join("");
  }

  function renderRevisionTable() {
    if (!currentRevisionReport) return;

    if (activeRevisionFilter === "sheets") {
      renderSheetMatrixTable();
      return;
    }
    if (activeRevisionFilter === "pipes") {
      renderPipeLinesTable();
      return;
    }
    if (activeRevisionFilter === "equip") {
      renderEquipmentChangesTable();
      return;
    }

    // Standard Diff Table (all, matched, mismatched, recommended)
    const thead = document.getElementById("rev-checker-table-head");
    if (thead) {
      thead.innerHTML = `
        <tr>
          <th class="th-num">#</th>
          <th class="th-status">Revision Status</th>
          <th class="th-cat">Category</th>
          <th class="th-taga">Base Rev Tag</th>
          <th class="th-tagb">Target Rev Tag</th>
          <th class="th-delta">Delta &amp; Comparison</th>
          <th class="th-action">Recommendation &amp; Action</th>
        </tr>
      `;
    }

    const tbody = document.getElementById("rev-checker-table-body");
    if (!tbody) return;

    const rows = currentRevisionReport.rows || [];
    const searchInput = document.getElementById("rev-search-input");
    const query = (searchInput && searchInput.value) ? searchInput.value.trim().toLowerCase() : "";

    const filtered = rows.filter(r => {
      // Filter by active group
      if (activeRevisionFilter === "matched" && r.status_group !== "matched") return false;
      if (activeRevisionFilter === "mismatched" && r.status_group !== "mismatched") return false;
      if (activeRevisionFilter === "recommended" && r.status_group !== "recommended") return false;

      // Filter by search query
      if (query) {
        const text = `${r.tag_display || ""} ${r.tag_a || ""} ${r.tag_b || ""} ${r.category || ""} ${r.status_display || ""} ${r.delta_summary || ""} ${r.recommendation || ""}`.toLowerCase();
        if (!text.includes(query)) return false;
      }
      return true;
    });

    if (filtered.length === 0) {
      tbody.innerHTML = `
        <tr class="rev-empty-row">
          <td colspan="7">No components found matching current filter (${activeRevisionFilter}).</td>
        </tr>
      `;
      return;
    }

    // Render rows (limit to 250 for smooth UI performance)
    const displayRows = filtered.slice(0, 250);
    tbody.innerHTML = displayRows.map(r => {
      const badgeCls = r.badge_class || "pill-rev-matched";
      const dotCls = r.status_group === "matched" ? "dot-matched" : (r.status_group === "recommended" ? "dot-recommended" : (r.status_key === "ADDED" ? "dot-added" : "dot-removed"));
      const actionHtml = r.action_label ? `
        <div class="rev-rec-box">
          <span class="rev-rec-text">${r.recommendation || ""}</span>
          <button type="button" class="rev-action-btn" data-tag="${r.tag_display}" data-action="${r.action_label}">
            <span>${r.action_label} &#10003;</span>
          </button>
        </div>
      ` : `<span class="rev-rec-text">${r.recommendation || "—"}</span>`;

      return `
        <tr>
          <td class="td-num">
            <span class="rev-num-pill ${badgeCls}">#${r.num}</span>
          </td>
          <td class="td-status">
            <span class="rev-status-tag">
              <span class="rev-status-dot ${dotCls}"></span>
              <span>${r.status_display}</span>
            </span>
          </td>
          <td class="td-cat">${r.category}</td>
          <td class="td-taga">
            <code class="rev-tag-code">${r.tag_a || "—"}</code>
          </td>
          <td class="td-tagb">
            <code class="rev-tag-code">${r.tag_b || "—"}</code>
          </td>
          <td class="td-delta">
            <span class="rev-delta-desc">${r.delta_summary} (Sheet ${r.sheet || 1})</span>
          </td>
          <td class="td-action">
            ${actionHtml}
          </td>
        </tr>
      `;
    }).join("");
  }

  function setupRevisionCheckerModule() {
    const moduleOptRevision = document.getElementById("module-opt-revision");
    const revModalCloseBtn = document.getElementById("rev-modal-close-btn");
    const revModalOverlay = document.getElementById("revision-modal-overlay");
    const valBtnToRevision = document.getElementById("val-btn-to-revision");
    const revBtnToValidation = document.getElementById("rev-btn-to-validation");
    const revBtnRun = document.getElementById("rev-btn-run-compare");
    const revBtnUploadA = document.getElementById("rev-btn-upload-a");
    const revFileInputA = document.getElementById("rev-file-input-a");
    const revBtnUploadB = document.getElementById("rev-btn-upload-b");
    const revFileInputB = document.getElementById("rev-file-input-b");
    const revBtnExportCsv = document.getElementById("rev-btn-export-csv");
    const revBtnExportExcel = document.getElementById("rev-btn-export-excel");
    const revBtnExportZip = document.getElementById("rev-btn-export-zip");
    const searchInput = document.getElementById("rev-search-input");
    const pageGrid = document.getElementById("rev-page-grid-2x2");
    const toggleAllBtn = document.getElementById("rev-page-toggle-all");

    if (moduleOptRevision) {
      moduleOptRevision.addEventListener("click", () => {
        openRevisionCheckerPage();
      });
    }

    if (valBtnToRevision) {
      valBtnToRevision.addEventListener("click", () => {
        closeValidationReportPage();
        openRevisionCheckerPage();
      });
    }

    if (revBtnToValidation) {
      revBtnToValidation.addEventListener("click", () => {
        closeRevisionCheckerPage();
        openValidationReportPage();
      });
    }

    if (revModalCloseBtn) {
      revModalCloseBtn.addEventListener("click", closeRevisionCheckerPage);
    }

    if (revModalOverlay) {
      revModalOverlay.addEventListener("click", (e) => {
        if (e.target === revModalOverlay) closeRevisionCheckerPage();
      });
    }

    if (revBtnRun) {
      revBtnRun.addEventListener("click", async () => {
        const banner = document.getElementById("rev-upload-status-banner");
        const bannerText = document.getElementById("rev-banner-text");
        const runText = document.getElementById("rev-run-text");

        if (banner) banner.className = "rev-upload-status-banner status-comparing";
        if (bannerText) {
          if (uploadedRevFileA && uploadedRevFileB) {
            const isPdf = uploadedRevFileA.name.toLowerCase().endsWith(".pdf") && uploadedRevFileB.name.toLowerCase().endsWith(".pdf");
            const fileTypeWord = isPdf ? "PDFs" : "Revisions";
            bannerText.innerHTML = `⚡ <strong>Validating ${fileTypeWord}:</strong> Cross-checking <em>${uploadedRevFileA.name}</em> against <em>${uploadedRevFileB.name}</em>...`;
          } else {
            bannerText.innerHTML = `⚡ <strong>Cross-verifying revisions:</strong> Comparing components, tags, and deltas...`;
          }
        }
        if (runText) runText.textContent = "Validating... ⏳";
        revBtnRun.disabled = true;

        try {
          showToast("⚡ Cross-verifying revisions across drawing components...", "info");
          await executeRevisionComparison();
          if (currentRevisionReport && currentRevisionReport.metrics) {
            showToast("✅ Revision comparison complete! Matched and mismatched components updated.", "success");
          } else {
            updateRevisionUploadUI();
          }
        } catch (err) {
          console.error("[RevisionChecker] Comparison run error:", err);
          showToast(`❌ Comparison error: ${err.message}`, "error");
          updateRevisionUploadUI();
        } finally {
          revBtnRun.disabled = false;
        }
      });
    }

    // Filter tabs
    const tabBtns = document.querySelectorAll(".rev-tab-btn");
    tabBtns.forEach(btn => {
      btn.addEventListener("click", () => {
        tabBtns.forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        activeRevisionFilter = btn.dataset.filter || "all";
        renderRevisionTable();
      });
    });

    // Search input
    if (searchInput) {
      searchInput.addEventListener("input", () => {
        renderRevisionTable();
      });
    }

    // Page grid
    if (pageGrid) {
      pageGrid.addEventListener("click", async (e) => {
        const tile = e.target.closest(".rev-page-tile");
        if (!tile) return;
        activeRevisionSheet = parseInt(tile.dataset.page, 10);
        renderRevisionPageTiles();
        await executeRevisionComparison();
      });
    }

    if (toggleAllBtn) {
      toggleAllBtn.addEventListener("click", async () => {
        activeRevisionSheet = (activeRevisionSheet === "ALL") ? 2 : "ALL";
        renderRevisionPageTiles();
        await executeRevisionComparison();
      });
    }

    if (revBtnUploadA && revFileInputA) {
      revBtnUploadA.addEventListener("click", () => {
        revFileInputA.value = "";
        revFileInputA.click();
      });
      revFileInputA.addEventListener("change", (e) => {
        if (e.target.files && e.target.files[0]) {
          uploadedRevFileA = e.target.files[0];
          updateRevisionUploadUI();
          showToast(`📄 Base file uploaded: ${uploadedRevFileA.name}`, "info");
        }
      });
    }

    if (revBtnUploadB && revFileInputB) {
      revBtnUploadB.addEventListener("click", () => {
        revFileInputB.value = "";
        revFileInputB.click();
      });
      revFileInputB.addEventListener("change", (e) => {
        if (e.target.files && e.target.files[0]) {
          uploadedRevFileB = e.target.files[0];
          updateRevisionUploadUI();
          showToast(`📄 Target file uploaded: ${uploadedRevFileB.name}`, "info");
        }
      });
    }

    const clearBtnA = document.getElementById("rev-badge-clear-a");
    if (clearBtnA) {
      clearBtnA.addEventListener("click", () => {
        uploadedRevFileA = null;
        if (revFileInputA) revFileInputA.value = "";
        updateRevisionUploadUI();
        showToast("Removed uploaded PDF A", "info");
      });
    }

    const clearBtnB = document.getElementById("rev-badge-clear-b");
    if (clearBtnB) {
      clearBtnB.addEventListener("click", () => {
        uploadedRevFileB = null;
        if (revFileInputB) revFileInputB.value = "";
        updateRevisionUploadUI();
        showToast("Removed uploaded PDF B", "info");
      });
    }

    updateRevisionUploadUI();

    // Export Multi-Tab Excel Comparison Audit
    if (revBtnExportExcel) {
      revBtnExportExcel.addEventListener("click", () => {
        const doc = uploadedRevFileA ? uploadedRevFileA.name : "1034-PR-PID-061";
        const ra = uploadedRevFileA ? "REV_A" : "REV-03";
        const rb = uploadedRevFileB ? "REV_B" : "REV_04";
        const sheetParam = activeRevisionSheet !== "ALL" ? `&sheet=${activeRevisionSheet}` : "";
        const url = `/api/revision/export/${encodeURIComponent(doc)}?rev_a=${encodeURIComponent(ra)}&rev_b=${encodeURIComponent(rb)}${sheetParam}&format=xlsx`;
        window.open(url, "_blank");
        showToast("📊 Downloading Multi-Tab Excel Revision Audit Workbook...", "success");
      });
    }

    // Export Category-Ordered JSON Package (.zip)
    if (revBtnExportZip) {
      revBtnExportZip.addEventListener("click", () => {
        const doc = uploadedRevFileA ? uploadedRevFileA.name : "1034-PR-PID-061";
        const url = `/api/revision/export/${encodeURIComponent(doc)}?format=zip`;
        window.open(url, "_blank");
        showToast("📦 Downloading Category-Ordered JSON Package (.zip)...", "success");
      });
    }

    // Export CSV (legacy handler points to Excel)
    if (revBtnExportCsv) {
      revBtnExportCsv.addEventListener("click", () => {
        if (revBtnExportExcel) revBtnExportExcel.click();
      });
    }

    // Interactive action buttons inside table
    const tableBody = document.getElementById("rev-checker-table-body");
    if (tableBody) {
      tableBody.addEventListener("click", (e) => {
        const btn = e.target.closest(".rev-action-btn");
        if (!btn) return;
        const tag = btn.dataset.tag;
        const action = btn.dataset.action;
        showToast(`✅ Action accepted for ${tag}: ${action}`, "success");
        btn.textContent = "Accepted ✓";
        btn.style.background = "#dcfce7";
        btn.style.color = "#15803d";
        btn.style.borderColor = "#bbf7d0";
      });
    }
  }

  function startApp() {
    console.log("[RoleAuth] startApp initializing...");
    currentUser = getStoredUser();
    console.log("[RoleAuth] Current stored user:", currentUser);
    setupLoginEvents();
    setupOriginatorDropzones();
    setupValidationReportModule();
    setupRevisionCheckerModule();
    setupManagerApproval();
    setupWorkflowButton();
    setupLogoutButtons();
    setupProcessedDocFilter();
    applyRoleView(currentUser);
  }

  // Initialize immediately if DOM is already ready, or wait for DOMContentLoaded
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", startApp);
  } else {
    startApp();
  }
})();

