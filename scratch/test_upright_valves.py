import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np
from ocr_engine import OCREngine

doc = pymupdf.open("Mam's_PID.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

# Crop the 3 valves area on page 1: x: 1620..1740, y: 400..650
three_valves = gray[400:650, 1620:1740]
# Rotate 90 CW so text is horizontal upright
upright_valves = cv2.rotate(three_valves, cv2.ROTATE_90_CLOCKWISE)
cv2.imwrite("scratch/upright_valves.png", upright_valves)

ocr = OCREngine()
valves_bgr = cv2.cvtColor(upright_valves, cv2.COLOR_GRAY2BGR)

# Run raw RapidOCR
raw_res = ocr._predict_ocr(valves_bgr)
print(f"RapidOCR detected {len(raw_res)} boxes on upright crop:")
for r in raw_res:
    pts = r[0]
    txt = r[1]
    conf = float(r[2]) if len(r) > 2 else 1.0
    print(f"  Text: '{txt}' (conf: {conf:.2f}), box: {pts}")

# Let's also test on individual crops of BV 180019, PDV 180001, DV 180001
# Crop 1: BV 180019
# In three_valves (height 250, width 120):
# Top valve BV 180019 is at y: 20..90, x: 20..100
bv19_upright = cv2.rotate(three_valves[20:100, 20:100], cv2.ROTATE_90_CLOCKWISE)
cv2.imwrite("scratch/bv19_upright.png", bv19_upright)
res_bv19 = ocr._predict_ocr(cv2.cvtColor(bv19_upright, cv2.COLOR_GRAY2BGR))
print("\nBV 180019 individual crop:")
for r in res_bv19:
    print(" ", r)

# Crop 2: PDV 180001
pdv_upright = cv2.rotate(three_valves[95:175, 20:100], cv2.ROTATE_90_CLOCKWISE)
cv2.imwrite("scratch/pdv_upright.png", pdv_upright)
res_pdv = ocr._predict_ocr(cv2.cvtColor(pdv_upright, cv2.COLOR_GRAY2BGR))
print("\nPDV 180001 individual crop:")
for r in res_pdv:
    print(" ", r)

# Crop 3: DV 180001
dv_upright = cv2.rotate(three_valves[170:245, 20:100], cv2.ROTATE_90_CLOCKWISE)
cv2.imwrite("scratch/dv_upright.png", dv_upright)
res_dv = ocr._predict_ocr(cv2.cvtColor(dv_upright, cv2.COLOR_GRAY2BGR))
print("\nDV 180001 individual crop:")
for r in res_dv:
    print(" ", r)
