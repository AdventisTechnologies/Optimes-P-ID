import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import json
from pid_association import PIDAssociationEngine

with open('downloads/Mam\'s_PID_inspection_report.json', 'r', encoding='utf-8') as f:
    rep = json.load(f)

chars = rep.get('characteristics', [])

# Separate symbols and OCR for Sheet 1 and Sheet 2
for sheet_num in [1, 2]:
    symbols = [c for c in chars if c.get('sheet') == sheet_num and (c.get('is_object') or c.get('cleaned_text') in ['VALVE', 'INSTRUMENT', 'EQUIPMENT', 'PUMP', 'TANK', 'MOTOR'])]
    ocr = [c for c in chars if c.get('sheet') == sheet_num and not (c.get('is_object') or c.get('cleaned_text') in ['VALVE', 'INSTRUMENT', 'EQUIPMENT', 'PUMP', 'TANK', 'MOTOR'])]
    
    engine = PIDAssociationEngine(max_association_distance=350.0)
    res = engine.associate(symbols, ocr)
    
    print(f"\n================ SHEET {sheet_num} ASSOCIATIONS ({len(res['associations'])} pairs) ================")
    for a in res['associations']:
        sid = a['symbol_id']
        stype = a['symbol_type']
        sbox = a['symbol_bbox']
        tid = a['tag_id']
        ttext = a['tag_text']
        tbox = a['tag_bbox']
        canon = a['canonical_name']
        conf = round(a['confidence'] * 100, 1)
        print(f"YOLO #{sid:03d} [{stype}] at ({sbox[0]}, {sbox[1]}) <==> OCR #{tid:03d} [{ttext}] at ({tbox[0]}, {tbox[1]}) -> {canon} ({conf}%)")

    print(f"\n================ SHEET {sheet_num} UNTAGGED YOLO SYMBOLS ({len(res['untagged_symbols'])}) ================")
    for u in res['untagged_symbols']:
        sid = u.get('id')
        stype = u.get('symbol_type')
        sbox = u.get('bbox')
        conf = round(u.get('confidence', 1.0) * 100, 1)
        print(f"Untagged YOLO #{sid:03d} [{stype}] at ({sbox[0]}, {sbox[1]}) ({conf}%)")

    print(f"\n================ SHEET {sheet_num} ORPHAN OCR TAGS ({len(res['orphan_tags'])}) ================")
    for o in res['orphan_tags']:
        tid = o.get('id')
        ttext = o.get('raw_text')
        tbox = o.get('bbox')
        print(f"Orphan OCR #{tid:03d} [{ttext}] at ({tbox[0]}, {tbox[1]})")
