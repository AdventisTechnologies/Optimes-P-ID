import urllib.request
import json

base = "http://localhost:8008"
doc_id = "P24006PEDGP91509B01"

# 1. Test mapping POST
mapping_payload = {
    "mappings": {
        "1": {
            "symbol_id": 1,
            "tag_text": "250-BV-001",
            "tag_id": 1,
            "canonical_name": "VALVE",
            "manual": True
        }
    }
}
req = urllib.request.Request(
    f"{base}/api/pid/mapping/{doc_id}",
    data=json.dumps(mapping_payload).encode('utf-8'),
    headers={"Content-Type": "application/json"},
    method="POST"
)
with urllib.request.urlopen(req) as res:
    print("Mapping POST:", res.status, res.read().decode('utf-8'))

# 2. Test measurement POST
measure_payload = {
    "measurements": [
        {
            "balloon_number": 1,
            "measured_value": 25.4,
            "status": "PASS",
            "notes": "Verified QA"
        }
    ]
}
req = urllib.request.Request(
    f"{base}/api/measurements/{doc_id}",
    data=json.dumps(measure_payload).encode('utf-8'),
    headers={"Content-Type": "application/json"},
    method="POST"
)
with urllib.request.urlopen(req) as res:
    print("Measurements POST:", res.status, res.read().decode('utf-8'))

# 3. Test link alias POST
link_payload = {
    "tag_id": "250-BV-001",
    "instrument_id": "1",
    "page": 1
}
req = urllib.request.Request(
    f"{base}/api/documents/{doc_id}/associations/link",
    data=json.dumps(link_payload).encode('utf-8'),
    headers={"Content-Type": "application/json"},
    method="POST"
)
with urllib.request.urlopen(req) as res:
    print("Link Alias POST:", res.status, res.read().decode('utf-8'))

print("\nAll write API tests successful!")
