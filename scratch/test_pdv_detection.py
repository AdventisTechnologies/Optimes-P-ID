import sys, os
sys.path.insert(0, os.path.abspath('.'))
import cv2, pymupdf, numpy as np
from rapidocr_onnxruntime import RapidOCR

doc = pymupdf.open("Mam's_PID.pdf")
pix = doc[0].get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

ocr = RapidOCR(det_limit_side_len=2800)
ocr.text_det.postprocess_op.box_thresh = 0.25
ocr.text_det.postprocess_op.thresh = 0.15
ocr.text_det.postprocess_op.max_candidates = 3000

# Test on rot270 (90 CW)
rot270 = cv2.rotate(gray, cv2.ROTATE_90_CLOCKWISE)
res270, _ = ocr(cv2.cvtColor(rot270, cv2.COLOR_GRAY2BGR))
h, w = gray.shape[:2]

print("Detections in 1620..1720, y: 400..650 in rot270:")
for r in res270 or []:
    poly = r[0]
    txt = r[1]
    xs = [p[1] for p in poly]
    ys = [h - 1 - p[0] for p in poly]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    if 1620 <= min_x <= 1730 and 400 <= min_y <= 650:
        print(f"  '{txt}' conf={r[2]:.2f} box=[{int(min_x)}, {int(min_y)}, {int(max_x-min_x)}, {int(max_y-min_y)}]")

# Also test on rot90 (90 CCW)
rot90 = cv2.rotate(gray, cv2.ROTATE_90_COUNTERCLOCKWISE)
res90, _ = ocr(cv2.cvtColor(rot90, cv2.COLOR_GRAY2BGR))
print("\nDetections in 1620..1720, y: 400..650 in rot90:")
for r in res90 or []:
    poly = r[0]
    txt = r[1]
    xs = [w - 1 - p[1] for p in poly]
    ys = [p[0] for p in poly]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    if 1620 <= min_x <= 1730 and 400 <= min_y <= 650:
        print(f"  '{txt}' conf={r[2]:.2f} box=[{int(min_x)}, {int(min_y)}, {int(max_x-min_x)}, {int(max_y-min_y)}]")
