import re

with open("frontend/legacy_backup/app.js", "r", encoding="utf-8") as f:
    legacy_code = f.read()

# Find all event listeners and main functions in legacy code
listeners = re.findall(r'(\$\(["\']|getElementById\(["\'])([^"\']+)', legacy_code)
print(f"Legacy IDs referenced: {len(set(id for _, id in listeners))}")

# Check key features in legacy:
features = [
    "Hungarian",
    "bipartite",
    "association",
    "measurement",
    "drag",
    "balloon",
    "relink",
    "export",
    "yolo",
    "ocr",
    "qa",
    "orphan",
    "filter",
    "zoom",
    "pan",
    "minimap",
    "subfilter",
    "scope"
]

for feat in features:
    count = len(re.findall(feat, legacy_code, re.I))
    print(f"Feature keyword '{feat}': {count} occurrences")
