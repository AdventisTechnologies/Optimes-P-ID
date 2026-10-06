import json

with open("downloads/Mam's_PID_inspection_report.json") as f:
    d = json.load(f)

for b_num in [21, 22, 23, 24, 28, 29, 30, 44, 45]:
    matches = [c for c in d['characteristics'] if c.get('balloon_number') == b_num and c.get('page_number') == 1]
    for m in matches:
        print(f"Balloon #{b_num}: Type={m.get('characteristic_type')} Text='{m.get('cleaned_text')}' Box={m.get('bounding_box')}")
