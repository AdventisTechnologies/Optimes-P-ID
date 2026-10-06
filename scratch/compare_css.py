import os

with open(os.path.join("frontend", "index.css"), "r", encoding="utf-8") as f:
    raw_css = f.read()

with open(os.path.join("frontend", "assets", "index-D1NQNVm0.css"), "r", encoding="utf-8") as f:
    bundle_css = f.read()

print(f"raw_css length: {len(raw_css)} chars, {len(raw_css.splitlines())} lines")
print(f"bundle_css length: {len(bundle_css)} chars, {len(bundle_css.splitlines())} lines")

# Check if bundle_css is just minified raw_css
# Count selectors or classes
import re
raw_classes = set(re.findall(r'\.([a-zA-Z0-9_-]+)', raw_css))
bundle_classes = set(re.findall(r'\.([a-zA-Z0-9_-]+)', bundle_css))

print(f"Classes in raw: {len(raw_classes)}")
print(f"Classes in bundle: {len(bundle_classes)}")
missing_in_bundle = raw_classes - bundle_classes
print(f"Classes in raw but not bundle: {len(missing_in_bundle)}")
if missing_in_bundle:
    print("Sample missing in bundle:", list(missing_in_bundle)[:20])

print("connector-hud-banner in bundle:", "connector-hud-banner" in bundle_css)
print("modal-yolo-check in bundle:", "modal-yolo-check" in bundle_css)
print("cat-count-badge in bundle:", "cat-count-badge" in bundle_css)


