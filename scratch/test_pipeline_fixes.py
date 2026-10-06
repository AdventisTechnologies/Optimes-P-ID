import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2
from ocr_engine import OCREngine
from deduplication import DeduplicationEngine

gray = cv2.imread('output_grayscale.png')
ocr = OCREngine()
dets = ocr.run_multi_pass_ocr(gray_master=gray, run_90_pass=False)
print(f'Total multi-pass raw detections: {len(dets)}')

dedup = DeduplicationEngine()
final = dedup.deduplicate(dets)
print(f'Total deduplicated callouts: {len(final)}')

print('\n=== TARGET DATES CHECK ===')
target_dates = [d for d in final if any(k in d['text'] for k in ['18.01', '20.12', '28.06', '08.12'])]
for d in target_dates:
    print(f"  Text: '{d['text']}' | Box: {d['bbox']} | Conf: {d['confidence']}")

print('\n=== TARGET BUNDED / UNDERGROUND CHECK ===')
bunded = [d for d in final if any(k in d['text'] for k in ['UNDERGROUND', 'BUNDED', 'WALL', 'FILLED', 'M-SAND'])]
for d in bunded:
    print(f"  Text: '{d['text']}' | Box: {d['bbox']} | Conf: {d['confidence']}")
