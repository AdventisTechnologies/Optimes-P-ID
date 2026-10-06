import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np
from ocr_engine import OCREngine
from deduplication import DeduplicationEngine

doc = pymupdf.open("samples/P24006PEDGP91507B01.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

ocr = OCREngine()
raw_dets = ocr.run_multi_pass_ocr(gray_master=gray, run_90_pass=False)

print("=== ALL RAW DETS AROUND Y=2250..2700, X=1500..4000 ===")
for d in raw_dets:
    b = d["bbox"]
    if 1500 <= b[0] <= 4000 and 2250 <= b[1] <= 2700:
        print(f"Text: {repr(d['text']):45s} | Bbox: {b} | Source: {d.get('source')} | Orient: {d.get('orientation')}")

dedup = DeduplicationEngine()
stitched = dedup.stitch_horizontal_text(raw_dets)
print("\n=== ALL STITCHED DETS AROUND Y=2250..2700, X=1500..4000 ===")
for d in stitched:
    b = d["bbox"]
    if 1500 <= b[0] <= 4000 and 2250 <= b[1] <= 2700:
        print(f"Text: {repr(d['text']):45s} | Bbox: {b} | Stitched: {d.get('is_stitched')}")
