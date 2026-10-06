import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np, time
from ocr_engine import OCREngine
from deduplication import DeduplicationEngine
from yolo_detector import YOLOAnnotationDetector

print("Starting end-to-end test of multi-angle OCR + YOLO text preservation...")

doc = pymupdf.open("Mam's_PID.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
gray_bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

# Run OCR on multiple angles
ocr = OCREngine()
t0 = time.time()

dets = []
# Vector text
vec = ocr.extract_pdf_vector_text("Mam's_PID.pdf", gray.shape[1], gray.shape[0], page_num=0)
dets.extend(vec)

# 0, 90, 270, 180 on gray
for angle, rot in [(0, None), (90, cv2.ROTATE_90_COUNTERCLOCKWISE), (270, cv2.ROTATE_90_CLOCKWISE), (180, cv2.ROTATE_180)]:
    inp = gray_bgr if rot is None else cv2.rotate(gray_bgr, rot)
    res = ocr._predict_ocr(inp)
    d = ocr._format_ocr_result(res, angle, gray.shape[1], gray.shape[0], source_tag=f"ocr_{angle}")
    dets.extend(d)

print(f"Total raw OCR detections: {len(dets)} in {time.time()-t0:.2f}s")

# Run YOLO
yolo = YOLOAnnotationDetector()
yolo_dets = yolo.detect_annotations(original_img=gray)
print(f"Total raw YOLO detections: {len(yolo_dets)}")

# Run modified deduplication
dedup = DeduplicationEngine()
combined = dets + yolo_dets

# Test deduplication with cross-modality protection
enriched = []
for det in combined:
    d = det.copy()
    txt = d.get("text", "").strip()
    is_yolo = (d.get("category") in ["VALVE", "EQUIPMENT", "INSTRUMENT", "COMPONENT"] or 
               d.get("type") == "OBJECT" or 
               "yolo" in str(d.get("source", "")).lower() or
               d.get("is_object", False))
    if not is_yolo and not any(c.isalnum() for c in txt):
        continue
    enriched.append(d)

sorted_cands = sorted(enriched, key=dedup._dimension_quality_score, reverse=True)
final_unique = []
for cand in sorted_cands:
    c_yolo = (cand.get("category") in ["VALVE", "EQUIPMENT", "INSTRUMENT", "COMPONENT"] or 
              cand.get("type") == "OBJECT" or 
              "yolo" in str(cand.get("source", "")).lower() or
              cand.get("is_object", False))
    collision = False
    for acc in final_unique:
        a_yolo = (acc.get("category") in ["VALVE", "EQUIPMENT", "INSTRUMENT", "COMPONENT"] or 
                  acc.get("type") == "OBJECT" or 
                  "yolo" in str(acc.get("source", "")).lower() or
                  acc.get("is_object", False))
        if c_yolo != a_yolo:
            continue
        if dedup.are_boxes_colliding(cand, acc):
            collision = True
            break
    if not collision:
        final_unique.append(cand)

print(f"Final deduplicated characteristics: {len(final_unique)}")
yolo_kept = [x for x in final_unique if x.get("is_object") or x.get("category") in ["VALVE", "EQUIPMENT", "INSTRUMENT"]]
ocr_kept = [x for x in final_unique if not (x.get("is_object") or x.get("category") in ["VALVE", "EQUIPMENT", "INSTRUMENT"])]
print(f" -> YOLO items kept: {len(yolo_kept)}")
print(f" -> OCR text items kept: {len(ocr_kept)}")

# Check specific key callouts requested by user:
targets = ["OVERFLOW", "UPVC", "180018", "180003", "180076", "180019", "PDV", "NRV", "BV"]
print("\nChecking user target callouts in final list:")
for tgt in targets:
    matches = [x for x in final_unique if tgt in str(x.get("text", "")).upper()]
    print(f" Target '{tgt}': {len(matches)} found! Examples: {[m['text'] for m in matches[:3]]}")
