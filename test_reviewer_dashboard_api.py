"""test_reviewer_dashboard_api.py

End-to-end verification for the Reviewer Dashboard & Workflow:
1. Reviewer authentication via Optimes_p&id (MONGODB in .env).
2. Draft isolation (Reviewer does NOT see unsubmitted Originator drafts).
3. Originator submits -> Reviewer Home ("Recently Uploaded by Originator") & "Unopened Documents".
4. Reviewer opens in Analyser (mark_review_started) -> moves to "Reviewed but Not Submitted" (idempotent).
5. Reviewer clicks "Send Back to Originator" -> SENT_BACK logged, moves back to Originator, Reviewer gated out (403).
6. Originator resubmits -> Reviewer opens -> Reviewer submits to Manager -> moves to "Reviewed and Submitted".
7. Audit log role & user filtering + clean Optimes_p&id-only persistence (OptiMES40 untouched).
"""

import os
import sys
from fastapi.testclient import TestClient

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import server
import workflow_mongo_sync
from mongo_client import get_primary_database, get_mongo_client, load_project_env

load_project_env()
client = TestClient(server.app)


def run_reviewer_e2e_test():
    print("=" * 66)
    print("🧪 STARTING REVIEWER DASHBOARD & WORKFLOW E2E VERIFICATION")
    print("=" * 66)

    test_doc = "REV-FLOW-E2E-001"

    # Clean slate for test doc
    db = get_primary_database()
    assert db is not None, "Optimes_p&id unreachable via MONGODB in .env"
    db["documents"].delete_many({"doc_id": test_doc})
    db["audit_logs"].delete_many({"doc_id": test_doc})

    # 1. Authenticate Reviewer (Vishal)
    res_login = client.post("/api/auth/login", json={
        "username": "vishal@company.com",
        "password": os.environ.get("_TEST_REV_PWD", "Vishal@1002")
    })
    assert res_login.status_code == 200, f"Reviewer login failed: {res_login.text}"
    user = res_login.json()
    assert user["role"] == "Reviewer" and user["name"] == "Vishal"
    print(f"1. ✓ Reviewer authenticated: {user['name']} ({user['role']}) -> token prefix {user['token'][:12]}...")

    # 2. Originator imports draft -> must NOT showcase on Reviewer dashboard
    workflow_mongo_sync.record_import_event(
        doc_id=test_doc,
        revision="REV_01",
        originator_name="Dhanush",
        reviewer_name="Vishal",
        manager_name="Suganya"
    )
    rev_dash0 = client.get("/api/dashboard/reviewer-data").json()
    assert all(d["id"] != test_doc for d in rev_dash0["all_files"]), "Draft doc must NOT appear on Reviewer Home"
    orig_dash0 = client.get("/api/dashboard/originator-data").json()
    assert any(d["id"] == test_doc for d in orig_dash0["not_submitted"]), "Draft doc should appear in Originator Not Submitted"
    assert client.get(f"/api/document/{test_doc}?role=Reviewer").status_code == 403
    print("2. ✓ Draft document isolated from Reviewer (visible only to Originator).")

    # 3. Originator submits to Reviewer -> appears in Reviewer Home & Unopened Documents
    sub_res = client.post(f"/api/document/{test_doc}/submit_to_reviewer", json={
        "doc_id": test_doc,
        "user_name": "Dhanush",
        "reviewer_name": "Vishal",
        "revision": "REV_01",
        "comments": "Please Go through The Doc"
    })
    assert sub_res.status_code == 200

    rev_dash1 = client.get("/api/dashboard/reviewer-data").json()
    assert any(d["id"] == test_doc for d in rev_dash1["recent_files"]), "Submitted doc missing from Reviewer Home recent_files"
    assert any(d["id"] == test_doc for d in rev_dash1["unopened_documents"]), "Submitted doc missing from Unopened Documents"
    assert all(d["id"] != test_doc for d in rev_dash1["reviewed_not_submitted"])
    assert all(d["id"] != test_doc for d in rev_dash1["reviewed_and_submitted"])
    print("3. ✓ Originator submitted -> shown in Reviewer Home & Unopened Documents.")

    # 4. Reviewer clicks "Proceed To P&ID Analyser" -> marks REVIEW_STARTED -> Reviewed but Not Submitted
    open_res = client.post(f"/api/document/{test_doc}/mark_review_started", json={
        "doc_id": test_doc,
        "user_name": "Vishal",
        "role": "Reviewer",
        "revision": "REV_01"
    })
    assert open_res.status_code == 200
    assert open_res.json()["workflow"]["stage"] == "review_started"
    # Second call should be idempotent (no duplicate REVIEW_STARTED log)
    client.post(f"/api/document/{test_doc}/mark_review_started", json={"doc_id": test_doc, "user_name": "Vishal"})

    rev_dash2 = client.get("/api/dashboard/reviewer-data").json()
    assert all(d["id"] != test_doc for d in rev_dash2["unopened_documents"])
    assert any(d["id"] == test_doc for d in rev_dash2["reviewed_not_submitted"]), "Doc must move to Reviewed but Not Submitted"
    print("4. ✓ Reviewer opened doc -> moved to Reviewed but Not Submitted (idempotent).")

    # 5. Reviewer clicks "Send Back to Originator"
    sb_res = client.post(f"/api/document/{test_doc}/send_back_to_originator", json={
        "doc_id": test_doc,
        "user_name": "Vishal",
        "role": "Reviewer",
        "revision": "REV_01",
        "reason": "Missing valve tag annotations",
        "comments": "Please update nozzle line tags and resubmit."
    })
    assert sb_res.status_code == 200
    rev_dash3 = client.get("/api/dashboard/reviewer-data").json()
    assert all(d["id"] != test_doc for d in rev_dash3["all_files"]), "Sent back doc should clear from active Reviewer list"
    assert client.get(f"/api/document/{test_doc}?role=Reviewer").status_code == 403
    orig_dash_sb = client.get("/api/dashboard/originator-data").json()
    orig_match = [d for d in orig_dash_sb["not_submitted"] if d["id"] == test_doc]
    assert orig_match and "Sent Back" in orig_match[0]["status_label"], "Originator must see Sent Back status"
    print("5. ✓ Reviewer sent back to Originator -> logged SENT_BACK, Originator notified, Reviewer gated (403).")

    # 6. Originator resubmits -> Reviewer opens -> Reviewer submits to Manager -> Reviewed and Submitted
    client.post(f"/api/document/{test_doc}/submit_to_reviewer", json={
        "doc_id": test_doc,
        "user_name": "Dhanush",
        "reviewer_name": "Vishal",
        "revision": "REV_01"
    })
    client.post(f"/api/document/{test_doc}/mark_review_started", json={"doc_id": test_doc, "user_name": "Vishal"})
    mgr_sub = client.post(f"/api/document/{test_doc}/submit_to_manager", json={
        "doc_id": test_doc,
        "user_name": "Vishal",
        "manager_name": "Suganya",
        "revision": "REV_01",
        "comments": "Please Approve this file"
    })
    assert mgr_sub.status_code == 200

    rev_dash4 = client.get("/api/dashboard/reviewer-data").json()
    assert all(d["id"] != test_doc for d in rev_dash4["unopened_documents"])
    assert all(d["id"] != test_doc for d in rev_dash4["reviewed_not_submitted"])
    assert any(d["id"] == test_doc for d in rev_dash4["reviewed_and_submitted"]), "Doc must move to Reviewed and Submitted"
    print("6. ✓ Reviewer submitted to Manager -> moved to Reviewed and Submitted.")

    # 7. Verify Audit Logs & Optimes_p&id-only isolation
    audits = client.get("/api/audit-logs?role=Reviewer").json()["logs"]
    doc_rev_audits = [a for a in audits if a["doc_id"] == test_doc]
    actions = [a["action"] for a in doc_rev_audits]
    print(f"7. ✓ Reviewer audit actions for {test_doc}: {actions}")
    assert "SUBMITTED" in actions and "SENT_BACK" in actions and "REVIEW_STARTED" in actions
    assert actions.count("REVIEW_STARTED") == 2, f"Expected exactly 2 REVIEW_STARTED events (1 per review round), got {actions.count('REVIEW_STARTED')}"

    raw_c = get_mongo_client()
    assert raw_c["OptiMES40"]["documents"].count_documents({"doc_id": test_doc}) == 0
    assert raw_c["OptiMES40"]["audit_logs"].count_documents({"doc_id": test_doc}) == 0
    print("8. ✓ Confirmed OptiMES40 remained untouched (0 writes).")

    # Cleanup temporary test records
    db["documents"].delete_many({"doc_id": test_doc})
    db["audit_logs"].delete_many({"doc_id": test_doc})
    db["Bill_of_material"].delete_many({"document_id": test_doc})
    for suf in ["_workflow_status.json", "_approval.json"]:
        fp = os.path.join(BASE_DIR, "downloads", f"{test_doc}{suf}")
        if os.path.exists(fp):
            os.remove(fp)

    print("=" * 66)
    print("✅ ALL REVIEWER DASHBOARD & WORKFLOW E2E TESTS PASSED!")
    print("=" * 66)


if __name__ == "__main__":
    run_reviewer_e2e_test()
