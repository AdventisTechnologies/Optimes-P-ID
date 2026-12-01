import json
import sys
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from mongo_client import get_bom_collections
from scripts.store_bom_mongodb import build_and_store_bom_mongo

def main():
    col_primary, _ = get_bom_collections()
    assert col_primary is not None, "Failed to connect to MongoDB via MONGODB in .env"

    # Drop existing records to clear any old duplicated fields
    col_primary.delete_many({})
    print(f"[Clean] Cleared old documents from {col_primary.full_name}.")

    # Populate documents with the new clean schema
    docs_to_store = [
        ("1033-PR-PID-061_Rev.5", "John Doe", "Jane Dylan", "Jessica Dorothy", "REV_05", "1033-PR-PID-061_Rev.5"),
        ("1033-PR-PID-061_Rev.5", "John Doe", "Jane Dylan", "Jessica Dorothy", "REV_01", "123_Sunmark_PDF_1"),
        ("Mam's_PID", "John Doe", "Jane Dylan", "Jessica Dorothy", "REV_01", "Mam's_PID")
    ]

    for doc_id, orig, rev, mgr, rev_no, custom_id in docs_to_store:
        build_and_store_bom_mongo(
            doc_id,
            originator_name=orig,
            reviewer_name=rev,
            manager_name=mgr,
            revision_no=rev_no,
            custom_doc_id=custom_id
        )

    # Verify document in MongoDB
    saved_doc = col_primary.find_one({"document_id": "123_Sunmark_PDF_1"})
    assert saved_doc is not None, "Failed to find 123_Sunmark_PDF_1 in MongoDB"

    print("\n================== VERIFIED MONGODB DOCUMENT STRUCTURE ==================")
    top_keys = list(saved_doc.keys())
    print("Top-level keys:", top_keys)

    # Check for unwanted duplicated keys
    unwanted = [
        "extracted_by_ocr", "extrated_by_ocr", "extracted_by_yolo", "extrated_by_yolo",
        "fused_paired", "fused_pairs", "missing_tags", "missing_elements",
        "orginator_name", "document_metadata", "summary_metrics"
    ]
    found_unwanted = [k for k in unwanted if k in top_keys]
    print(f"Unwanted duplicate keys present at top-level: {found_unwanted} (Expect: [])")
    assert len(found_unwanted) == 0, f"Found unwanted top-level duplicates: {found_unwanted}"

    # Check bill_of_material structure
    bom = saved_doc.get("bill_of_material", {})
    bom_keys = list(bom.keys())
    print("bill_of_material keys:", bom_keys)
    assert "extracted_by_yolo" in bom, "Missing extracted_by_yolo in bill_of_material"
    assert "extracted_by_ocr" in bom, "Missing extracted_by_ocr in bill_of_material"
    assert "tagged_together" in bom, "Missing tagged_together in bill_of_material"
    assert "unmapped_elements" in bom, "Missing unmapped_elements in bill_of_material"

    # Verify counts and schema types
    yolo = bom["extracted_by_yolo"]
    ocr = bom["extracted_by_ocr"]
    tagged = bom["tagged_together"]
    unmapped = bom["unmapped_elements"]

    print("\nDetailed Section Checks:")
    print(f"  extracted_by_yolo: count={yolo['count']} ({type(yolo['count']).__name__}), category_counts={yolo['category_counts']}")
    print(f"  extracted_by_ocr:  count={ocr['count']} ({type(ocr['count']).__name__}), category_counts={ocr['category_counts']}")
    print(f"  tagged_together:   count={tagged['count']} ({type(tagged['count']).__name__}), category={tagged['category']}, rule={tagged['rule']}")
    print(f"  unmapped_elements: count={unmapped['count']} ({type(unmapped['count']).__name__}), status={unmapped['status']}, text={unmapped['display_text']}")

    print("\nRoot Metadata Fields:")
    print(f"  _id:              {saved_doc.get('_id')}")
    print(f"  document_id:      {saved_doc.get('document_id')}")
    print(f"  date:             {saved_doc.get('date')}")
    print(f"  discipline:       {saved_doc.get('discipline')}")
    print(f"  originator_name:  {saved_doc.get('originator_name')}")
    print(f"  reviewer_name:    {saved_doc.get('reviewer_name')}")
    print(f"  manager_name:     {saved_doc.get('manager_name')}")
    print(f"  revision_no:      {saved_doc.get('revision_no')}")

    # Print clean json representation
    clean_sample = {
        "_id": saved_doc["_id"],
        "bill_of_material": {
            "extracted_by_yolo": {
                "count": yolo["count"],
                "category_counts": yolo["category_counts"],
                "items": f"[{len(yolo['items'])} items]"
            },
            "extracted_by_ocr": {
                "count": ocr["count"],
                "category_counts": ocr["category_counts"],
                "items": f"[{len(ocr['items'])} items]"
            },
            "tagged_together": {
                "count": tagged["count"],
                "category": tagged["category"],
                "max_possible_pairs": tagged["max_possible_pairs"],
                "rule": tagged["rule"],
                "algorithm": tagged["algorithm"],
                "items": f"[{len(tagged['items'])} items]"
            },
            "unmapped_elements": {
                "count": unmapped["count"],
                "status": unmapped["status"],
                "display_text": unmapped["display_text"],
                "items": f"[{len(unmapped['items'])} items]"
            }
        },
        "date": saved_doc["date"],
        "discipline": saved_doc["discipline"],
        "document_id": saved_doc["document_id"],
        "originator_name": saved_doc["originator_name"],
        "reviewer_name": saved_doc["reviewer_name"],
        "manager_name": saved_doc["manager_name"],
        "revision_no": saved_doc["revision_no"]
    }

    print("\nClean Sample JSON:\n", json.dumps(clean_sample, indent=2))
    print("\n[SUCCESS] MongoDB structure verified and compliant with user specification.")

if __name__ == "__main__":
    main()
