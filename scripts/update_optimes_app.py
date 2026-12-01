with open('Optimes-P-ID/frontend/assets/optimes-app.js', 'r', encoding='utf-8') as f:
    content = f.read()

target = """function se(mod = "instrumentation", silent = false) {
  let titles = {
    instrumentation: "Instrumentation",
    mapping: "Mapping",
    bom: "Bill Of Material",
    editing: "Editing"
  };
  if (!mod || !titles[mod]) {
    mod = "instrumentation";
  }"""

replacement = """function se(mod = "instrumentation", silent = false) {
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
  if (!mod || !titles[mod]) {
    mod = "instrumentation";
  }"""

content_norm = content.replace('\r\n', '\n')
target_norm = target.replace('\r\n', '\n')
replacement_norm = replacement.replace('\r\n', '\n')

if target_norm in content_norm:
    content_norm = content_norm.replace(target_norm, replacement_norm, 1)
    with open('Optimes-P-ID/frontend/assets/optimes-app.js', 'w', encoding='utf-8') as f:
        f.write(content_norm)
    print("optimes-app.js updated successfully!")
else:
    print("ERROR: Target not found in optimes-app.js")
