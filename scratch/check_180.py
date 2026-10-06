import json

with open("downloads/Mam's_PID_inspection_report.json", "r") as f:
    data = json.load(f)

chars = data.get("characteristics", [])
matches = [c for c in chars if "180" in str(c.get("cleaned_text", "")) or "180" in str(c.get("raw_ocr_text", ""))]
print(f"Total '180' matches: {len(matches)}")
for m in matches:
    print(f"   [#{m.get('balloon_number')}] Text='{m.get('cleaned_text')}' Box={m.get('bounding_box')}")
