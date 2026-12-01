import os

path = os.path.join(os.path.dirname(__file__), "..", "frontend", "assets", "role-auth.js")
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

target = """    if (revBtnRun) {
      revBtnRun.addEventListener("click", async () => {
        showToast("⚡ Comparing revisions across drawing components...", "info");
        await executeRevisionComparison();
        showToast("✅ Revision comparison complete!", "success");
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

    // Upload A & B
    if (revBtnUploadA && revFileInputA) {
      revBtnUploadA.addEventListener("click", () => revFileInputA.click());
      revFileInputA.addEventListener("change", async (e) => {
        if (e.target.files && e.target.files[0]) {
          uploadedRevFileA = e.target.files[0];
          showToast(`📁 Uploaded Base Rev A: ${uploadedRevFileA.name}`, "info");
          await executeRevisionComparison();
        }
      });
    }

    if (revBtnUploadB && revFileInputB) {
      revBtnUploadB.addEventListener("click", () => revFileInputB.click());
      revFileInputB.addEventListener("change", async (e) => {
        if (e.target.files && e.target.files[0]) {
          uploadedRevFileB = e.target.files[0];
          showToast(`📁 Uploaded Target Rev B: ${uploadedRevFileB.name}`, "info");
          await executeRevisionComparison();
        }
      });
    }"""

replacement = """    if (revBtnRun) {
      revBtnRun.addEventListener("click", async () => {
        const banner = document.getElementById("rev-upload-status-banner");
        const bannerText = document.getElementById("rev-banner-text");
        const runText = document.getElementById("rev-run-text");

        if (banner) banner.className = "rev-upload-status-banner status-comparing";
        if (bannerText) {
          if (uploadedRevFileA && uploadedRevFileB) {
            bannerText.innerHTML = `⚡ <strong>Validating PDFs:</strong> Cross-checking <em>${uploadedRevFileA.name}</em> against <em>${uploadedRevFileB.name}</em>...`;
          } else {
            bannerText.innerHTML = `⚡ <strong>Cross-verifying revisions:</strong> Comparing components, tags, and deltas...`;
          }
        }
        if (runText) runText.textContent = "Validating... ⏳";
        revBtnRun.disabled = true;

        showToast("⚡ Cross-verifying revisions across drawing components...", "info");
        await executeRevisionComparison();

        revBtnRun.disabled = false;
        updateRevisionUploadUI();
        showToast("✅ Revision comparison complete! Matched and mismatched components updated.", "success");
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

    // Upload PDF A & B Handlers with Visual Indication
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

      // PDF A State
      if (uploadedRevFileA) {
        if (badgeA) badgeA.classList.remove("hidden");
        if (nameA) nameA.textContent = uploadedRevFileA.name;
        if (sizeA) sizeA.textContent = `(${formatBytes(uploadedRevFileA.size)})`;
        if (indA) {
          indA.textContent = "✓ PDF A Ready";
          indA.classList.add("uploaded");
        }
        if (groupA) groupA.classList.add("has-pdf");
        if (btnUploadA) btnUploadA.style.display = "none";
      } else {
        if (badgeA) badgeA.classList.add("hidden");
        if (indA) {
          indA.textContent = "No PDF Selected";
          indA.classList.remove("uploaded");
        }
        if (groupA) groupA.classList.remove("has-pdf");
        if (btnUploadA) btnUploadA.style.display = "inline-flex";
      }

      // PDF B State
      if (uploadedRevFileB) {
        if (badgeB) badgeB.classList.remove("hidden");
        if (nameB) nameB.textContent = uploadedRevFileB.name;
        if (sizeB) sizeB.textContent = `(${formatBytes(uploadedRevFileB.size)})`;
        if (indB) {
          indB.textContent = "✓ PDF B Ready";
          indB.classList.add("uploaded");
        }
        if (groupB) groupB.classList.add("has-pdf");
        if (btnUploadB) btnUploadB.style.display = "none";
      } else {
        if (badgeB) badgeB.classList.add("hidden");
        if (indB) {
          indB.textContent = "No PDF Selected";
          indB.classList.remove("uploaded");
        }
        if (groupB) groupB.classList.remove("has-pdf");
        if (btnUploadB) btnUploadB.style.display = "inline-flex";
      }

      // Banner and Run Button State
      if (uploadedRevFileA && uploadedRevFileB) {
        if (banner) banner.className = "rev-upload-status-banner status-ready";
        if (bannerText) {
          bannerText.innerHTML = `🎉 <strong>Both Revision PDFs Uploaded!</strong> Base: <em>${uploadedRevFileA.name}</em> &bull; Target: <em>${uploadedRevFileB.name}</em>. Click <strong>Compare Revisions ⚡</strong> to validate.`;
        }
        if (runBtn) runBtn.classList.add("ready-to-compare");
        if (runText) runText.textContent = "Compare Uploaded PDFs";
      } else if (uploadedRevFileA && !uploadedRevFileB) {
        if (banner) banner.className = "rev-upload-status-banner status-partial";
        if (bannerText) {
          bannerText.innerHTML = `⏳ <strong>1 of 2 PDFs uploaded:</strong> Base Rev A (<em>${uploadedRevFileA.name}</em>). Please upload <strong>Target PDF (Rev B)</strong> to compare.`;
        }
        if (runBtn) runBtn.classList.remove("ready-to-compare");
        if (runText) runText.textContent = "Compare Revisions";
      } else if (!uploadedRevFileA && uploadedRevFileB) {
        if (banner) banner.className = "rev-upload-status-banner status-partial";
        if (bannerText) {
          bannerText.innerHTML = `⏳ <strong>1 of 2 PDFs uploaded:</strong> Target Rev B (<em>${uploadedRevFileB.name}</em>). Please upload <strong>Base PDF (Rev A)</strong> to compare.`;
        }
        if (runBtn) runBtn.classList.remove("ready-to-compare");
        if (runText) runText.textContent = "Compare Revisions";
      } else {
        if (banner) banner.className = "rev-upload-status-banner status-waiting";
        if (bannerText) {
          bannerText.innerHTML = `💡 Upload two revision PDFs (Rev A and Rev B) or select from database, then click <strong>Compare Revisions ⚡</strong> to validate.`;
        }
        if (runBtn) runBtn.classList.remove("ready-to-compare");
        if (runText) runText.textContent = "Compare Revisions";
      }
    }

    if (revBtnUploadA && revFileInputA) {
      revBtnUploadA.addEventListener("click", () => revFileInputA.click());
      revFileInputA.addEventListener("change", (e) => {
        if (e.target.files && e.target.files[0]) {
          uploadedRevFileA = e.target.files[0];
          updateRevisionUploadUI();
          showToast(`📄 Base PDF A uploaded: ${uploadedRevFileA.name}`, "info");
        }
      });
    }

    if (revBtnUploadB && revFileInputB) {
      revBtnUploadB.addEventListener("click", () => revFileInputB.click());
      revFileInputB.addEventListener("change", (e) => {
        if (e.target.files && e.target.files[0]) {
          uploadedRevFileB = e.target.files[0];
          updateRevisionUploadUI();
          showToast(`📄 Target PDF B uploaded: ${uploadedRevFileB.name}`, "info");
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

    updateRevisionUploadUI();"""

if target in content:
    content = content.replace(target, replacement, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("SUCCESS: role-auth.js updated!")
else:
    print("TARGET NOT FOUND in role-auth.js")
