import os
import re

frontend_dir = "frontend"
referenced_assets = set()

# 1. From index.html
with open(os.path.join(frontend_dir, "index.html"), "r", encoding="utf-8") as f:
    html = f.read()
for m in re.finditer(r'(?:src|href)=["\']([^"\']+)["\']', html):
    val = m.group(1)
    if not val.startswith("http") and not val.startswith("#"):
        referenced_assets.add(val.lstrip("/"))

# 2. From index.css
with open(os.path.join(frontend_dir, "index.css"), "r", encoding="utf-8") as f:
    css = f.read()
for m in re.finditer(r'url\(["\']?([^)"\']+)["\']?\)', css):
    val = m.group(1)
    if not val.startswith("http") and not val.startswith("data:"):
        referenced_assets.add(val.lstrip("/"))

# 3. From index-BjpYy6M3.js
js_path = os.path.join(frontend_dir, "assets", "index-BjpYy6M3.js")
with open(js_path, "r", encoding="utf-8") as f:
    js = f.read()
for m in re.finditer(r'assets/[a-zA-Z0-9_\-/\. ]+\.(?:svg|png|jpg|jpeg|gif)', js):
    referenced_assets.add(m.group(0))

print(f"Total unique referenced assets: {len(referenced_assets)}")
missing = []
found = []
for asset in sorted(referenced_assets):
    disk_path = os.path.join(frontend_dir, asset.replace("/", os.sep))
    if os.path.exists(disk_path):
        found.append(asset)
    else:
        missing.append(asset)

print(f"Found on disk: {len(found)}")
print(f"Missing on disk: {len(missing)}")
if missing:
    print("MISSING FILES:")
    for m in missing:
        print("  -", m)
