import urllib.request
import urllib.parse
import json

def test_endpoints():
    doc_id = urllib.parse.quote("Mam's_PID")
    endpoints = [
        "/api/health",
        "/api/documents",
        f"/api/document/{doc_id}?page=1",
        f"/api/pid/association/{doc_id}?page=1",
        f"/api/pid/mapping/{doc_id}",
        f"/api/bom/categorized",
        f"/api/bom/categorized/{doc_id}",
        f"/api/pid/bom/export/{doc_id}?format=json",
        f"/api/pid/bom/export/{doc_id}?format=csv",
        f"/api/export/{doc_id}/bom/json",
        f"/api/export/{doc_id}/bom/csv",
        f"/api/download/{doc_id}/report_json",
        f"/api/download/{doc_id}/report_csv",
        f"/api/download/{doc_id}/fai_json",
        f"/api/download/{doc_id}/fai_csv",
    ]

    print("--- Testing API Endpoints ---")
    all_pass = True
    for ep in endpoints:
        url = f"http://127.0.0.1:7500{ep}"
        try:
            req = urllib.request.urlopen(url, timeout=5)
            content = req.read()
            code = req.getcode()
            print(f"[PASS] {code} GET {ep} ({len(content)} bytes)")
        except Exception as e:
            print(f"[FAIL] GET {ep}: {e}")
            all_pass = False

    print("\nOverall Status:", "ALL TESTS PASSED!" if all_pass else "SOME FAILED")
    return all_pass

if __name__ == "__main__":
    test_endpoints()
