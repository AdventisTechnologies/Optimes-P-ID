import sys, os
sys.path.insert(0, os.path.abspath("."))
import cv2, pymupdf, numpy as np, re, math
from ocr_engine import OCREngine

doc = pymupdf.open("Mam's_PID.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
gray_bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

ocr = OCREngine()
# Get all raw detections from 0, 90, 270, 180 on gray
all_dets = []
for ang, rot in [(0, None), (90, cv2.ROTATE_90_COUNTERCLOCKWISE), (270, cv2.ROTATE_90_CLOCKWISE), (180, cv2.ROTATE_180)]:
    inp = gray_bgr if rot is None else cv2.rotate(gray_bgr, rot)
    res = ocr._predict_ocr(inp)
    d = ocr._format_ocr_result(res, ang, gray.shape[1], gray.shape[0], source_tag=f"ang_{ang}")
    all_dets.extend(d)

print(f"Total raw detections: {len(all_dets)}")

VALVE_PREFIXES = {
    "BV", "PDV", "DV", "NRV", "CV", "MOV", "PSV", "PRV", "SOV", "GLV", "GAV",
    "BFV", "BAV", "DBV", "NV", "SV", "TV", "PV", "LV", "FV", "AV", "HV",
    "PIT", "TIT", "FIT", "LIT", "PT", "TT", "FT", "LT", "PI", "TI", "FI", "LI",
    "PG", "TG", "PSH", "PSL", "TSH", "LSH", "LSL", "RO", "PMP", "P", "TK", "T", "V", "HEX", "E"
}

def fuse_pid_tags(detections):
    # Sort detections so higher confidence comes first
    used = [False] * len(detections)
    result = []

    # First pass: look for prefix + numeric tag pairs
    for i, d1 in enumerate(detections):
        if used[i]:
            continue
        t1 = d1.get("text", "").strip().upper()
        b1 = d1["bbox"]

        if t1 in VALVE_PREFIXES:
            best_j = None
            min_dist = float('inf')

            for j, d2 in enumerate(detections):
                if i == j or used[j]:
                    continue
                t2 = d2.get("text", "").strip()
                b2 = d2["bbox"]

                # Numeric tag sequence: 4 to 6 digits (e.g. 180019, 180001, 180018, 180014)
                if not re.match(r'^\d{4,6}[A-Z]?$', t2):
                    continue

                # Ensure they don't heavily overlap each other (must be distinct tokens)
                inter_w = max(0, min(b1[0] + b1[2], b2[0] + b2[2]) - max(b1[0], b2[0]))
                inter_h = max(0, min(b1[1] + b1[3], b2[1] + b2[3]) - max(b1[1], b2[1]))
                inter_area = inter_w * inter_h
                min_area = min(b1[2] * b1[3], b2[2] * b2[3])
                if min_area > 0 and inter_area / min_area > 0.40:
                    continue  # Overlapping box, not separate adjacent token

                # Spatial adjacency checks:
                # 1. Side-by-side columns (horizontal gap <= 40px, vertical overlap >= 10px)
                gap_x = max(0, max(b1[0], b2[0]) - min(b1[0] + b1[2], b2[0] + b2[2]))
                overlap_y = max(0, min(b1[1] + b1[3], b2[1] + b2[3]) - max(b1[1], b2[1]))
                is_side_by_side = (gap_x <= 40 and overlap_y >= 8)

                # 2. Stacked rows (vertical gap <= 40px, horizontal overlap >= 8px)
                gap_y = max(0, max(b1[1], b2[1]) - min(b1[1] + b1[3], b2[1] + b2[3]))
                overlap_x = max(0, min(b1[0] + b1[2], b2[0] + b2[2]) - max(b1[0], b2[0]))
                is_stacked = (gap_y <= 40 and overlap_x >= 8)

                # 3. Euclidean center distance threshold <= 75px
                c1, c2 = d1["center"], d2["center"]
                dist = math.hypot(c1[0] - c2[0], c1[1] - c2[1])

                if (is_side_by_side or is_stacked) and dist <= 75:
                    if dist < min_dist:
                        min_dist = dist
                        best_j = j

            if best_j is not None:
                d2 = detections[best_j]
                b2 = d2["bbox"]
                t2 = d2["text"].strip()

                min_x = min(b1[0], b2[0])
                min_y = min(b1[1], b2[1])
                max_x = max(b1[0] + b1[2], b2[0] + b2[2])
                max_y = max(b1[1] + b1[3], b2[1] + b2[3])
                w, h = max_x - min_x, max_y - min_y

                combined_tag = f"{t1} {t2}"
                result.append({
                    "text": combined_tag,
                    "cleaned_text": combined_tag,
                    "confidence": max(d1["confidence"], d2["confidence"]),
                    "bbox": [min_x, min_y, w, h],
                    "center": (min_x + w / 2.0, min_y + h / 2.0),
                    "is_fused": True,
                    "category": "VALVE" if any(v in t1 for v in ["V", "VALVE"]) else "INSTRUMENT",
                    "characteristic_type": "VALVE" if any(v in t1 for v in ["V", "VALVE"]) else "INSTRUMENT",
                    "source": "fused_pid_tag"
                })
                used[i] = True
                used[best_j] = True
                continue

        result.append(d1)
        used[i] = True

    return result

fused = fuse_pid_tags(all_dets)
fused_tags = [x for x in fused if x.get("is_fused")]
print(f"\nTotal Fused P&ID Tags: {len(fused_tags)}")
for ft in fused_tags:
    print(f"   [FUSED] '{ft['text']}' (conf: {ft['confidence']:.2f}) at box={ft['bbox']}")
