import json, os

json_path = os.path.join(os.path.dirname(__file__), "..", "exports", "database_ready", "hierarchical_documents_all.json")
with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

for doc in data.get("documents", []):
    if "Mam" in doc.get("document_id", ""):
        print("Doc keys:", doc.keys())
        s0 = doc["sheets"][0]
        print("Sheet 0 keys:", s0.keys())
        for k in s0:
            if isinstance(s0[k], list):
                print(f"  {k}: list of {len(s0[k])} items")
        break
