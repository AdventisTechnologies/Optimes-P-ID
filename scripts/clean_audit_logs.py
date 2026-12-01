"""clean_audit_logs.py
Clear workflow collections (audit_logs & documents) in the database configured
by MONGODB in .env (Optimes_p&id only) while keeping indexes intact.
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from mongo_client import get_primary_database, get_collection_name


def clean_database_collections():
    db = get_primary_database()
    if db is None:
        print("Error: Could not connect to MongoDB via MONGODB in .env")
        return

    print(f"=== Database: {db.name} (from MONGODB in .env) ===")
    target_cols = [
        get_collection_name("MONGO_AUDIT_COLLECTION", "audit_logs"),
        get_collection_name("MONGO_DOCUMENTS_COLLECTION", "documents"),
    ]

    existing = db.list_collection_names()
    for col_name in target_cols:
        if col_name in existing:
            res = db[col_name].delete_many({})
            print(f"  {col_name}: deleted {res.deleted_count} documents")
            print(f"  {col_name} remaining count: {db[col_name].count_documents({})}")
            indexes = [idx['name'] for idx in db[col_name].list_indexes()]
            print(f"  {col_name} indexes intact: {indexes}")


if __name__ == '__main__':
    clean_database_collections()
