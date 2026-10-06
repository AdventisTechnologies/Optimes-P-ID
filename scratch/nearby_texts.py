import json
import math

with open('downloads/P25008CTDPEPI1241501A01-09_P&ID_FOR_ADDITIONAL_2KTA_R32_PROJECT_-_REV_D_inspection_report.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

chars = data.get('characteristics', [])
p1 = [c for c in chars if int(c.get('page_number', c.get('sheet', 1))) == 1]

valves = [c for c in p1 if 'VALVE' in str(c.get('characteristic_type', '')).upper()]
non_valves = [c for c in p1 if 'VALVE' not in str(c.get('characteristic_type', '')).upper()]

print(f"Page 1 has {len(valves)} valves and {len(non_valves)} text/other characteristics.\n")

for v in valves[:10]:
    vx, vy, vw, vh = v['bounding_box']
    vc_x = vx + vw/2
    vc_y = vy + vh/2
    
    nearby = []
    for o in non_valves:
        ox, oy, ow, oh = o['bounding_box']
        oc_x = ox + ow/2
        oc_y = oy + oh/2
        dist = math.hypot(vc_x - oc_x, vc_y - oc_y)
        if dist < 250:
            txt = o.get('cleaned_text') or o.get('raw_ocr_text')
            nearby.append((round(dist), txt, o.get('characteristic_type')))
            
    nearby.sort(key=lambda x: x[0])
    print(f"Valve #{v['balloon_number']} at ({vx}, {vy}):")
    for d, t, ctype in nearby[:4]:
        print(f"    ~{d}px: '{t}' [{ctype}]")
