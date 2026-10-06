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

# Test deduplication WITHOUT stitch_horizontal_text
dedup = DeduplicationEngine()
dedup.stitch_horizontal_text = lambda x: x

final = dedup.deduplicate(raw_dets)
print(f"Total final without stitch: {len(final)}")

print("\n=== CHECKING SEPARATE PIPELINE TAGS ===")
header_tags = [d for d in final if any(k in d["text"] for k in ["50-CHWR", "150-LEV", "100-VA", "17008", "13014", "NRV-049", "5036", "3NIT"])]
for d in header_tags:
    print(f"  Text: {repr(d['text']):40s} | Bbox: {d['bbox']}")
