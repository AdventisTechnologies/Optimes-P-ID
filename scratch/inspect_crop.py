import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np
import json

doc = pymupdf.open("Mam's_PID.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

# Crop region around x: 1600..1750, y: 400..650
crop = gray[400:650, 1600:1750]
cv2.imwrite("scratch/valve_region_crop.png", crop)
print(f"Saved crop of shape {crop.shape}")

# Let's inspect all raw OCR detections from ocr_engine on this crop or the full page in this region
from ocr_engine import OCREngine
ocr = OCREngine()
crop_bgr = cv2.cvtColor(crop, cv2.COLOR_GRAY2BGR)

for angle, rot in [(0, None), (90, cv2.ROTATE_90_COUNTERCLOCKWISE), (270, cv2.ROTATE_90_CLOCKWISE), (180, cv2.ROTATE_180)]:
    inp = crop_bgr if rot is None else cv2.rotate(crop_bgr, rot)
    res = ocr._predict_ocr(inp)
    d = ocr._format_ocr_result(res, angle, crop.shape[1], crop.shape[0])
    print(f"Angle {angle:3d}: {len(d)} detections on crop:")
    for item in d:
        print(f"   - '{item['text']}' (conf: {item['confidence']:.2f}) box={item['bbox']}")
