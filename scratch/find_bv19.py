import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np
from ocr_engine import OCREngine

doc = pymupdf.open("Mam's_PID.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
gray_bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

ocr = OCREngine()
# Let's run 4 passes on gray_bgr and check every single detection containing '180019', '18019', 'BV', 'PDV', 'DV'
all_dets = []
for ang, rot in [(0, None), (90, cv2.ROTATE_90_COUNTERCLOCKWISE), (270, cv2.ROTATE_90_CLOCKWISE), (180, cv2.ROTATE_180)]:
    inp = gray_bgr if rot is None else cv2.rotate(gray_bgr, rot)
    res = ocr._predict_ocr(inp)
    d = ocr._format_ocr_result(res, ang, gray.shape[1], gray.shape[0], source_tag=f"ang_{ang}")
    all_dets.extend(d)

print(f"Total detections from 4 passes: {len(all_dets)}")
matches = [d for d in all_dets if any(k in d['text'].upper() for k in ['180019', '18019', '180001', 'PDV', 'BV', 'DV'])]
print(f"Matches for keys: {len(matches)}")
for m in matches:
    print(f"   [{m['source']:8s}] Text='{m['text']:12s}' (conf: {m['confidence']:.2f}) Box={m['bbox']}")
