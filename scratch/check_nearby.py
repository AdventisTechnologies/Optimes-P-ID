import json

with open("downloads/Mam's_PID_inspection_report.json") as f:
    d = json.load(f)

nearby = [c for c in d['characteristics'] if c.get('page_number') == 1 and 1600 <= c['bounding_box'][0] <= 1850 and 400 <= c['bounding_box'][1] <= 600]
print(f"Found {len(nearby)} characteristics in this area (x:1600..1850, y:400..600):")
for c in nearby:
    print(f"   [#{c.get('balloon_number')}] Type={c.get('characteristic_type')} Text='{c.get('cleaned_text')}' Box={c.get('bounding_box')}")
