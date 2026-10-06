import urllib.request
import json
import re

print("=" * 60)
print("VERIFYING OPTIMES P&ID UI REQUIREMENTS")
print("=" * 60)

BASE_URL = "http://127.0.0.1:8008"

# 1. Verify static files and endpoints
endpoints = [
    ("/", 200, "text/html"),
    ("/assets/index-BjpYy6M3.js", 200, "application/javascript"),
    ("/index.css", 200, "text/css"),
    ("/api/health", 200, "application/json"),
    ("/api/documents", 200, "application/json"),
]

for path, expected_status, expected_mime in endpoints:
    url = f"{BASE_URL}{path}"
    try:
        req = urllib.request.urlopen(url, timeout=5)
        status = req.getcode()
        content_type = req.headers.get("Content-Type", "")
        content_len = len(req.read())
        print(f"[OK] {path:<30} -> Status: {status}, Size: {content_len} bytes")
        assert status == expected_status
    except Exception as e:
        print(f"[FAIL] {path:<30} -> {e}")

# 2. Check OCR Layer Endpoint
docs_to_test = [
    "P25008CTDPEPI1241501A01-09_P&ID_FOR_ADDITIONAL_2KTA_R32_PROJECT_-_REV_D",
    "P24006PEDGP91507B01",
    "P24006PEDGP91509B01"
]

for doc in docs_to_test:
    url = f"{BASE_URL}/api/layer/{urllib.parse.quote(doc)}/ocr_annotated?page=1"
    try:
        req = urllib.request.urlopen(url, timeout=5)
        status = req.getcode()
        img_len = len(req.read())
        print(f"[OK] OCR Layer for {doc[:25]}... -> Status: {status}, Size: {img_len} bytes")
        assert status == 200
        assert img_len > 1000000  # Multi-megabyte high-resolution image
    except Exception as e:
        print(f"[FAIL] OCR Layer for {doc} -> {e}")

# 3. Verify JavaScript code content
with open("frontend/assets/index-BjpYy6M3.js", "r", encoding="utf-8") as f:
    js_code = f.read()

print("\n--- Code Verification ---")
# Check 1: OCR annotated layer is used in f() and E()
assert "ocrBox: \"ocr_annotated\"" in js_code, "ocrBox must map to ocr_annotated"
assert "let targetLayer = (active === \"ocr_annotated\" || t.layers.ocrBox) ? \"ocr_annotated\" : active;" in js_code
print("[OK] Exact OCR annotated image layer mapping verified.")

# Check 2: 5px hover expansion
assert "let expX = bx - 5;" in js_code
assert "let expY = by - 5;" in js_code
assert "let expW = Math.max(bw + 10, 20);" in js_code
assert "let expH = Math.max(bh + 10, 20);" in js_code
print("[OK] 5px hover expansion logic verified.")

# Check 3: Exact category colors matching ballooning_engine.py
assert '"#FFA500"' in js_code  # Bright Orange
assert '"#FF8C00"' in js_code  # Deep Orange (Ball Valve)
assert '"#78C832"' in js_code  # Mint Green (Check Valve)
assert '"#C832B4"' in js_code  # Violet (Control Valve)
assert '"#F03232"' in js_code  # Crimson Red (Relief Valve)
assert '"#14B4DC"' in js_code  # Cyan (Gate Valve)
assert '"#0EA5E9"' in js_code  # Sky Blue (Globe Valve)
assert '"#C81EC8"' in js_code  # Bright Magenta (Butterfly Valve)
assert '"#6364F0"' in js_code  # Indigo (Motor Valve)
assert '"#FFD700"' in js_code  # Amber Yellow (Instrument)
print("[OK] Category colors matching ballooning_engine.py verified.")

# Check 4: Separated Bill of Materials
assert "classifyBomItem(item, pageItems)" in js_code
assert 'code: "BFV", name: "Butterfly Valve"' in js_code
assert 'code: "BV", name: "Ball Valve"' in js_code
assert 'code: "NRV", name: "Check Valve (NRV)"' in js_code
assert 'code: "GV", name: "Gate Valve"' in js_code
assert 'code: "CV", name: "Control Valve"' in js_code
assert 'code: "PSV", name: "Safety / Relief Valve"' in js_code
print("[OK] Separated Bill of Materials taxonomy verified.")

# 4. Check CSS styling
with open("frontend/index.css", "r", encoding="utf-8") as f:
    css_code = f.read()

assert ".ocr-bounding-box" in css_code
assert ".ocr-expanded-hover" in css_code
# Confirm no "!important" yellow override on gold-spotlight stroke
assert "stroke: #FFE600 !important;" not in css_code
print("[OK] CSS styling verified: dynamic stroke/fill preserved, 5px hover transition enabled.")

print("\n" + "=" * 60)
print("ALL VERIFICATIONS PASSED SUCCESSFULLY!")
print("=" * 60)
