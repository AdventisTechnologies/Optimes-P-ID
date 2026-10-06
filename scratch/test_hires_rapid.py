import sys, os
sys.path.insert(0, os.path.abspath('.'))
import cv2, pymupdf, numpy as np
from rapidocr_onnxruntime import RapidOCR

doc = pymupdf.open("Mam's_PID.pdf")
pix = doc[0].get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

ocr = RapidOCR(det_limit_side_len=2400)
ocr.text_det.postprocess_op.box_thresh = 0.35
ocr.text_det.postprocess_op.thresh = 0.2
ocr.text_det.postprocess_op.max_candidates = 2500

# Test 90 CW (pass 270)
rot270 = cv2.rotate(gray, cv2.ROTATE_90_CLOCKWISE)
res, _ = ocr(cv2.cvtColor(rot270, cv2.COLOR_GRAY2BGR))
h, w = gray.shape[:2]
print(f"Total detected in rot270: {len(res or [])}")
for r in res or []:
    poly = r[0]
    txt = r[1]
    xs = [p[1] for p in poly]
    ys = [h - 1 - p[0] for p in poly]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    if 1600 <= min_x <= 1750 and 400 <= min_y <= 650:
        print(f"Pass 270: '{txt}' at [{int(min_x)}, {int(min_y)}, {int(max_x-min_x)}, {int(max_y-min_y)}] conf={r[2]:.2f}")

# Also test 0 deg upright
res0, _ = ocr(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR))
print(f"\nTotal detected in 0 deg: {len(res0 or [])}")
for r in res0 or []:
    poly = r[0]
    txt = r[1]
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    if 1600 <= min_x <= 1750 and 400 <= min_y <= 650:
        print(f"Pass 0: '{txt}' at [{int(min_x)}, {int(min_y)}, {int(max_x-min_x)}, {int(max_y-min_y)}] conf={r[2]:.2f}")
