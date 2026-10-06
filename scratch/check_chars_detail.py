import json

with open("downloads/Mam's_PID_inspection_report.json", "r", encoding="utf-8") as f:
    rep = json.load(f)

p1_chars = [c for c in rep.get("characteristics", []) if c.get("page_number", 1) == 1]
print(f"Total Page 1 characteristics: {len(p1_chars)}")

for c in p1_chars:
    txt = c.get("cleaned_text", "")
    if any(k in txt.upper() for k in ["BV", "PDV", "DV", "NRV", "1800", "1801", "VALVE", "0000", "18019"]):
        print(f"Balloon #{c.get('balloon_number')}: '{txt}' | Box: {c.get('bounding_box')}")
