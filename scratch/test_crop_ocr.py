import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np
from ocr_engine import OCREngine

doc = pymupdf.open("Mam's_PID.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

# Exact region of balloon 22 (BV 180019)
# Box was [1667, 435, 48, 48] -> crop [410:490, 1630:1720]
crop_bv19 = gray[410:490, 1630:1720]
cv2.imwrite("scratch/crop_bv19.png", crop_bv19)

# Exact region of balloon 29 (PDV 180001)
crop_pdv = gray[500:570, 1630:1720]
cv2.imwrite("scratch/crop_pdv.png", crop_pdv)

# Exact region of balloon 28 (DV 180001)
crop_dv = gray[560:630, 1630:1720]
cv2.imwrite("scratch/crop_dv.png", crop_dv)

# Exact region of balloon 45 (BV 180014 / 180015)
crop_bv14 = gray[530:600, 2270:2350]
cv2.imwrite("scratch/crop_bv14.png", crop_bv14)

print("Saved 4 crops around the exact locations.")

ocr = OCREngine()
for name, c in [("BV 180019", crop_bv19), ("PDV 180001", crop_pdv), ("DV 180001", crop_dv), ("BV 180014", crop_bv14)]:
    print(f"\nTesting {name} (shape: {c.shape}):")
    c_bgr = cv2.cvtColor(c, cv2.COLOR_GRAY2BGR)
    for ang, rot in [(0, None), (90, cv2.ROTATE_90_COUNTERCLOCKWISE), (270, cv2.ROTATE_90_CLOCKWISE), (180, cv2.ROTATE_180)]:
        inp = c_bgr if rot is None else cv2.rotate(c_bgr, rot)
        res = ocr._predict_ocr(inp)
        d = ocr._format_ocr_result(res, ang, c.shape[1], c.shape[0])
        print(f"  Angle {ang:3d}: {[x['text'] for x in d]}")
