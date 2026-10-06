import json

with open("downloads/Mam's_PID_inspection_report.json", "r") as f:
    data = json.load(f)

chars = data.get("characteristics", [])
print(f"Total characteristics: {len(chars)}")

targets = ["OVERFLOW", "UPVC", "180018", "180003", "180076", "180019", "PDV", "NRV", "BV", "VALVE"]
for tgt in targets:
    matches = [c for c in chars if any(tgt in str(v).upper() for v in c.values())]
    print(f"Target {tgt:10s} -> {len(matches):3d} entries found")
    for m in matches[:3]:
        b = m.get("balloon_number", m.get("char_id"))
        t = m.get("characteristic_type")
        txt = m.get("cleaned_text", m.get("raw_ocr_text"))
        box = m.get("bounding_box")
        print(f"   [#{b}] Type={t} Text='{txt}' Box={box}")
