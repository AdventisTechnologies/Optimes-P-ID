import os
import re

html_path = 'Optimes-P-ID/frontend/index.html'
with open(html_path, 'r', encoding='utf-8') as f:
    html = f.read()

# 1. Remove nav-validation-report-btn
# Pattern for the nav-validation-report-btn button
nav_btn_pattern = re.compile(
    r'\s*<!-- Validation Report Nav Button -->\s*<button id="nav-validation-report-btn".*?</button>',
    re.DOTALL
)
if nav_btn_pattern.search(html):
    html = nav_btn_pattern.sub('', html)
    print("Successfully removed nav-validation-report-btn from top-nav")
else:
    print("Warning: nav-validation-report-btn pattern not matched directly, checking fallback")
    # Fallback pattern without comment
    fallback_pat = re.compile(r'<button id="nav-validation-report-btn".*?</button>', re.DOTALL)
    if fallback_pat.search(html):
        html = fallback_pat.sub('', html)
        print("Successfully removed nav-validation-report-btn via fallback")
    else:
        print("ERROR: Could not find nav-validation-report-btn")

# 2. Add Validation Report button in module-dropdown-menu
# Find mapping button
mapping_btn_pat = re.compile(
    r'(<button class="module-select-opt" data-module="mapping">.*?<span>Mapping</span>.*?class="module-opt-chevron" />\s*</button>)',
    re.DOTALL
)
val_dropdown_opt = '''
              <button class="module-select-opt" data-module="validation" id="module-opt-validation" title="Open Bill of Materials & Validator Reconciliation">
                <span>Validation Report</span>
                <img src="assets/module_window/Instrumentation Chevron Dropdown Icon.svg" alt="∨"
                  class="module-opt-chevron" />
              </button>'''

if 'data-module="validation"' not in html:
    if mapping_btn_pat.search(html):
        html = mapping_btn_pat.sub(r'\1' + val_dropdown_opt, html)
        print("Successfully added Validation Report option to module-dropdown-menu")
    else:
        print("ERROR: Could not find mapping button in module-dropdown-menu")
else:
    print("Validation option already present in module dropdown")

# 3. Add upload access section inside val-rep-content
upload_section_html = '''
      <!-- ================= FILE UPLOAD ACCESS SECTION ================= -->
      <div class="val-upload-section" id="val-upload-section">
        <div class="val-upload-header">
          <div class="val-upload-title-wrap">
            <h2 class="val-upload-title">Reconciliation Data Sources &amp; Upload</h2>
            <p class="val-upload-subtitle">Upload your Bill of Material (BOM) CSV and Validator Specification CSV to run automated cross-verification.</p>
          </div>
          <div class="val-upload-actions-top">
            <button id="val-btn-load-sample" class="val-btn-secondary" type="button" title="Load sample BOM & Validator files for testing">
              <span>📄 Load Sample CSVs</span>
            </button>
            <button id="val-btn-clear-files" class="val-btn-secondary" type="button" title="Reset to active drawing BOM">
              <span>🔄 Reset</span>
            </button>
          </div>
        </div>

        <div class="val-dropzones-grid">
          <!-- BOM Dropzone -->
          <div class="val-dropzone-col">
            <div class="val-dropzone-header-line">
              <span class="val-drop-title">Bill of Material Datasheet (BOM)</span>
              <span class="val-drop-req">.csv, .json, .xlsx</span>
            </div>
            <div id="val-drop-bom" class="val-dropzone" tabindex="0" role="button" aria-label="Upload Bill of Material file">
              <input type="file" id="val-file-bom" accept=".csv,.json,.xlsx" class="val-file-input" style="display: none;" />
              <div class="val-drop-icon">📦</div>
              <div class="val-drop-text" id="val-text-bom">
                <span class="val-drop-main">Drag &amp; drop BOM file here, or <span class="val-browse-link">browse</span></span>
                <span class="val-drop-sub">P&amp;ID Drawing Bill of Materials Datasheet</span>
              </div>
              <div id="val-file-info-bom" class="val-file-info hidden">
                <span class="val-file-icon">📄</span>
                <span class="val-file-name" id="val-filename-bom">sample_bom.csv</span>
                <button type="button" class="val-remove-file-btn" id="val-remove-bom" title="Remove BOM file">&times;</button>
              </div>
            </div>
            <div id="val-status-bom" class="val-drop-status">Default: Active P&amp;ID Drawing BOM</div>
          </div>

          <!-- Validator Sheet Dropzone -->
          <div class="val-dropzone-col">
            <div class="val-dropzone-header-line">
              <span class="val-drop-title">Validation Reference Specification</span>
              <span class="val-drop-req">.csv, .json, .xlsx</span>
            </div>
            <div id="val-drop-validator" class="val-dropzone" tabindex="0" role="button" aria-label="Upload Validator Specification file">
              <input type="file" id="val-file-validator" accept=".csv,.json,.xlsx" class="val-file-input" style="display: none;" />
              <div class="val-drop-icon">📋</div>
              <div class="val-drop-text" id="val-text-validator">
                <span class="val-drop-main">Drag &amp; drop Validation CSV here, or <span class="val-browse-link">browse</span></span>
                <span class="val-drop-sub">Approved engineering specification &amp; equipment list</span>
              </div>
              <div id="val-file-info-validator" class="val-file-info hidden">
                <span class="val-file-icon">📊</span>
                <span class="val-file-name" id="val-filename-validator">validator_sheet.csv</span>
                <button type="button" class="val-remove-file-btn" id="val-remove-validator" title="Remove Validator file">&times;</button>
              </div>
            </div>
            <div id="val-status-validator" class="val-drop-status">Default: sample_validator_sheet.csv</div>
          </div>
        </div>

        <div class="val-upload-footer">
          <button id="val-btn-execute-verify" class="val-btn-execute" type="button">
            <span class="val-execute-spinner hidden" id="val-execute-spinner"></span>
            <span id="val-execute-btn-text">⚡ Run Reconciliation Analysis</span>
          </button>
          <span class="val-upload-hint">Cross-checks tags, equipment categories, ratings, and notes between BOM and Validator Specification.</span>
        </div>
      </div>
'''

if 'id="val-upload-section"' not in html:
    # Insert right before <div class="val-metrics-grid">
    target_needle = '<!-- 5 Metric Cards -->'
    if target_needle in html:
        html = html.replace(target_needle, upload_section_html + '\n      ' + target_needle, 1)
        print("Successfully added upload section before metric cards")
    else:
        # Fallback to class="val-metrics-grid"
        if '<div class="val-metrics-grid">' in html:
            html = html.replace('<div class="val-metrics-grid">', upload_section_html + '\n      <div class="val-metrics-grid">', 1)
            print("Successfully added upload section before val-metrics-grid")
        else:
            print("ERROR: Could not find val-metrics-grid in index.html")
else:
    print("val-upload-section already present in index.html")

with open(html_path, 'w', encoding='utf-8') as f:
    f.write(html)

print("Updated index.html successfully.")
