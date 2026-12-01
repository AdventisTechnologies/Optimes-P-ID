"""test_e2e_workflow_audit.py
Verification script testing the complete MongoDB audit log workflow:
1. Verifies empty initial database state.
2. Imports a P&ID PDF with metadata provided in the Import section.
3. Originator submits to Reviewer.
4. Originator withdraws from Reviewer.
5. Reviewer submits to Manager.
6. Manager approves.
7. Queries GET /api/audit-logs and validates all returned records and fields.
8. Directly queries MongoDB Optimes_p&id (configured via MONGODB in .env) and asserts OptiMES40 receives 0 writes.
"""

import os
import urllib.request
import json
from mongo_client import get_primary_database, get_mongo_client, get_mongo_config, load_project_env

load_project_env()
BASE_URL = f"http://127.0.0.1:{os.getenv('PORT', '7500')}"

def post_json(endpoint, data=None, timeout=60):
    url = f"{BASE_URL}{endpoint}"
    body = json.dumps(data).encode("utf-8") if data else b""
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))

def get_json(endpoint, timeout=30):
    url = f"{BASE_URL}{endpoint}"
    req = urllib.request.Request(url)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))

def run_e2e_test():
    print("==================================================")
    print("🚀 STARTING WORKFLOW & AUDIT LOG E2E VERIFICATION")
    print("==================================================")

    # 1. Check initial audit logs from API (must be empty)
    res = get_json("/api/audit-logs")
    print(f"1. Initial audit logs count: {res.get('count')} (Expected: 0)")
    assert res.get("count") == 0, f"Expected 0 logs, got {res.get('count')}"

    # 2. Simulate Originator Import of PDF Drawing with Import Modal Details
    test_doc_id = "Bioxcent_Rev_2_Client"
    test_rev = "2"
    test_orig = "Dhanush"
    test_revw = "Jane Dylan"
    test_mgr = "Jessica Dorothy"

    print(f"\n2. Simulating Import of document '{test_doc_id}'...")
    import urllib.parse
    import_url = (
        f"/api/process/Bioxcent?"
        f"pages=1&use_yolo=true&custom_doc_id={urllib.parse.quote(test_doc_id)}&revision={urllib.parse.quote(test_rev)}"
        f"&originator_name={urllib.parse.quote(test_orig)}&reviewer_name={urllib.parse.quote(test_revw)}&manager_name={urllib.parse.quote(test_mgr)}"
    )
    import_res = post_json(import_url)
    print("   Import processed successfully!")

    # Check that audit log has 1 record (IMPORTED)
    logs_res = get_json("/api/audit-logs")
    print(f"   Audit logs after import: {logs_res.get('count')}")
    assert logs_res.get("count") >= 1, "Expected at least 1 audit record"
    first_log = logs_res["logs"][0]
    print(f"   Latest log action: {first_log['action']} ({first_log['action_text']})")
    print(f"   Direction: {first_log['direction']}, User: {first_log['action_by']['name']}")
    assert first_log["action"] in ["IMPORTED", "UPLOADED"]
    assert first_log["action_by"]["name"] == test_orig

    # 3. Originator submits to Reviewer
    print(f"\n3. Originator submitting '{test_doc_id}' to Reviewer...")
    submit_res = post_json(f"/api/document/{test_doc_id}/submit_to_reviewer", {
        "doc_id": test_doc_id,
        "user_name": test_orig,
        "role": "Originator",
        "reviewer_name": test_revw,
        "comments": "Please Go through The Doc"
    })
    print(f"   Submit response status: {submit_res.get('status')}")

    # Check audit log now has 2 records
    logs_res = get_json("/api/audit-logs")
    print(f"   Audit logs after submit to reviewer: {logs_res.get('count')}")
    latest_log = logs_res["logs"][0]
    print(f"   Latest action: {latest_log['action_text']}, Direction: {latest_log['direction']}")
    assert latest_log["action"] == "SUBMITTED"
    assert latest_log["direction"] == "To Reviewer"

    # 4. Originator withdraws from Reviewer
    print(f"\n4. Originator withdrawing '{test_doc_id}' from Reviewer...")
    withdraw_res = post_json(f"/api/document/{test_doc_id}/withdraw_from_reviewer", {
        "doc_id": test_doc_id,
        "user_name": test_orig,
        "role": "Originator",
        "reviewer_name": test_revw,
        "reason": "Sorry sent to the wrong ID",
        "comments": "Sorry sent to the wrong ID"
    })
    print(f"   Withdraw response status: {withdraw_res.get('status')}")

    # Check audit log now has 3 records
    logs_res = get_json("/api/audit-logs")
    print(f"   Audit logs after withdraw: {logs_res.get('count')}")
    latest_log = logs_res["logs"][0]
    print(f"   Latest action: {latest_log['action_text']}, Direction: {latest_log['direction']}")
    assert latest_log["action"] == "WITHDRAWN"
    assert latest_log["direction"] == "From Reviewer"

    # 5. Reviewer submits to Manager
    print(f"\n5. Reviewer submitting '{test_doc_id}' to Manager...")
    mgr_sub_res = post_json(f"/api/document/{test_doc_id}/submit_to_manager", {
        "doc_id": test_doc_id,
        "user_name": test_revw,
        "role": "Reviewer",
        "manager_name": test_mgr,
        "comments": "Reviewed and verified P&ID symbols. Forwarding to Manager."
    })
    print(f"   Submit to manager response status: {mgr_sub_res.get('status')}")

    # Check audit log
    logs_res = get_json("/api/audit-logs")
    print(f"   Audit logs after submit to manager: {logs_res.get('count')}")
    latest_log = logs_res["logs"][0]
    print(f"   Latest action: {latest_log['action_text']}, Direction: {latest_log['direction']}")
    assert latest_log["action"] == "SUBMITTED"
    assert latest_log["direction"] == "To Manager"

    # 6. Manager approves document
    print(f"\n6. Manager approving '{test_doc_id}'...")
    appr_res = post_json(f"/api/document/{test_doc_id}/approve", {
        "doc_id": test_doc_id,
        "manager_name": test_mgr,
        "comments": "Approved for construction and issue."
    })
    print(f"   Approval response status: {appr_res.get('status')}")

    # Check audit log now has 5 records
    logs_res = get_json("/api/audit-logs")
    print(f"   Audit logs after approval: {logs_res.get('count')}")
    latest_log = logs_res["logs"][0]
    print(f"   Latest action: {latest_log['action_text']}, Direction: {latest_log['direction']}")
    assert latest_log["action"] == "APPROVED"
    assert latest_log["direction"] == "To Manager"

    # 7. Check Filtering by Role & User
    orig_filter = get_json("/api/audit-logs?role=Originator")
    print(f"\n7. Filtered by role=Originator count: {orig_filter.get('count')}")
    for l in orig_filter["logs"]:
        assert l["action_by"]["role"].upper() == "ORIGINATOR"

    # 8. Check Direct MongoDB Records ONLY in Optimes_p&id (via MONGODB in .env) & confirm OptiMES40 untouched
    print("\n8. Direct MongoDB Collection Validation:")
    _, configured_db = get_mongo_config()
    assert configured_db == "Optimes_p&id", f"Expected MONGODB db 'Optimes_p&id', got '{configured_db}'"
    db = get_primary_database()
    assert db is not None, "Could not connect to Optimes_p&id via MONGODB in .env"

    audit_col = db["audit_logs"]
    doc_col = db["documents"]

    db_logs = list(audit_col.find({"doc_id": test_doc_id}))
    db_docs = list(doc_col.find({"doc_id": test_doc_id}))

    print(f"   [{db.name}] audit_logs for {test_doc_id}: {len(db_logs)} records")
    print(f"   [{db.name}] documents for {test_doc_id}: {len(db_docs)} records")
    assert len(db_logs) == 5, f"Expected 5 audit log records in {db.name}, found {len(db_logs)}"
    assert len(db_docs) == 1, f"Expected 1 document record in {db.name}, found {len(db_docs)}"

    doc_record = db_docs[0]
    print(f"   [{db.name}] Document current_stage: {doc_record.get('current_stage')}, current_status: {doc_record.get('current_status')}")
    assert doc_record.get("current_stage") == "COMPLETED"
    assert doc_record.get("current_status") == "APPROVED"

    # Check Schema Conformance with Screenshot 1
    sample_audit = db_logs[0]
    required_fields = [
        "_id", "doc_id", "revision", "assignment_id", "action", "stage",
        "action_by", "from_user", "to_user", "previous_status", "new_status",
        "reason", "comments", "meta", "action_at"
    ]
    for field in required_fields:
        assert field in sample_audit, f"Missing field '{field}' in MongoDB audit log in {db.name}"
    print(f"   [{db.name}] All Screenshot 1 schema fields validated successfully!")

    # Confirm OptiMES40 did NOT store the new document or audit records
    client = get_mongo_client()
    mes_db = client["OptiMES40"]
    mes_logs = mes_db["audit_logs"].count_documents({"doc_id": test_doc_id})
    mes_docs = mes_db["documents"].count_documents({"doc_id": test_doc_id})
    assert mes_logs == 0, f"OptiMES40.audit_logs should NOT receive new records (found {mes_logs})"
    assert mes_docs == 0, f"OptiMES40.documents should NOT receive new records (found {mes_docs})"
    print("   [OptiMES40] Confirmed untouched (0 records stored for test doc)!")

    print("\n==================================================")
    print("✅ ALL TESTS PASSED! WORKFLOW & AUDIT TRAIL VERIFIED")
    print("==================================================")

if __name__ == "__main__":
    run_e2e_test()
