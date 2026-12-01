with open('Optimes-P-ID/frontend/assets/role-auth.js', 'r', encoding='utf-8') as f:
    js = f.read()

# Check gotoViewerBtn section:
old_goto = '''    if (gotoViewerBtn) {
      gotoViewerBtn.addEventListener("click", () => {
        closeValidationReportPage();
        saveUser(ROLES.Reviewer);
        applyRoleView(ROLES.Reviewer);
        const docId = currentValidationReport?.metadata?.document_id || "Mam\'s_PID";'''

new_goto = '''    if (gotoViewerBtn) {
      gotoViewerBtn.addEventListener("click", () => {
        closeValidationReportPage();
        // Keep active role
        const docId = currentValidationReport?.metadata?.document_id || "Mam\'s_PID";'''

js_norm = js.replace('\r\n', '\n')
old_goto_norm = old_goto.replace('\r\n', '\n')
new_goto_norm = new_goto.replace('\r\n', '\n')

if old_goto_norm in js_norm:
    js_norm = js_norm.replace(old_goto_norm, new_goto_norm, 1)
    print("Updated gotoViewerBtn to preserve user role")
else:
    print("Note: gotoViewerBtn pattern not matched directly")

# Check closeValidationReportPage
old_close = '''  function closeValidationReportPage() {
    const reportView = document.getElementById("view-validation-report");
    const appWorkspace = document.getElementById("app-workspace");
    const topNav = document.getElementById("top-nav");
    if (reportView) {
      reportView.classList.add("hidden");
      reportView.style.display = "none";
    }
    if (appWorkspace) {
      appWorkspace.classList.remove("hidden");
      appWorkspace.style.display = "";
    }
    if (topNav) {
      topNav.classList.remove("hidden");
      topNav.style.display = "";
    }
    setTimeout(() => window.dispatchEvent(new Event("resize")), 100);
  }'''

new_close = '''  function closeValidationReportPage() {
    const reportView = document.getElementById("view-validation-report");
    const appWorkspace = document.getElementById("app-workspace");
    const topNav = document.getElementById("top-nav");
    const appView = document.getElementById("app");
    if (reportView) {
      reportView.classList.add("hidden");
      reportView.style.display = "none";
    }
    if (appView) {
      appView.classList.remove("hidden");
      appView.style.display = "";
    }
    if (appWorkspace) {
      appWorkspace.classList.remove("hidden");
      appWorkspace.style.display = "";
    }
    if (topNav) {
      topNav.classList.remove("hidden");
      topNav.style.display = "";
    }
    setTimeout(() => window.dispatchEvent(new Event("resize")), 100);
  }'''

old_close_norm = old_close.replace('\r\n', '\n')
new_close_norm = new_close.replace('\r\n', '\n')

if old_close_norm in js_norm:
    js_norm = js_norm.replace(old_close_norm, new_close_norm, 1)
    print("Updated closeValidationReportPage to unhide appView")
else:
    print("Note: closeValidationReportPage pattern not matched directly")

