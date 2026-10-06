import json
from collections import Counter

with open('downloads/P25008CTDPEPI1241501A01-09_P&ID_FOR_ADDITIONAL_2KTA_R32_PROJECT_-_REV_D_inspection_report.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

chars = data.get('characteristics', [])
print("Total chars:", len(chars))

# Look at page 1 chars
p1 = [c for c in chars if int(c.get('page_number', c.get('sheet', 1))) == 1]
print("Page 1 chars:", len(p1))

types = Counter(c.get('characteristic_type', 'OTHER') for c in p1)
print("Page 1 types:")
for t, cnt in types.most_common():
    print(f"  {t}: {cnt}")

print("\nSample items:")
for c in p1[:25]:
    b_num = c.get('balloon_number')
    ctype = c.get('characteristic_type')
    raw = c.get('raw_ocr_text')
    cleaned = c.get('cleaned_text')
    assigned = c.get('assigned_tag')
    print(f"  #{b_num} | type: {ctype} | text: {cleaned} | raw: {raw} | assigned: {assigned}")
