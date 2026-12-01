"""Test validator endpoints on the running server."""
import urllib.request
import urllib.parse
import json

base_url = "http://127.0.0.1:7500"

docs = ["P24006PEDGP91501B01", "Bioxcent", "Mam's_PID"]

for d in docs:
    encoded_id = urllib.parse.quote(d)
    rep_url = f"{base_url}/api/validator/report/{encoded_id}"
    try:
        with urllib.request.urlopen(rep_url) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            m = data.get("summary", {})
            print(f"PASS GET /api/validator/report/{d} -> Code: {resp.status}, Total Ref: {m.get('total_validator_items')}, Matched: {m.get('matched_count')}, Missing BOM: {m.get('missing_in_bom_count')}")
    except Exception as e:
        print(f"FAIL GET /api/validator/report/{d}: {e}")

    csv_url = f"{base_url}/api/validator/export/{encoded_id}/csv"
    try:
        with urllib.request.urlopen(csv_url) as resp:
            content = resp.read().decode("utf-8")
            lines = content.strip().split("\n")
            print(f"PASS GET /api/validator/export/{d}/csv -> Code: {resp.status}, Total Lines: {len(lines)}")
    except Exception as e:
        print(f"FAIL GET /api/validator/export/{d}/csv: {e}")

# Test POST compare with file upload
import urllib.request
import mimetypes

def test_upload(doc_id, filepath):
    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    body = bytearray()
    
    # doc_id field
    body.extend(f"--{boundary}\r\n".encode())
    body.extend(f'Content-Disposition: form-data; name="doc_id"\r\n\r\n{doc_id}\r\n'.encode())
    
    # file field
    filename = os.path.basename(filepath)
    body.extend(f"--{boundary}\r\n".encode())
    body.extend(f'Content-Disposition: form-data; name="validator_file"; filename="{filename}"\r\n'.encode())
    body.extend(b'Content-Type: text/csv\r\n\r\n')
    with open(filepath, "rb") as f:
        body.extend(f.read())
    body.extend(f"\r\n--{boundary}--\r\n".encode())

    req = urllib.request.Request(
        f"{base_url}/api/validator/compare",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
    )
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            m = data.get("summary", {})
            print(f"PASS POST /api/validator/compare for {filename} -> Code: {resp.status}, Total Ref: {m.get('total_validator_items')}, Matched: {m.get('matched_count')}")
    except Exception as e:
        print(f"FAIL POST /api/validator/compare for {filename}: {e}")

import os
test_upload("Mam's_PID", "samples/Mam's_PID_validation_reference.csv")
test_upload("Bioxcent", "samples/Bioxcent_validation_reference.csv")
test_upload("P24006PEDGP91501B01", "samples/P24006PEDGP91501B01_validation_reference.csv")
