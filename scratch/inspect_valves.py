import json

with open('downloads/P25008CTDPEPI1241501A01-09_P&ID_FOR_ADDITIONAL_2KTA_R32_PROJECT_-_REV_D_inspection_report.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

chars = data.get('characteristics', [])
valves = [c for c in chars if 'VALVE' in str(c.get('characteristic_type', '')).upper()]

print("First 20 valves:")
for v in valves[:20]:
    print(v)
