"""Remove the retired event_key field from workflow audit records.

Run with the application's Python environment after configuring MONGODB in .env.
Only the event_key field and its former unique index are changed.
"""

import os
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from mongo_client import get_collection_name, get_primary_database


def main() -> int:
    db = get_primary_database()
    if db is None:
        print("MongoDB is unavailable. Configure MONGODB in .env and rerun.")
        return 1

    collection = db[get_collection_name("MONGO_AUDIT_COLLECTION", "audit_logs")]
    matches = collection.count_documents({"event_key": {"$exists": True}})
    if matches:
        result = collection.update_many(
            {"event_key": {"$exists": True}},
            {"$unset": {"event_key": ""}},
        )
        print(f"Removed event_key from {result.modified_count} audit record(s).")
    else:
        print("No audit records contain event_key.")

    try:
        indexes = list(collection.list_indexes())
        if any(index.get("name") == "uq_workflow_audit_event_key" for index in indexes):
            collection.drop_index("uq_workflow_audit_event_key")
            print("Dropped uq_workflow_audit_event_key index.")
    except Exception as exc:
        print(f"Could not inspect/drop the former event_key index: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
