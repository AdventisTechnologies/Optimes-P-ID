import sys, os
sys.path.insert(0, os.path.abspath('.'))
from pid_association import PIDAssociationEngine
import json

with open("downloads/Mam's_PID_inspection_report.json") as f:
    d = json.load(f)
p1_chars = [c for c in d['characteristics'] if c.get('page_number') == 1]
symbols = [c for c in p1_chars if c.get('characteristic_type') in ['VALVE', 'EQUIPMENT', 'INSTRUMENT']]
texts = [c for c in p1_chars if c.get('characteristic_type') not in ['VALVE', 'EQUIPMENT', 'INSTRUMENT']]

eng = PIDAssociationEngine(max_association_distance=350.0)
res = eng.associate(symbols, texts, max_distance=350.0, filter_mode='standard')
print(f"Total Associations: {len(res['associations'])}")
for a in res['associations']:
    s = a['symbol']
    t = a['tag']
    print(f"Symbol [{s['symbol_type']}] at {s['bbox']} <===> Tag '{t['text']}' ({t['canonical_name']}) dist={a['distance']:.1f}px")
