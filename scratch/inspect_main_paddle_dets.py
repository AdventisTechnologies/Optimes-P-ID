import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np


from ocr_engine import OCREngine


doc = pymupdf.open("samples/P24006PEDGP91507B01.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray_img = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

ocr_engine = OCREngine()
# In main.py:
# branches["text"] is generated from branch_binary_tailed!
from branch_binary_tailed import extract_branches
branches = extract_branches(gray_img)

# Now run run_multi_pass_ocr with clean_gray_img and branches["text"]
paddle_detections = ocr_engine.run_multi_pass_ocr(
    gray_img=gray_img,
    text_layer=branches["text"],
    gray_master=gray_img,
    run_90_pass=True,
    pdf_file="samples/P24006PEDGP91507B01.pdf",
    page_num=0
)

print(f"Total paddle_detections: {len(paddle_detections)}")
for d in paddle_detections:
    t = d["text"]
    if "50-CHWR-4033" in t:
        print("FOUND IN paddle_detections:")
        print("Text:", t)
        print("Bbox:", d["bbox"])
        print("Source:", d.get("source"))
        print("Orientation:", d.get("orientation"))
