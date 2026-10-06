import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np
from ocr_engine import OCREngine

doc = pymupdf.open("Mam's_PID.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

ocr = OCREngine()
raw_dets = ocr.run_multi_pass_ocr(gray, gray_master=gray, pdf_file="Mam's_PID.pdf", page_num=0)

print(f"Total raw_dets from detect_all: {len(raw_dets)}")
for d in raw_dets:
    txt = d["text"].strip()
    if any(k in txt for k in ["BV", "PDV", "DV", "NRV", "1800", "1801", "0000", "Ad", "18004"]):
        print(f"Text: '{txt}' | Box: {d['bbox']} | Conf: {d['confidence']:.2f} | Src: {d.get('source')} | Orient: {d.get('orientation', 0)}")