# Add upload access section wiring before line:
# // 7. Category Filter Tabs
target_needle = '// 7. Category Filter Tabs'
upload_wiring = '''    // 6b. Validation Page Direct Uploads & Reconciliation
    let validationUploadFiles = {
      bom: null,
      validator: null
    };

    const valDropBom = document.getElementById("val-drop-bom");
    const valFileBom = document.getElementById("val-file-bom");
    const valTextBom = document.getElementById("val-text-bom");
    const valInfoBom = document.getElementById("val-file-info-bom");
    const valFilenameBom = document.getElementById("val-filename-bom");
    const valRemoveBom = document.getElementById("val-remove-bom");
    const valStatusBom = document.getElementById("val-status-bom");

    const valDropValidator = document.getElementById("val-drop-validator");
    const valFileValidator = document.getElementById("val-file-validator");
    const valTextValidator = document.getElementById("val-text-validator");
    const valInfoValidator = document.getElementById("val-file-info-validator");
    const valFilenameValidator = document.getElementById("val-filename-validator");
    const valRemoveValidator = document.getElementById("val-remove-validator");
    const valStatusValidator = document.getElementById("val-status-validator");

    const valExecuteBtn = document.getElementById("val-btn-execute-verify");
    const valExecuteSpinner = document.getElementById("val-execute-spinner");
    const valExecuteBtnText = document.getElementById("val-execute-btn-text");
    const valLoadSampleBtn = document.getElementById("val-btn-load-sample");
    const valClearFilesBtn = document.getElementById("val-btn-clear-files");
    const moduleOptValidation = document.getElementById("module-opt-validation");

    function setBomFile(file) {
      validationUploadFiles.bom = file;
      if (file) {
        valDropBom && valDropBom.classList.add("has-file");
        valTextBom && valTextBom.classList.add("hidden");
        valInfoBom && valInfoBom.classList.remove("hidden");
        if (valFilenameBom) valFilenameBom.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
        if (valStatusBom) valStatusBom.innerHTML = `<span>✓ Custom BOM loaded: <strong>${file.name}</strong></span>`;
      } else {
        valDropBom && valDropBom.classList.remove("has-file");
        valTextBom && valTextBom.classList.remove("hidden");
        valInfoBom && valInfoBom.classList.add("hidden");
        if (valFileBom) valFileBom.value = "";
        if (valStatusBom) valStatusBom.textContent = "Default: Active P&ID Drawing BOM";
      }
    }

    function setValidatorFile(file) {
      validationUploadFiles.validator = file;
      if (file) {
        valDropValidator && valDropValidator.classList.add("has-file");
        valTextValidator && valTextValidator.classList.add("hidden");
        valInfoValidator && valInfoValidator.classList.remove("hidden");
        if (valFilenameValidator) valFilenameValidator.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
        if (valStatusValidator) valStatusValidator.innerHTML = `<span>✓ Custom Validator loaded: <strong>${file.name}</strong></span>`;
      } else {
        valDropValidator && valDropValidator.classList.remove("has-file");
        valTextValidator && valTextValidator.classList.remove("hidden");
        valInfoValidator && valInfoValidator.classList.add("hidden");
        if (valFileValidator) valFileValidator.value = "";
        if (valStatusValidator) valStatusValidator.textContent = "Default: sample_validator_sheet.csv";
      }
    }

    if (valDropBom) {
      valDropBom.addEventListener("click", (e) => {
        if (e.target.closest("#val-remove-bom")) return;
        valFileBom && valFileBom.click();
      });
      valDropBom.addEventListener("dragover", (e) => {
        e.preventDefault();
        valDropBom.classList.add("drag-over");
      });
      valDropBom.addEventListener("dragleave", () => {
        valDropBom.classList.remove("drag-over");
      });
      valDropBom.addEventListener("drop", (e) => {
        e.preventDefault();
        valDropBom.classList.remove("drag-over");
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
          setBomFile(e.dataTransfer.files[0]);
          showToast(`📦 BOM file selected: ${e.dataTransfer.files[0].name}`, "info");
        }
      });
    }

    if (valFileBom) {
      valFileBom.addEventListener("change", (e) => {
        if (e.target.files && e.target.files[0]) {
          setBomFile(e.target.files[0]);
          showToast(`📦 BOM file selected: ${e.target.files[0].name}`, "info");
        }
      });
    }

    if (valRemoveBom) {
      valRemoveBom.addEventListener("click", (e) => {
        e.stopPropagation();
        setBomFile(null);
      });
    }

    if (valDropValidator) {
      valDropValidator.addEventListener("click", (e) => {
        if (e.target.closest("#val-remove-validator")) return;
        valFileValidator && valFileValidator.click();
      });
      valDropValidator.addEventListener("dragover", (e) => {
        e.preventDefault();
        valDropValidator.classList.add("drag-over");
      });
      valDropValidator.addEventListener("dragleave", () => {
        valDropValidator.classList.remove("drag-over");
      });
      valDropValidator.addEventListener("drop", (e) => {
        e.preventDefault();
        valDropValidator.classList.remove("drag-over");
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
          setValidatorFile(e.dataTransfer.files[0]);
          showToast(`📋 Validator file selected: ${e.dataTransfer.files[0].name}`, "info");
        }
      });
    }

    if (valFileValidator) {
      valFileValidator.addEventListener("change", (e) => {
        if (e.target.files && e.target.files[0]) {
          setValidatorFile(e.target.files[0]);
          showToast(`📋 Validator file selected: ${e.target.files[0].name}`, "info");
        }
      });
    }

    if (valRemoveValidator) {
      valRemoveValidator.addEventListener("click", (e) => {
        e.stopPropagation();
        setValidatorFile(null);
      });
    }

    if (valClearFilesBtn) {
      valClearFilesBtn.addEventListener("click", () => {
        setBomFile(null);
        setValidatorFile(null);
        showToast("🔄 Files reset to default drawing BOM & sample validator", "info");
      });
    }

    if (valLoadSampleBtn) {
      valLoadSampleBtn.addEventListener("click", async () => {
        try {
          const bomRes = await fetch("samples/sample_bom_datasheet.csv");
          const valRes = await fetch("samples/sample_validator_sheet.csv");
          if (bomRes.ok && valRes.ok) {
            const bomBlob = await bomRes.blob();
            const valBlob = await valRes.blob();
            const bomFile = new File([bomBlob], "sample_bom_datasheet.csv", { type: "text/csv" });
            const valFile = new File([valBlob], "sample_validator_sheet.csv", { type: "text/csv" });
            setBomFile(bomFile);
            setValidatorFile(valFile);
            showToast("📄 Loaded sample BOM & Validator CSVs ready for reconciliation!", "success");
          } else {
            showToast("Sample files loaded directly from server defaults.", "info");
          }
        } catch (err) {
          console.warn("[Validator] Error loading samples:", err);
          showToast("Sample files loaded directly from server defaults.", "info");
        }
      });
    }

    if (valExecuteBtn) {
      valExecuteBtn.addEventListener("click", async () => {
        const curDocName = document.getElementById("current-doc-name");
        const docId = curDocName ? curDocName.textContent.trim().replace(/\\.pdf$/i, "") : "Mam's_PID";

        valExecuteBtn.disabled = true;
        if (valExecuteSpinner) valExecuteSpinner.classList.remove("hidden");
        if (valExecuteBtnText) valExecuteBtnText.textContent = "Analyzing Reconciliation...";

        try {
          const formData = new FormData();
          formData.append("doc_id", docId);
          if (validationUploadFiles.bom) {
            formData.append("bom_file", validationUploadFiles.bom);
          }
          if (validationUploadFiles.validator) {
            formData.append("validator_file", validationUploadFiles.validator);
          }

          const res = await fetch(`${API_BASE}/api/validator/compare`, {
            method: "POST",
            body: formData
          });

          if (!res.ok) {
            const errData = await res.json().catch(() => ({}));
            throw new Error(errData.detail || `Server returned ${res.status}`);
          }

          const report = await res.json();
          currentValidationReport = report;
          populateValidationUI(report);
          showToast(`✅ Cross-verification complete: ${report.metrics.compliance_rate_pct}% compliance verified!`, "success", 4500);

          const metricsGrid = document.querySelector(".val-metrics-grid");
          if (metricsGrid) {
            metricsGrid.scrollIntoView({ behavior: "smooth", block: "start" });
          }
        } catch (err) {
          console.error("[ValidatorEngine] Reconciliation error:", err);
          showToast(`❌ Verification error: ${err.message}`, "error", 5000);
        } finally {
          valExecuteBtn.disabled = false;
          if (valExecuteSpinner) valExecuteSpinner.classList.add("hidden");
          if (valExecuteBtnText) valExecuteBtnText.textContent = "⚡ Run Reconciliation Analysis";
        }
      });
    }

    if (moduleOptValidation) {
      moduleOptValidation.addEventListener("click", () => {
        openValidationReportPage();
      });
    }

'''

if 'validationUploadFiles' not in js_norm:
    if target_needle in js_norm:
        js_norm = js_norm.replace(target_needle, upload_wiring + '\n    ' + target_needle, 1)
        print("Successfully injected upload wiring into role-auth.js")
    else:
        print("ERROR: Target needle not found in role-auth.js")
else:
    print("upload wiring already present in role-auth.js")

with open('Optimes-P-ID/frontend/assets/role-auth.js', 'w', encoding='utf-8') as f:
    f.write(js_norm)

print("Updated role-auth.js successfully!")
