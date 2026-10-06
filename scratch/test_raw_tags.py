import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np, re, math
from ocr_engine import OCREngine
from deduplication import DeduplicationEngine

doc = pymupdf.open("Mam's_PID.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

ocr = OCREngine()
paddle_dets = ocr.run_multi_pass_ocr(
    text_layer=gray,
    gray_master=gray,
    run_90_pass=True,
    pdf_file="Mam's_PID.pdf",
    page_num=0
)
print(f"Paddle/Rapid OCR raw detections: {len(paddle_dets)}")

# Check if BV is in raw detections
bv_dets = [d for d in paddle_dets if d.get('text', '').strip() in ['BV', 'PDV', 'DV', 'NRV']]
print(f"Found {len(bv_dets)} raw tag prefix detections:")
for b in bv_dets[:10]:
    print(" ", b['text'], b['bbox'], b['source'])

# Check numbers
num_dets = [d for d in paddle_dets if re.match(r'^\d{5,6}$', d.get('text', '').strip())]
print(f"Found {len(num_dets)} 5-6 digit tag numbers:")
for n in num_dets[:10]:
    print(" ", n['text'], n['bbox'], n['source'])
