import json
import glob
import os
import re
from collections import Counter

for report_path in glob.glob('downloads/*_inspection_report.json'):
    print("==================================================")
    print("Report:", os.path.basename(report_path))
    with open(report_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    chars = data.get('characteristics', [])
    print(f"Total characteristics: {len(chars)}")
    
    # Check types
    types = Counter(c.get('characteristic_type', 'OTHER') for c in chars)
    print("Types:", dict(types))
    
    # Check any tag patterns in texts
    tag_matches = Counter()
    for c in chars:
        txt = str(c.get('cleaned_text', '') or c.get('raw_ocr_text', ''))
        # Find 2-4 letter codes
        m = re.findall(r'\b([A-Z]{2,4})\b', txt)
        for code in m:
            if code in ['BV', 'BAV', 'BFV', 'NRV', 'CKV', 'GV', 'GAV', 'GLV', 'CV', 'PCV', 'FCV', 'TCV', 'LCV', 'PSV', 'PRV', 'PT', 'FT', 'LT', 'TT', 'PI', 'TI', 'PMP', 'MOV', 'SOV']:
                tag_matches[code] += 1
    print("ISA Tag matches found:", dict(tag_matches))
