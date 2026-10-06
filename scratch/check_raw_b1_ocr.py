import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np
from ocr_engine import OCREngine

doc = pymupdf.open("Mam's_PID.pdf")
pix = doc[0].get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

# Read the saved branch 1 from disk if it exists
b1 = cv2.imread("output_branch_1_text.png", cv2.IMREAD_GRAYSCALE)
if b1 is None:
    print("output_branch_1_text.png not found")
else:
    print(f"Branch 1 shape: {b1.shape}")

ocr = OCREngine()
dets_b1 = ocr.run_multi_pass_ocr(text_layer=b1, gray_master=gray, run_90_pass=True, pdf_file="Mam's_PID.pdf", page_num=0)

print(f"Total detections from run_multi_pass_ocr: {len(dets_b1)}")
bvs = [d for d in dets_b1 if any(k in d["text"].upper() for k in ["BV", "180018", "180014", "180001", "PDV", "DV"])]
print(f"Matching valve/loop tokens in raw OCR: {len(bvs)}")
for b in bvs:
    print(f" - '{b['text']}' at {b['bbox']} conf={b['confidence']:.2f} src={b.get('source')}")
