import sys, os
sys.path.insert(0, os.path.abspath('.'))
import cv2, pymupdf, numpy as np
from rapidocr_onnxruntime import RapidOCR

doc = pymupdf.open("Mam's_PID.pdf")
pix = doc[0].get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

ocr = RapidOCR(det_limit_side_len=2400)
h, w = gray.shape[:2]

for rot_name, rot_code in [("rot270", cv2.ROTATE_90_CLOCKWISE), ("rot90", cv2.ROTATE_90_COUNTERCLOCKWISE), ("upright", None)]:
    rot_img = gray if rot_code is None else cv2.rotate(gray, rot_code)
    res, _ = ocr(cv2.cvtColor(rot_img, cv2.COLOR_GRAY2BGR))
    for r in res or []:
        txt = r[1]
        if any(k in txt for k in ["180014", "18004", "18014"]):
            poly = r[0]
            if rot_name == "rot270":
                xs = [p[1] for p in poly]
                ys = [h - 1 - p[0] for p in poly]
            elif rot_name == "rot90":
                xs = [w - 1 - p[1] for p in poly]
                ys = [p[0] for p in poly]
            else:
                xs = [p[0] for p in poly]
                ys = [p[1] for p in poly]
            bx = [int(min(xs)), int(min(ys)), int(max(xs)-min(xs)), int(max(ys)-min(ys))]
            print(f"[{rot_name}] found '{txt}' at {bx} conf={r[2]:.2f}")
            # Also find what else was detected within 60px of this box:
            print("  Nearby tokens in same pass:")
            for r2 in res or []:
                if rot_name == "rot270":
                    x2 = [p[1] for p in r2[0]]
                    y2 = [h - 1 - p[0] for p in r2[0]]
                elif rot_name == "rot90":
                    x2 = [w - 1 - p[1] for p in r2[0]]
                    y2 = [p[0] for p in r2[0]]
                else:
                    x2 = [p[0] for p in r2[0]]
                    y2 = [p[1] for p in r2[0]]
                b2 = [int(min(x2)), int(min(y2)), int(max(x2)-min(x2)), int(max(y2)-min(y2))]
                if abs(b2[0] - bx[0]) < 60 and abs(b2[1] - bx[1]) < 60 and r2[1] != txt:
                    print(f"    '{r2[1]}' at {b2} conf={r2[2]:.2f}")
