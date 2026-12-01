import sys
import os
import json
import time
import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from mongo_client import get_bom_collections, is_mongo_available
from scripts.store_bom_mongodb import build_and_store_bom_mongo

ARTIFACTS_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\b16e42b1-f113-46d7-a515-0a222b3a1f99"

def test_direct_mongo_storage():
    print("\n" + "="*70)
    print("STEP 1: Testing Direct MongoDB Storage Function (Single Clean Store)...")
    print("="*70)

    doc_id = "1033-PR-PID-061_Rev.5"
    result = build_and_store_bom_mongo(
        doc_id,
        originator_name="John Doe",
        reviewer_name="Jane Dylan",
        manager_name="Jessica Dorothy",
        revision_no="REV_05"
    )

    assert result is not None, "Storage function returned None"

    # Verify Root Fields
    print(f"Document ID:      {result.get('document_id')}")
    print(f"Originator Name:  {result.get('originator_name')}")
    print(f"Reviewer Name:    {result.get('reviewer_name')}")
    print(f"Manager Name:     {result.get('manager_name')}")
    print(f"Revision No:      {result.get('revision_no')}")
    print(f"Date:             {result.get('date')}")
    print(f"Discipline:       {result.get('discipline')}")

    assert result.get("document_id") == doc_id
    assert result.get("originator_name") == "John Doe"
    assert result.get("reviewer_name") == "Jane Dylan"
    assert result.get("manager_name") == "Jessica Dorothy"
    assert result.get("revision_no") == "REV_05"

    # Verify bill_of_material container
    bom = result.get("bill_of_material", {})
    assert bom, "bill_of_material must exist"

    # Verify extracted_by_yolo
    yolo = bom.get("extracted_by_yolo", {})
    print(f"Extracted by YOLO: count={yolo.get('count')}, category_counts={yolo.get('category_counts')}")
    assert yolo.get("count", 0) > 0, "YOLO count must be > 0"
    assert len(yolo.get("items", [])) == yolo.get("count"), "YOLO items length must match count"

    # Verify extracted_by_ocr
    ocr = bom.get("extracted_by_ocr", {})
    print(f"Extracted by OCR:  count={ocr.get('count')}, category_counts={ocr.get('category_counts')}")
    assert ocr.get("count", 0) > 0, "OCR count must be > 0"
    assert len(ocr.get("items", [])) == ocr.get("count"), "OCR items length must match count"

    # Verify tagged_together
    tagged = bom.get("tagged_together", {})
    print(f"Tagged Together:   count={tagged.get('count')}, category={tagged.get('category')}")
    assert tagged.get("count", 0) > 0, "Tagged together count must be > 0"
    assert tagged.get("category") == "VALVE"
    assert len(tagged.get("items", [])) == tagged.get("count")

    # Verify unmapped_elements
    unmapped = bom.get("unmapped_elements", {})
    print(f"Unmapped Elements: count={unmapped.get('count')}, status={unmapped.get('status')}")
    assert unmapped.get("count", 0) > 0, "Unmapped count must be > 0"
    assert unmapped.get("status") == "MISSING_TAG"
    assert len(unmapped.get("items", [])) == unmapped.get("count")

    # Verify NO duplicate keys at root
    unwanted = [
        "extracted_by_ocr", "extrated_by_ocr", "extracted_by_yolo", "extrated_by_yolo",
        "fused_paired", "fused_pairs", "missing_tags", "missing_elements",
        "orginator_name", "document_metadata", "summary_metrics"
    ]
    for un in unwanted:
        assert un not in result, f"Unwanted duplicate key '{un}' should not be at root level!"

    print("[SUCCESS] Direct MongoDB storage passed with clean single-store schema!")

def test_database_persistence():
    print("\n" + "="*70)
    print("STEP 2: Verifying Record in Optimes_p&id (via MONGODB in .env)...")
    print("="*70)

    p_col, m_col = get_bom_collections()
    assert p_col is not None, "Primary MongoDB collection unreachable"
    assert m_col is None, "OptiMES40 MES collection must remain unused (None)"

    doc_id = "1033-PR-PID-061_Rev.5"
    p_doc = p_col.find_one({"document_id": doc_id})

    assert p_doc is not None, f"Document not found in {p_col.full_name}"

    assert "bill_of_material" in p_doc
    assert "extracted_by_yolo" in p_doc["bill_of_material"]
    assert "extracted_by_ocr" in p_doc["bill_of_material"]
    assert "tagged_together" in p_doc["bill_of_material"]
    assert "unmapped_elements" in p_doc["bill_of_material"]

    print(f"Primary DB Record: _id={p_doc['_id']}, document_id={p_doc['document_id']}")
    print("[SUCCESS] Optimes_p&id holds clean BOM structure without writing to OptiMES40!")

def test_api_endpoints():
    print("\n" + "="*70)
    print("STEP 3: Testing REST API Endpoints...")
    print("="*70)

    doc_id = "1033-PR-PID-061_Rev.5"
    
    # GET /api/pid/bom/mongo/{doc_id}
    get_url = f"http://127.0.0.1:7500/api/pid/bom/mongo/{doc_id}"
    r_get = requests.get(get_url)
    print(f"GET {get_url} -> Status {r_get.status_code}")
    assert r_get.status_code == 200, f"GET failed: {r_get.text}"
    get_data = r_get.json()
    assert get_data.get("document_id") == doc_id
    assert "bill_of_material" in get_data
    assert "tagged_together" in get_data["bill_of_material"]

    # POST /api/pid/bom/store-mongo/{doc_id}
    post_url = f"http://127.0.0.1:7500/api/pid/bom/store-mongo/{doc_id}"
    r_post = requests.post(post_url, json={
        "originator_name": "John Doe",
        "reviewer_name": "Jane Dylan",
        "manager_name": "Jessica Dorothy",
        "revision_no": "REV_05"
    })
    print(f"POST {post_url} -> Status {r_post.status_code}")
    assert r_post.status_code == 200, f"POST failed: {r_post.text}"
    post_data = r_post.json()
    assert post_data.get("status") == "success"
    assert post_data.get("document_id") == doc_id

    print("[SUCCESS] REST API endpoints returned verified data!")

if __name__ == "__main__":
    if not is_mongo_available():
        print("[SKIP] MongoDB is not running locally.")
        sys.exit(0)

    test_direct_mongo_storage()
    test_database_persistence()
    test_api_endpoints()
    print("\n" + "="*70)
    print("ALL MONGODB CLEAN SINGLE-STORE TESTS PASSED SUCCESSFULLY!")
    print("="*70)
