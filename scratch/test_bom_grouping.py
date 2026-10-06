import json
import re
from collections import defaultdict

with open('downloads/P25008CTDPEPI1241501A01-09_P&ID_FOR_ADDITIONAL_2KTA_R32_PROJECT_-_REV_D_inspection_report.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

chars = data.get('characteristics', [])
p1 = [c for c in chars if int(c.get('page_number', c.get('sheet', 1))) == 1]

def classify_characteristic(item, all_items):
    raw = str(item.get('raw_ocr_text', '') or item.get('cleaned_text', '')).upper()
    assigned = str(item.get('assigned_tag', '') or item.get('associated_tag', '')).upper()
    ctype = str(item.get('characteristic_type', 'OTHER')).upper()
    b_num = item.get('balloon_number', item.get('id', 0))
    
    combined = f"{raw} {assigned}"
    
    # 1. Specific Valve subtypes
    if 'BFV' in combined or 'BUTTERFLY' in combined:
        return 'BFV', 'Butterfly Valve', 'VALVE', 'Butterfly Shut-off Valve'
    if 'BAV' in combined or 'BALL' in combined or (re.search(r'\bBV\b', combined) and 'VALVE' in ctype):
        return 'BV', 'Ball Valve', 'VALVE', 'Quarter-turn Ball Valve'
    if 'NRV' in combined or 'CKV' in combined or 'CHECK' in combined:
        return 'NRV', 'Check Valve (NRV)', 'VALVE', 'Non-Return Check Valve'
    if 'GAV' in combined or 'GATE' in combined or (re.search(r'\bGV\b', combined) and 'VALVE' in ctype):
        return 'GV', 'Gate Valve', 'VALVE', 'Wedge Gate Valve'
    if 'GLV' in combined or 'GLOBE' in combined:
        return 'GLV', 'Globe Valve', 'VALVE', 'Throttling Globe Valve'
    if any(k in combined for k in ['PCV', 'FCV', 'LCV', 'TCV', 'CONTROL']) or ('VALVE' in ctype and 'CV' in combined):
        return 'CV', 'Control Valve', 'VALVE', 'Modulating Control Valve'
    if any(k in combined for k in ['PSV', 'PRV', 'SAFETY', 'RELIEF']):
        return 'PSV', 'Safety / Relief Valve', 'VALVE', 'Pressure Relief Valve'
    if 'SOV' in combined or 'MOV' in combined or 'MOTOR VALVE' in combined:
        return 'SOV', 'Solenoid / Motor Valve', 'VALVE', 'Actuated Process Valve'
        
    # Check if general valve with size nearby
    if 'VALVE' in ctype:
        # Check nearby size
        size = item.get('diameter') or ''
        if not size:
            # Look at nearby text within 150px
            vx, vy, vw, vh = item.get('bounding_box', [0,0,0,0])
            vc_x, vc_y = vx + vw/2, vy + vh/2
            for o in all_items:
                if 'VALVE' not in str(o.get('characteristic_type', '')).upper():
                    ox, oy, ow, oh = o.get('bounding_box', [0,0,0,0])
                    dist = ((vc_x - (ox+ow/2))**2 + (vc_y - (oy+oh/2))**2)**0.5
                    if dist < 120:
                        otxt = str(o.get('cleaned_text', '')).upper()
                        m_nb = re.search(r'\b(\d+\s*NB)\b', otxt)
                        if m_nb:
                            size = m_nb.group(1)
                            break
        if size:
            return f"VALVE-{size}", f"{size} Process Valve", 'VALVE', f"{size} In-line Process Valve"
        return 'VALVE', 'Process Valve', 'VALVE', 'In-line Process Valve'
        
    # 2. Instruments
    if any(k in combined for k in ['PIT', 'PT', 'PG', 'PRESSURE']):
        return 'PT', 'Pressure Transmitter / Gauge', 'INSTRUMENT', 'Pressure Sensor / Gauge'
    if any(k in combined for k in ['FIT', 'FT', 'FLOW']):
        return 'FT', 'Flow Transmitter / Indicator', 'INSTRUMENT', 'Flow Rate Meter'
    if any(k in combined for k in ['LIT', 'LT', 'LEVEL']):
        return 'LT', 'Level Transmitter / Gauge', 'INSTRUMENT', 'Liquid Level Sensor'
    if any(k in combined for k in ['TIT', 'TT', 'TEMP']):
        return 'TT', 'Temperature Transmitter / Gauge', 'INSTRUMENT', 'Temperature Sensor'
    if 'INSTRUMENT' in ctype:
        return 'INST', 'Process Instrument', 'INSTRUMENT', 'Field Instrument Loop'
        
    # 3. Equipment & Pumps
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
        return 'EQUIP', f"{txt.title()}", 'EQUIPMENT', 'Process Unit Equipment'
        
    # 4. Piping & Lines
    m_line = re.search(r'\b(\d+-[A-Z0-9]+-[A-Z0-9\-]+)\b', combined)
    if m_line:
        l_tag = m_line.group(1)
        return 'LINE', f"Pipe Line ({l_tag})", 'PIPING', f"Process Piping Line {l_tag}"
    m_nb = re.search(r'\b(\d+\s*NB)\b', combined)
    if m_nb and ('LINE' in ctype or 'PIPING' in ctype or 'NOTE' in ctype):
        nb_val = m_nb.group(1)
        return 'LINE', f"{nb_val} Process Pipe Line", 'PIPING', f"Process Piping {nb_val}"

    return None

bom_groups = defaultdict(lambda: {"code": "", "name": "", "category": "", "desc": "", "qty": 0, "tags": []})

for c in p1:
    res = classify_characteristic(c, p1)
    if res:
        code, name, cat, desc = res
        b_num = c.get('balloon_number', c.get('id'))
        tag = c.get('assigned_tag') or c.get('cleaned_text') or f"#{b_num}"
        group_key = f"{code}_{name}"
        g = bom_groups[group_key]
        g["code"] = code
        g["name"] = name
        g["category"] = cat
        g["desc"] = desc
        g["qty"] += 1
        g["tags"].append(f"#{b_num}" if tag.startswith('VALVE') or tag == 'INSTRUMENT' else tag)

print("=== SEPARATED BILL OF MATERIALS (PAGE 1) ===")
for k, g in sorted(bom_groups.items(), key=lambda x: (x[1]['category'], -x[1]['qty'])):
    print(f"[{g['category']}] {g['code']:<12} | {g['name']:<28} | Qty: {g['qty']:<3} | Tags: {g['tags'][:5]}")
