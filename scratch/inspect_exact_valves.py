import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np
from ocr_engine import OCREngine

doc = pymupdf.open("Mam's_PID.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

# Let's crop the three valves from gray image
# In the drawing, x is around 1640..1720, y is around 420..630
valves = gray[410:640, 1640:1730]
cv2.imwrite("scratch/valves_exact.png", valves)
print(f"Valves exact crop shape: {valves.shape}")

# Let's rotate it 90 CW (orientation 270)
valves_rot270 = cv2.rotate(valves, cv2.ROTATE_90_CLOCKWISE)
cv2.imwrite("scratch/valves_rot270.png", valves_rot270)

# Let's rotate it 90 CCW (orientation 90)
valves_rot90 = cv2.rotate(valves, cv2.ROTATE_90_COUNTERCLOCKWISE)
cv2.imwrite("scratch/valves_rot90.png", valves_rot90)

ocr = OCREngine()
print("\n--- RapidOCR on valves_rot270 (90 deg Clockwise) ---")
res270 = ocr._predict_ocr(cv2.cvtColor(valves_rot270, cv2.COLOR_GRAY2BGR))
for r in res270:
    print(" ", r[1], f"conf={r[2]:.2f}", "box=", r[0])

print("\n--- RapidOCR on valves_rot90 (90 deg Counter-Clockwise) ---")
res90 = ocr._predict_ocr(cv2.cvtColor(valves_rot90, cv2.COLOR_GRAY2BGR))
for r in res90:
    print(" ", r[1], f"conf={r[2]:.2f}", "box=", r[0])

print("\n--- RapidOCR on valves upright 0 deg ---")
res0 = ocr._predict_ocr(cv2.cvtColor(valves, cv2.COLOR_GRAY2BGR))
for r in res0:
    print(" ", r[1], f"conf={r[2]:.2f}", "box=", r[0])
