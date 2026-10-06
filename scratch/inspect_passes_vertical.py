import cv2
import numpy as np
from ocr_engine import RapidEngine
import pdf2image

# Render page 1
images = pdf2image.convert_from_path("data/Mam's_PID.pdf", first_page=1, last_page=1)
img = np.array(images[0])
gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

engine = RapidEngine()

# Test pass 270
h, w = gray.shape[:2]
rot_270 = cv2.rotate(gray, cv2.ROTATE_90_COUNTERCLOCKWISE)
res_270 = engine.detect_and_recognize(rot_270)

print(f"Total detections in pass 270: {len(res_270)}")
for d in res_270:
    # Convert box from 270 back to master: (x_rot, y_rot) in rot_270 where rot_270 was ROTATE_90_COUNTERCLOCKWISE
    # In ocr_engine.py:
    # x_orig = rot_y
    # y_orig = orig_h - (rot_x + rot_w)
    rx, ry, rw, rh = d["bbox"]
    ox = ry
    oy = h - (rx + rw)
    ow = rh
    oh = rw
    txt = d["text"].strip()
    if 1600 <= ox <= 1750 and 380 <= oy <= 650:
        print(f"Pass 270: '{txt}' at orig box: [{ox}, {oy}, {ow}, {oh}] conf={d['confidence']:.2f}")

# Also test pass 90 (90 CW)
rot_90 = cv2.rotate(gray, cv2.ROTATE_90_CLOCKWISE)
res_90 = engine.detect_and_recognize(rot_90)
print(f"\nTotal detections in pass 90: {len(res_90)}")
for d in res_90:
    rx, ry, rw, rh = d["bbox"]
    ox = w - (ry + rh)
    oy = rx
    ow = rh
    oh = rw
    txt = d["text"].strip()
    if 1600 <= ox <= 1750 and 380 <= oy <= 650:
        print(f"Pass 90: '{txt}' at orig box: [{ox}, {oy}, {ow}, {oh}] conf={d['confidence']:.2f}")
