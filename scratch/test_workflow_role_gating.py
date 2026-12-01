import sys
import os
import requests
import json

BASE_URL = "http://127.0.0.1:7500"

def test_workflow():
    print("=== Testing Role-Based Document Access & MongoDB BOM Storage on Submit ===")

    # 1. Check health
    h = requests.get(f"{BASE_URL}/api/health")
    assert h.status_code == 200, f"Health check failed: {h.text}"
    print("✓ Health check OK")

    # Let's find a test document or create a draft status for testing
    doc_resp = requests.get(f"{BASE_URL}/api/documents")
    assert doc_resp.status_code == 200
    docs = doc_resp.json().get("documents", [])
    assert len(docs) > 0, "No documents available"
    print(f"Total documents found: {len(docs)}")

    test_doc_id = "Mam's_PID"
    print(f"Target test document: {test_doc_id}")

    # Set document stage temporarily to 'draft' to test the full lifecycle
    downloads_dir = os.path.join(os.path.dirname(__file__), "..", "downloads")
    status_file = os.path.join(downloads_dir, f"{test_doc_id}_workflow_status.json")
    approval_file = os.path.join(downloads_dir, f"{test_doc_id}_approval.json")
    
    # Backup original status files if present
    orig_status = None
    orig_approval = None
    if os.path.exists(status_file):
        with open(status_file, "r", encoding="utf-8") as f:
            orig_status = f.read()
    if os.path.exists(approval_file):
        with open(approval_file, "r", encoding="utf-8") as f:
            orig_approval = f.read()
        os.remove(approval_file) # Remove temporarily to test draft

    try:
        # Step A: Put doc into 'draft' stage (as when newly uploaded / working by Originator)
        with open(status_file, "w", encoding="utf-8") as f:
            json.dump({"doc_id": test_doc_id, "stage": "draft"}, f)

        # Verify Originator sees the draft document
        orig_docs = requests.get(f"{BASE_URL}/api/documents?role=Originator").json()["documents"]
        orig_ids = [d["id"] for d in orig_docs]
        assert test_doc_id in orig_ids, "Originator must see draft document"
        print(f"✓ Step A1: Originator can see '{test_doc_id}' in draft stage.")

        # Verify Reviewer CANNOT see the draft document
        rev_docs = requests.get(f"{BASE_URL}/api/documents?role=Reviewer").json()["documents"]
        rev_ids = [d["id"] for d in rev_docs]
        assert test_doc_id not in rev_ids, f"Reviewer should NOT see draft '{test_doc_id}'"
        print(f"✓ Step A2: Reviewer CANNOT see draft '{test_doc_id}' in document list.")

        # Verify Reviewer accessing /api/document/{test_doc_id}?role=Reviewer gets 403 Forbidden
        rev_get = requests.get(f"{BASE_URL}/api/document/{test_doc_id}?role=Reviewer")
        assert rev_get.status_code == 403, f"Expected 403, got {rev_get.status_code}"
        print(f"✓ Step A3: Direct document access blocked for Reviewer (HTTP 403: {rev_get.json()['detail']})")

        # Verify Manager CANNOT see the draft document and gets 403 Forbidden
        mgr_docs = requests.get(f"{BASE_URL}/api/documents?role=Manager").json()["documents"]
        mgr_ids = [d["id"] for d in mgr_docs]
        assert test_doc_id not in mgr_ids, f"Manager should NOT see draft '{test_doc_id}'"
        mgr_get = requests.get(f"{BASE_URL}/api/document/{test_doc_id}?role=Manager")
        assert mgr_get.status_code == 403, f"Expected 403, got {mgr_get.status_code}"
        print(f"✓ Step A4: Manager CANNOT see draft '{test_doc_id}' (List excluded & HTTP 403 direct access).")

        # Step B: Originator clicks "Submit Document To Reviewer"
        print("\n--- Submitting Document to Reviewer (Originator Action) ---")
        sub_rev_resp = requests.post(
            f"{BASE_URL}/api/document/{test_doc_id}/submit_to_reviewer",
            json={"doc_id": test_doc_id, "user_name": "Vishal. R", "role": "Originator", "comments": "P&ID review submission"}
        )
        assert sub_rev_resp.status_code == 200, f"Submit failed: {sub_rev_resp.text}"
        sub_rev_data = sub_rev_resp.json()
        print(f"Submit response: {sub_rev_data['message']}")
        print(f"MongoDB uploaded: {sub_rev_data.get('mongo_uploaded')}")
        assert sub_rev_data.get("mongo_uploaded") is True, "BOM should be uploaded to MongoDB on submit"
        print("✓ Step B1 (Purpose 1): Latest BOM successfully uploaded to MongoDB on submit click.")

        # Verify Reviewer CAN now see the document
        rev_docs = requests.get(f"{BASE_URL}/api/documents?role=Reviewer").json()["documents"]
        rev_ids = [d["id"] for d in rev_docs]
        assert test_doc_id in rev_ids, f"Reviewer must now see '{test_doc_id}'"
        rev_get = requests.get(f"{BASE_URL}/api/document/{test_doc_id}?role=Reviewer")
        assert rev_get.status_code == 200, f"Reviewer should now have access, got {rev_get.status_code}"
        assert rev_get.json().get("workflow_stage") == "submitted_to_reviewer"
        print("✓ Step B2 (Purpose 2): Reviewer now has full access to the submitted PDF/P&ID.")

        # Verify Manager still CANNOT access (still at Reviewer stage)
        mgr_docs = requests.get(f"{BASE_URL}/api/documents?role=Manager").json()["documents"]
        mgr_ids = [d["id"] for d in mgr_docs]
        assert test_doc_id not in mgr_ids, "Manager should NOT see document before Reviewer submits"
        mgr_get = requests.get(f"{BASE_URL}/api/document/{test_doc_id}?role=Manager")
        assert mgr_get.status_code == 403, f"Manager should get 403, got {mgr_get.status_code}"
        print("✓ Step B3: Manager correctly blocked until Reviewer approves/submits.")

        # Step C: Reviewer clicks "Submit Document To Manager"
        print("\n--- Submitting Document to Manager (Reviewer Action) ---")
        sub_mgr_resp = requests.post(
            f"{BASE_URL}/api/document/{test_doc_id}/submit_to_manager",
            json={"doc_id": test_doc_id, "user_name": "Jane Reviewer", "role": "Reviewer", "comments": "BOM verified by engineering."}
        )
        assert sub_mgr_resp.status_code == 200, f"Submit to manager failed: {sub_mgr_resp.text}"
        print("✓ Step C1: Reviewer successfully submitted document to Manager.")

        # Verify Manager CAN now see and access the document
        mgr_docs = requests.get(f"{BASE_URL}/api/documents?role=Manager").json()["documents"]
        mgr_ids = [d["id"] for d in mgr_docs]
        assert test_doc_id in mgr_ids, f"Manager must now see '{test_doc_id}'"
        mgr_get = requests.get(f"{BASE_URL}/api/document/{test_doc_id}?role=Manager")
        assert mgr_get.status_code == 200, f"Manager should now have access, got {mgr_get.status_code}"
        assert mgr_get.json().get("workflow_stage") == "submitted_to_manager"
        print("✓ Step C2: Manager now has access to the submitted PDF/P&ID.")

        # Step D: Manager clicks "Approve The PDF"
        print("\n--- Approving Document (Manager Action) ---")
        appr_resp = requests.post(
            f"{BASE_URL}/api/document/{test_doc_id}/approve",
            json={"doc_id": test_doc_id, "manager_name": "Jaden Manager", "comments": "Approved for construction and issue."}
        )
        assert appr_resp.status_code == 200, f"Approval failed: {appr_resp.text}"
        print("✓ Step D1: Manager approved document successfully.")

        # Verify status is now 'approved' across all roles
        for r_name in ["Originator", "Reviewer", "Manager"]:
            docs = requests.get(f"{BASE_URL}/api/documents?role={r_name}").json()["documents"]
            match = next((d for d in docs if d["id"] == test_doc_id), None)
            assert match is not None, f"{r_name} should see approved doc"
            assert match["workflow_stage"] == "approved" or match.get("approved") is True
            print(f"✓ Step D2: {r_name} sees document as '{match['workflow_stage']}'.")

        print("\n=== ALL WORKFLOW & GATING TESTS PASSED PERFECTLY! ===")

    finally:
        # Restore original state if existed
        if orig_status:
            with open(status_file, "w", encoding="utf-8") as f:
                f.write(orig_status)
        if orig_approval:
            with open(approval_file, "w", encoding="utf-8") as f:
                f.write(orig_approval)

if __name__ == "__main__":
    test_workflow()
