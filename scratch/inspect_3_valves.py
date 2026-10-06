import cv2, pymupdf, numpy as np
from rapidocr_onnxruntime import RapidOCR

doc = pymupdf.open("Mam's_PID.pdf")
pix = doc[0].get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

ocr = RapidOCR(det_limit_side_len=2400)
ocr.text_det.postprocess_op.box_thresh = 0.25
ocr.text_det.postprocess_op.thresh = 0.15

# Let's crop 3 specific regions:
# Valve 1: y: 430..500, x: 1640..1720
# Valve 2: y: 500..570, x: 1640..1720
# Valve 3: y: 570..640, x: 1640..1720

v1 = cv2.rotate(gray[430:500, 1640:1720], cv2.ROTATE_90_CLOCKWISE)
v2 = cv2.rotate(gray[500:570, 1640:1720], cv2.ROTATE_90_CLOCKWISE)
v3 = cv2.rotate(gray[570:640, 1640:1720], cv2.ROTATE_90_CLOCKWISE)

cv2.imwrite("scratch/v1_rot.png", v1)
cv2.imwrite("scratch/v2_rot.png", v2)
cv2.imwrite("scratch/v3_rot.png", v3)

for name, v in [("Valve 1 (BV 180018/19)", v1), ("Valve 2 (PDV 180001)", v2), ("Valve 3 (DV 180001)", v3)]:
    print(f"\n--- {name} ---")
    res, _ = ocr(cv2.cvtColor(v, cv2.COLOR_GRAY2BGR))
    for r in res or []:
        print(" ", r[1], f"conf={r[2]:.2f}", "box=", r[0])
