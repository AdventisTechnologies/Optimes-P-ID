"""
Seed and synchronize Optimes_p&id Employee_details collection in MongoDB
Database & URI loaded strictly from MONGODB variable in .env.
"""

import os
import sys
from pymongo import ASCENDING

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from mongo_client import get_primary_database, get_collection_name


def _hash_password(plain_pwd: str) -> str:
    try:
        import bcrypt
        return bcrypt.hashpw(plain_pwd.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    except Exception:
        return plain_pwd


def seed_employee_details():
    db = get_primary_database()
    if db is None:
        print("[ERROR] Could not connect to MongoDB via MONGODB in .env")
        return
    col_name = get_collection_name("MONGO_EMPLOYEE_COLLECTION", "Employee_details")
    col = db[col_name]

    # Sample / production employee list (passwords hashed before storage)
    raw_employees = [
        {
            "employee_id": 1001,
            "employee_name": "Dhanush",
            "designation": "Originator",
            "department": "Engineering Department",
            "email_id": "dhanush@company.com",
            "password": "Dhanush@1001",
            "phone_no": "7603934793",
            "role": "Originator",
            "is_active": True
        },
        {
            "employee_id": 1002,
            "employee_name": "Vishal",
            "designation": "Reviewer",
            "department": "Engineering Department",
            "email_id": "vishal@company.com",
            "password": "Vishal@1002",
            "phone_no": "9884858385",
            "role": "Reviewer",
            "is_active": True
        },
        {
            "employee_id": 1003,
            "employee_name": "Suganya",
            "designation": "Manager",
            "department": "Engineering Department",
            "email_id": "suganya@company.com",
            "password": "Suganya@1003",
            "phone_no": "7299335377",
            "role": "Manager",
            "is_active": True
        },
        {
            "employee_id": 1000,
            "employee_name": "John Doe",
            "username": "originator",
            "designation": "Lead Originator",
            "department": "Engineering Department",
            "email_id": "originator@company.com",
            "password": "123",
            "phone_no": "555-0100",
            "role": "Originator",
            "is_active": True
        },
        {
            "employee_id": 1004,
            "employee_name": "Jane Dylan",
            "username": "reviewer",
            "designation": "Senior Reviewer",
            "department": "Engineering Department",
            "email_id": "reviewer@company.com",
            "password": "123",
            "phone_no": "555-0104",
            "role": "Reviewer",
            "is_active": True
        },
        {
            "employee_id": 1005,
            "employee_name": "Jessica Dorothy",
            "username": "manager",
            "designation": "Engineering Manager",
            "department": "Engineering Department",
            "email_id": "manager@company.com",
            "password": "123",
            "phone_no": "555-0105",
            "role": "Manager",
            "is_active": True
        }
    ]

    # Hash passwords before storing
    employees = []
    for emp in raw_employees:
        doc = dict(emp)
        doc["password"] = _hash_password(doc["password"])
        employees.append(doc)

    # Create Indexes for fast authentication lookups
    col.create_index([("email_id", ASCENDING)], unique=True, name="idx_employee_email")
    col.create_index([("employee_id", ASCENDING)], name="idx_employee_id")
    col.create_index([("employee_name", ASCENDING)], name="idx_employee_name")

    # Upsert each employee
    for emp in employees:
        col.update_one(
            {"email_id": emp["email_id"]},
            {"$set": emp},
            upsert=True
        )

    print(f"[SUCCESS] Seeded {len(employees)} employees into {db.name}.{col_name}")
    for d in col.find():
        print(f"  - ID: {d.get('employee_id')}, Name: {d.get('employee_name')}, Email: {d.get('email_id')}, Designation: {d.get('designation')}, Role: {d.get('role')}")

if __name__ == "__main__":
    seed_employee_details()
