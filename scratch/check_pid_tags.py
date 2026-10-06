import json
import re

with open('downloads/P25008CTDPEPI1241501A01-09_P&ID_FOR_ADDITIONAL_2KTA_R32_PROJECT_-_REV_D_inspection_report.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

chars = data.get('characteristics', [])

valves = [c for c in chars if 'VALVE' in str(c.get('characteristic_type', '')).upper()]
print("Total valves across document:", len(valves))

# Check for valve types or texts
patterns = {
    'Ball Valve (BV)': [r'\bBV\b', r'\bBAV\b', r'BALL\s*VALVE'],
    'Butterfly Valve (BFV)': [r'\bBFV\b', r'BUTTERFLY'],
    'Check Valve (NRV/CV)': [r'\bNRV\b', r'\bCKV\b', r'CHECK\s*VALVE'],
    'Control Valve (CV/PCV/FCV)': [r'\bPCV\b', r'\bFCV\b', r'\bLCV\b', r'\bTCV\b', r'CONTROL\s*VALVE'],
    'Gate Valve (GV)': [r'\bGV\b', r'\bGAV\b', r'GATE\s*VALVE'],
    'Globe Valve (GLV)': [r'\bGLV\b', r'GLOBE\s*VALVE'],
    'Relief / Safety Valve (PSV/PRV)': [r'\bPSV\b', r'\bPRV\b', r'RELIEF', r'SAFETY'],
}

all_texts = [str(c.get('cleaned_text', '') or c.get('raw_ocr_text', '')) for c in chars]
print("\nScanning for valve tag patterns in all 2574 characteristics:")
for v_name, pats in patterns.items():
    matches = []
    for c in chars:
        txt = str(c.get('cleaned_text', '') or c.get('raw_ocr_text', ''))
        for p in pats:
            if re.search(p, txt, re.IGNORECASE):
                matches.append((c.get('balloon_number'), c.get('sheet', c.get('page_number')), txt))
                break
    print(f"  {v_name}: {len(matches)} matches")
    if matches:
        print("    Examples:", matches[:5])
