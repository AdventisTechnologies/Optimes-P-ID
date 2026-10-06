import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, numpy as np
from ocr_engine import OCREngine
from deduplication import DeduplicationEngine

gray = cv2.imread('output_grayscale.png')
ocr = OCREngine()
dets = ocr.run_multi_pass_ocr(gray_master=gray, run_90_pass=False)
dedup = DeduplicationEngine()
final = dedup.deduplicate(dets)

vis = gray.copy() if len(gray.shape) == 3 else cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
for d in final:
    bx0, by0, bw, bh = d['bbox']
    txt = d['text']
    cv2.rectangle(vis, (bx0, by0), (bx0 + bw, by0 + bh), (0, 180, 0), 3)
    cv2.putText(vis, txt[:45], (bx0, max(20, by0 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 200), 2)

# Save exact crop 1: UNDERGROUND BUNDED WALL AREA FILLED WITH M-SAND
# Box is around y=5800:5950, x=2650:4550
crop1 = vis[5800:5950, 2650:4550]
cv2.imwrite('scratch/verified_crop_bunded.png', crop1)

# Save exact crop 2: Revision table (28.06.2024, 18.01.2024, 20.12.2023, 08.12.2023)
# Box is around y=6500:6750, x=2300:3300
crop2 = vis[6500:6750, 2300:3300]
cv2.imwrite('scratch/verified_crop_dates.png', crop2)

print('Saved scratch/verified_crop_bunded.png and scratch/verified_crop_dates.png')
