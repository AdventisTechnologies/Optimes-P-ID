import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np
from ocr_engine import OCREngine

doc = pymupdf.open("samples/P24006PEDGP91507B01.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

ocr = OCREngine()
raw_dets = ocr.run_multi_pass_ocr(gray_master=gray, run_90_pass=False)

print(f"Total raw detections: {len(raw_dets)}")
for d in raw_dets:
    t = d["text"]
    if any(k in t for k in ["17007", "17008", "4005", "CHWR", "13014", "12003", "13016", "4004"]):
        print(f"Text: {repr(t)} | Bbox: {d['bbox']} | Source: {d.get('source')} | Orient: {d.get('orientation')}")
