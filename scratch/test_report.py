import urllib.request
import json

req = urllib.request.Request("http://localhost:8008/api/documents")
with urllib.request.urlopen(req) as res:
    data = json.load(res)
    for d in data.get("documents", []):
        if "25008" in d["id"]:
            print("Found in /api/documents:")
            print("ID:", d["id"])
            print("Processed:", d["processed"])
            print("Total pages:", d["total_pages"])
            print("Processed pages:", d["processed_pages"])
            print("Total characteristics:", d["total_characteristics"])
