import requests
import json

r = requests.get('http://127.0.0.1:8008/api/pid/association/P25008CTDPEPI1241501A01-09_P%26ID_FOR_ADDITIONAL_2KTA_R32_PROJECT_-_REV_D?page=1&max_distance=350&filter_mode=standard')
data = r.json()
print("Association keys:", list(data.keys()))
bom = data.get("bom_inventory", {})
print("\nBOM inventory items count:", len(bom))
for k, v in list(bom.items())[:15]:
    print(f"  [{k}] -> count: {v.get('count')}, category: {v.get('category')}, isa: {v.get('isa_code')}, tags: {v.get('tags')}")

associations = data.get("associations", [])
print(f"\nAssociations count: {len(associations)}")
for a in associations[:15]:
    print(f"  Tag: {a.get('tag_text')} -> Symbol: {a.get('symbol_canonical_name')} ({a.get('symbol_type')}) | ISA: {a.get('isa_code')}")
