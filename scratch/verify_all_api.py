import urllib.request
import urllib.parse
import json

base = "http://localhost:8008"

tests = [
    # Core
    ("GET", "/api/health"),
    ("GET", "/api/documents"),
    ("GET", "/api/document/P24006PEDGP91509B01?page=1"),
    ("GET", "/api/pid/association/P24006PEDGP91509B01?page=1&max_distance=350&filter_mode=standard"),
    ("GET", "/api/pid/mapping/P24006PEDGP91509B01"),
    
    # New Import & Inspection
    ("GET", "/api/import/inspect/P24006PEDGP91509B01"),
    ("GET", "/api/import/inspect/Mam%27s_PID"),
    ("GET", "/api/thumbnail/P24006PEDGP91509B01/1"),
    ("GET", "/api/thumbnail/Mam%27s_PID/1"),
    
    # REST Aliases matching ui-config.md Table 4.3
    ("GET", "/api/documents/P24006PEDGP91509B01/pages/1"),
    ("GET", "/api/documents/P24006PEDGP91509B01/associations"),
    ("GET", "/api/documents/P24006PEDGP91509B01/pages/1/layers/grayscale"),
    ("GET", "/api/documents/P24006PEDGP91509B01/export/csv?page=1"),
    
    # Frontend Pages & Styles
    ("GET", "/"),
    ("GET", "/index.css"),
    ("GET", "/assets/index-BjpYy6M3.js"),
    ("GET", "/assets/index-D1NQNVm0.css"),
]

passed = 0
failed = 0

for method, path in tests:
    url = f"{base}{path}"
    try:
        req = urllib.request.Request(url, method=method)
        with urllib.request.urlopen(req, timeout=5) as res:
            status = res.status
            content_type = res.headers.get("content-type", "")
            data = res.read()
            print(f"[PASS] {status} {method:4} {path} ({len(data)} bytes, {content_type.split(';')[0]})", flush=True)
            passed += 1
    except urllib.error.HTTPError as e:
        print(f"[FAIL] {e.code} {method:4} {path}: {e.reason}", flush=True)
        failed += 1
    except Exception as e:
        print(f"[ERR ]      {method:4} {path}: {e}", flush=True)
        failed += 1

print(f"\nResults: {passed} passed, {failed} failed.", flush=True)

