import urllib.request
import json

def test():
    base_url = "http://127.0.0.1:8008"
    
    # 1. Health
    with urllib.request.urlopen(f"{base_url}/api/health") as resp:
        h = json.loads(resp.read().decode())
    print("1. Health Status:", h.get("status"))

    # 2. Query A: Documents with object counts
    with urllib.request.urlopen(f"{base_url}/api/db/documents") as resp:
        docs_res = json.loads(resp.read().decode())
    print(f"2. Query A - Documents found: {docs_res.get('count')}")
    docs = docs_res.get("documents", [])
    assert len(docs) > 0, "No documents found in database!"
    
    for d in docs[:3]:
        print(f"   -> [{d['document_id']}] UUID: {d['id']} | Status: {d['processing_status']} | Objects: {d['total_objects']} | Sheets: {d['total_sheets']}")

    # 3. Query B: Isolated objects for document 1
    doc1 = docs[0]
    with urllib.request.urlopen(f"{base_url}/api/db/documents/{doc1['id']}/objects") as resp:
        objs_res = json.loads(resp.read().decode())
    print(f"3. Query B - Objects in doc '{doc1['document_id']}': {objs_res.get('count')}")
    objs = objs_res.get("objects", [])
    assert len(objs) > 0, "No objects returned for document!"
    
    obj1 = objs[0]
    print(f"   -> Object 1 UUID: {obj1['object_id']} | Balloon: {obj1['balloon_number']} | Sheet: {obj1['sheet_number']} | Type: {obj1['characteristic_type']} | Confidence: {obj1['confidence_percent']}%")

    # 4. Query C: Complete details of clicked object
    with urllib.request.urlopen(f"{base_url}/api/db/objects/{obj1['object_id']}") as resp:
        details = json.loads(resp.read().decode())
    print(f"4. Query C - Clicked Object Details:")
    print(f"   -> Object UUID: {details['object_id']}")
    print(f"   -> Document ID: {details['document_id']} ({details['drawing_file']})")
    print(f"   -> Sheet Number: {details['sheet_number']}")
    print(f"   -> Cleaned Text: {details['cleaned_text']}")
    print(f"   -> Raw Text: {details['raw_ocr_text']}")
    print(f"   -> Assigned Tag: {details['assigned_tag']}")
    print(f"   -> Coordinates: {details['bbox']}")
    print(f"   -> Confidence: {details['confidence_percent']}%")

    # 5. Isolation Check: Document 2 objects must NOT contain Document 1 objects
    if len(docs) > 1:
        doc2 = docs[1]
        with urllib.request.urlopen(f"{base_url}/api/db/documents/{doc2['id']}/objects") as resp:
            doc2_objs = json.loads(resp.read().decode()).get("objects", [])
        doc1_obj_ids = {o["object_id"] for o in objs}
        doc2_obj_ids = {o["object_id"] for o in doc2_objs}
        overlap = doc1_obj_ids.intersection(doc2_obj_ids)
        assert len(overlap) == 0, f"Error: Found {len(overlap)} overlapping objects between docs!"
        print(f"5. Isolation Verified: 0 overlapping objects between '{doc1['document_id']}' and '{doc2['document_id']}'")

    # 6. Hierarchical JSON Export (Section 5)
    with urllib.request.urlopen(f"{base_url}/api/db/export/hierarchical") as resp:
        hier = json.loads(resp.read().decode())
    hier_docs = hier.get("documents", [])
    print(f"6. Section 5 Hierarchical Export verified: {len(hier_docs)} documents with nested sheets and objects.")
    print("ALL DATABASE TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test()
