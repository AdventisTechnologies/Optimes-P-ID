import sys, os
sys.path.insert(0, os.path.abspath("."))
from server import get_pid_association

import json
with open("downloads/Mam's_PID_inspection_report.json") as f:
    d = json.load(f)
raw_chars = d.get("characteristics", [])
print(f"Total characteristics in JSON: {len(raw_chars)}")
p1_chars = [c for c in raw_chars if int(c.get("page_number", c.get("sheet", 1))) == 1]
print(f"Page 1 characteristics in JSON: {len(p1_chars)}")
if p1_chars:
    print(f"Sample characteristic: {p1_chars[0]}")
# Let's inspect get_pid_association manually
min_confidence = 0.2
max_distance = 350.0
filter_mode = "standard"

symbols = []
ocr_texts = []

for c in p1_chars:
    conf = float(c.get("confidence", 1.0))
    if conf < min_confidence:
        continue
    cat = str(c.get("characteristic_type", "OTHER")).upper()
    bbox = c.get("bounding_box") or c.get("bbox")
    if not bbox:
        continue

    if cat in ["VALVE", "INSTRUMENT", "EQUIPMENT", "PUMP", "TANK", "MOTOR", "REACTOR", "HEAT_EXCHANGER", "OBJECT", "COMPONENT"] or c.get("is_object"):
        symbols.append(c)
    else:
        ocr_texts.append(c)

print(f"Manual check on p1_chars: symbols={len(symbols)}, ocr_texts={len(ocr_texts)}")
from pid_association import PIDAssociationEngine
eng = PIDAssociationEngine(max_association_distance=max_distance)
assoc_res = eng.associate(symbols, ocr_texts, max_distance=max_distance, filter_mode=filter_mode)
print(f"Manual association result: {len(assoc_res.get('associations', []))} associations!")
for a in assoc_res.get('associations', [])[:8]:
    s = a.get('symbol', {}).get('cleaned_text', '')
    t = a.get('associated_text', {}).get('cleaned_text', '')
    d = a.get('distance', 0)
    print(f"   [MANUAL] {s:12s} <--> '{t}' ({d:.1f}px)")
