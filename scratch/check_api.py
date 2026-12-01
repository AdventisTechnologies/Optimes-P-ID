import urllib.request, json

url = "http://localhost:7500/api/pid/association/Mam%27s_PID?page=1&max_distance=350&filter_mode=standard"
with urllib.request.urlopen(url) as response:
    data = json.loads(response.read().decode())

symbols = data.get("symbols", [])
texts = data.get("ocr_texts", [])
assocs = data.get("associations", [])

print(f"Page 1 API Check:")
print(f" - Detected P&ID Equipment/Valves: {len(symbols)}")
print(f" - Detected OCR Text Callouts:    {len(texts)}")
print(f" - P&ID Object-Tag Associations:  {len(assocs)}")

print("\nSample Associations:")
for a in assocs[:8]:
    sym = a.get("symbol_type", "")
    tag = a.get("tag_text", "")
    canon = a.get("canonical_name", "")
    dist = a.get("spatial_distance", 0)
    print(f"   * {sym:10s} <---> '{tag}' ({canon}, dist: {dist:.1f}px)")
