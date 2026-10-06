import json, re
from collections import defaultdict

docs = [
    'P25008CTDPEPI1241501A01-09_P&ID_FOR_ADDITIONAL_2KTA_R32_PROJECT_-_REV_D',
    'P24006PEDGP91507B01',
    'P24006PEDGP91509B01'
]

def classify(item, all_items):
    raw = str(item.get('raw_ocr_text', '') or item.get('cleaned_text', '')).upper()
    assigned = str(item.get('assigned_tag', '') or item.get('associated_tag', '')).upper()
    ctype = str(item.get('characteristic_type', 'OTHER')).upper()
    b_num = item.get('balloon_number', item.get('id', 0))
    combined = f'{raw} {assigned} {ctype}'
    
    if 'BFV' in combined or 'BUTTERFLY' in combined:
        return 'BFV', 'Butterfly Valve', 'VALVE', 'Butterfly Shut-off Valve'
    if 'BAV' in combined or 'BALL' in combined or (re.search(r'\bBV\b', combined) and ('VALVE' in ctype or 'BV' in raw)):
        return 'BV', 'Ball Valve', 'VALVE', 'Quarter-turn Ball Valve'
    if 'NRV' in combined or 'CKV' in combined or 'CHECK' in combined:
        return 'NRV', 'Check Valve (NRV)', 'VALVE', 'Non-Return Check Valve'
    if 'GAV' in combined or 'GATE' in combined or (re.search(r'\bGV\b', combined) and 'VALVE' in ctype):
        return 'GV', 'Gate Valve', 'VALVE', 'Wedge Gate Valve'
    if 'GLV' in combined or 'GLOBE' in combined:
        return 'GLV', 'Globe Valve', 'VALVE', 'Throttling Globe Valve'
    if any(k in combined for k in ['PCV', 'FCV', 'LCV', 'TCV', 'CONTROL']) or ('VALVE' in ctype and re.search(r'\bCV\b', combined)):
        return 'CV', 'Control Valve', 'VALVE', 'Modulating Control Valve'
    if any(k in combined for k in ['PSV', 'PRV', 'SAFETY', 'RELIEF']):
        return 'PSV', 'Safety / Relief Valve', 'VALVE', 'Pressure Relief Valve'
    if 'SOV' in combined or 'MOV' in combined or 'MOTOR VALVE' in combined:
        return 'SOV', 'Solenoid / Motor Valve', 'VALVE', 'Actuated Process Valve'
    if 'VALVE' in ctype or 'VALVE_TAG' in ctype or 'VALVE' in raw:
        size = item.get('diameter') or ''
        if not size:
            vx, vy, vw, vh = item.get('bounding_box', [0,0,0,0])
            for o in all_items:
                if 'VALVE' not in str(o.get('characteristic_type', '')).upper():
                    ox, oy, ow, oh = o.get('bounding_box', [0,0,0,0])
                    dist = ((vx - ox)**2 + (vy - oy)**2)**0.5
                    if dist < 120:
                        otxt = str(o.get('cleaned_text', '')).upper()
                        m_nb = re.search(r'\b(\d+\s*NB)\b', otxt)
                        if m_nb:
                            size = m_nb.group(1)
                            break
        if size:
            return f'VALVE-{size}', f'{size} Process Valve', 'VALVE', f'{size} In-line Process Valve'
        return 'VALVE', 'Process Valve', 'VALVE', 'In-line Process Valve'

    if any(k in combined for k in ['PIT', 'PT', 'PG', 'PI', 'PRESSURE']):
        return 'PT', 'Pressure Transmitter / Gauge', 'INSTRUMENT', 'Pressure Sensor / Gauge'
    if any(k in combined for k in ['FIT', 'FT', 'FLOW', 'FI']):
        return 'FT', 'Flow Transmitter / Indicator', 'INSTRUMENT', 'Flow Rate Meter'
    if any(k in combined for k in ['LIT', 'LT', 'LEVEL', 'LI']):
        return 'LT', 'Level Transmitter / Gauge', 'INSTRUMENT', 'Liquid Level Sensor'
    if any(k in combined for k in ['TIT', 'TT', 'TEMP', 'TI']):
        return 'TT', 'Temperature Transmitter / Gauge', 'INSTRUMENT', 'Temperature Sensor'
    if 'INSTRUMENT' in ctype:
        return 'INST', 'Process Instrument', 'INSTRUMENT', 'Field Instrument Loop'

    if 'PUMP' in combined or 'PUMP' in ctype:
        if 'CENTRIFUGAL' in combined:
            return 'P-CENT', 'Centrifugal Pump', 'EQUIPMENT', 'Process Centrifugal Pump'
        if 'METERING' in combined:
            return 'P-MET', 'Metering Pump', 'EQUIPMENT', 'Precision Dosing Pump'
        return 'PMP', 'Process Pump', 'EQUIPMENT', 'Fluid Transport Pump'
    if 'MOTOR' in combined or 'MOTOR' in ctype:
        return 'MTR', 'Electric Drive Motor', 'MOTOR', 'Electric Prime Mover'
    if 'TANK' in combined or 'VESSEL' in combined:
        return 'TK', 'Storage Tank / Vessel', 'EQUIPMENT', 'Atmospheric / Pressure Vessel'
    if 'EQUIPMENT' in ctype:
        txt = item.get('cleaned_text') or 'Equipment'
        return 'EQUIP', str(txt).title()[:25], 'EQUIPMENT', 'Process Unit Equipment'

    m_line = re.search(r'\b(\d+-[A-Z0-9]+-[A-Z0-9\-]+)\b', combined)
    if m_line:
        l_tag = m_line.group(1)
        return 'LINE', f'Pipe Line ({l_tag})', 'PIPING', f'Process Piping Line {l_tag}'
    m_nb = re.search(r'\b(\d+\s*NB)\b', combined)
    if m_nb and ('LINE' in ctype or 'PIPING' in ctype or 'NOTE' in ctype):
        nb_val = m_nb.group(1)
        return 'LINE', f'{nb_val} Process Pipe Line', 'PIPING', f'Process Piping {nb_val}'

    return None

for doc in docs:
    with open(f'downloads/{doc}_inspection_report.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    chars = data.get('characteristics', [])
    p1 = [c for c in chars if int(c.get('page_number', c.get('sheet', 1))) == 1]
    groups = defaultdict(lambda: {'count': 0, 'tags': []})
    for c in p1:
        res = classify(c, p1)
        if res:
            code, name, cat, desc = res
            groups[f'{cat}|{code}|{name}']['count'] += 1
            t = c.get('assigned_tag') or c.get('cleaned_text') or ('#' + str(c.get('balloon_number')))
            groups[f'{cat}|{code}|{name}']['tags'].append(t)
    print(f'=== {doc} (Page 1) ===')
    for k, v in sorted(groups.items()):
        cat, code, name = k.split('|')
        print(f'  [{cat}] {code:<10} | {name:<26} | Qty: {v["count"]} | Sample Tags: {v["tags"][:3]}')
