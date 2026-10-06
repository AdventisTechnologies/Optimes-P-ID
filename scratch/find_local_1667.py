import sys, os
sys.path.insert(0, os.path.abspath("."))
import json

with open("downloads/Mam's_PID_inspection_report.json") as f:
    d = json.load(f)

# Let's check characteristic #20 in detail
for c in d['characteristics']:
    b = c['bounding_box']
    if 1640 <= b[0] <= 1720 and 420 <= b[1] <= 490:
        print(c)
