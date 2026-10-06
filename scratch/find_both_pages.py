import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np

doc = pymupdf.open("Mam's_PID.pdf")
print("Total pages in Mam's_PID.pdf:", len(doc))

from ocr_engine import OCREngine
ocr = OCREngine()

for pno in range(len(doc)):
    page = doc[pno]
    pix = page.get_pixmap(dpi=300)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
    gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    gray_bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    # Search in 90 CCW and 270 CCW
    for ang, rot in [(90, cv2.ROTATE_90_COUNTERCLOCKWISE), (270, cv2.ROTATE_90_CLOCKWISE)]:
        inp = cv2.rotate(gray_bgr, rot)
        res = ocr._predict_ocr(inp)
        d = ocr._format_ocr_result(res, ang, gray.shape[1], gray.shape[0])
        for x in d:
            t = x['text'].upper()
            if any(k in t for k in ['PDV', '180019', '18019', '180014', '18004', '180001', '180018']):
                print(f"Page {pno+1} Ang {ang:3d}: '{x['text']}' at {x['bbox']}")
