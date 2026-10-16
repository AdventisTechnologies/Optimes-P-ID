import json

for fname in ['downloads/page_4_inspection_report.json', 'downloads/1034-PR-PID-061_REV-03-PID_inspection_report.json']:
    with open(fname, 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(f"=== {fname} ===")
    count = 0
    for c in data['characteristics']:
        cat = c.get('characteristic_type')
        txt = c.get('cleaned_text') or c.get('raw_ocr_text') or ""
        # Check if classified as GDT, SYMBOL, or has symbols
        if cat in ['GDT', 'SYMBOL'] or not any(ch.isalnum() for ch in txt) or any(s in txt for s in ["⟂", "⌖", "⫽", "∠", "⏥", "—", "○", "◎", "⌓", "⌒", "⌯", "↗", "⌰", "Ra", "Ⓜ", "△", "▲", "▽", "▼", "◇"]):
            print(f"  Balloon #{c.get('balloon_number')}: Type={cat}, Text={repr(txt)}")
            count += 1
    print(f"Total symbol items in {fname}: {count}\n")
