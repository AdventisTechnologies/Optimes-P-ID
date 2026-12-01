"""
Automated Test for MongoDB-backed Authentication
Tests /api/auth/login against Optimes_p&id employee collection (configured via MONGODB in .env)
"""

import os
import sys
import requests
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from mongo_client import get_employee_collection, load_project_env

load_project_env()
BASE_URL = f"http://127.0.0.1:{os.getenv('PORT', '7500')}"

def run_tests():
    print("=" * 60)
    print("🚀 Running MongoDB Authentication Verification Tests")
    print("=" * 60)

    # 1. Verify MongoDB collection
    col = get_employee_collection()
    assert col is not None, "Could not obtain Optimes_p&id employee collection via MONGODB in .env"
    print(f"\n[Step 1] Verifying MongoDB collection {col.full_name}...")
    count = col.count_documents({})
    print(f"  Found {count} employee documents in {col.full_name}.")
    for doc in col.find({}, {"_id": 0, "password": 0}):
        print(f"    - ID: {doc.get('employee_id')} | Name: {doc.get('employee_name')} | Email: {doc.get('email_id')} | Role: {doc.get('designation')}")

    assert count > 0, "No employee records found in MongoDB!"

    # 2. Test authenticating as Dhanush via email
    print("\n[Step 2] Testing Dhanush login via Email (dhanush@company.com)...")
    res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "dhanush@company.com",
        "password": "Dhanush@1001"
    })
    print(f"  Status: {res.status_code}")
    data = res.json()
    print(f"  Response: {json.dumps(data, indent=2)}")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    assert data["role"] == "Originator", f"Expected Originator, got {data['role']}"
    assert data["name"] == "Dhanush", f"Expected Dhanush, got {data['name']}"
    assert data["email"] == "dhanush@company.com"

    # 3. Test authenticating as Dhanush via employee name
    print("\n[Step 3] Testing Dhanush login via Employee Name ('Dhanush')...")
    res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "Dhanush",
        "password": "Dhanush@1001"
    })
    print(f"  Status: {res.status_code}")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    assert res.json()["name"] == "Dhanush"

    # 4. Test authenticating as Vishal via email (Reviewer)
    print("\n[Step 4] Testing Vishal login via Email (vishal@company.com)...")
    res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "vishal@company.com",
        "password": "Vishal@1002"
    })
    print(f"  Status: {res.status_code}")
    data = res.json()
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    assert data["role"] == "Reviewer", f"Expected Reviewer, got {data['role']}"
    assert data["name"] == "Vishal", f"Expected Vishal, got {data['name']}"
    print(f"  Vishal authenticated successfully as {data['role']}.")

    # 5. Test authenticating as Suganya via email (Manager)
    print("\n[Step 5] Testing Suganya login via Email (suganya@company.com)...")
    res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "suganya@company.com",
        "password": "Suganya@1003"
    })
    print(f"  Status: {res.status_code}")
    data = res.json()
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    assert data["role"] == "Manager", f"Expected Manager, got {data['role']}"
    assert data["name"] == "Suganya", f"Expected Suganya, got {data['name']}"
    print(f"  Suganya authenticated successfully as {data['role']}.")

    # 6. Test invalid password
    print("\n[Step 6] Testing invalid password rejection...")
    res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "dhanush@company.com",
        "password": "WrongPassword123"
    })
    print(f"  Status: {res.status_code}, Detail: {res.json().get('detail')}")
    assert res.status_code == 401, f"Expected 401, got {res.status_code}"
    assert "Invalid password" in res.json().get("detail", "")

    # 7. Test unknown user / email
    print("\n[Step 7] Testing unknown user rejection...")
    res = requests.post(f"{BASE_URL}/api/auth/login", json={
        "username": "ghost_user_999@company.com",
        "password": "AnyPassword"
    })
    print(f"  Status: {res.status_code}, Detail: {res.json().get('detail')}")
    assert res.status_code == 401, f"Expected 401, got {res.status_code}"
    assert "not found in Employee database" in res.json().get("detail", "")

    print("\n" + "=" * 60)
    print("✅ ALL MONGODB AUTHENTICATION API TESTS PASSED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    run_tests()
