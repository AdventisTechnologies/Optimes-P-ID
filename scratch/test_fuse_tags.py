import sys, os
sys.path.insert(0, os.path.abspath("."))
import re

# Simulate detections from the crop:
dets = [
    {"text": "BV", "confidence": 1.0, "bbox": [1668, 435, 16, 20], "center": (1676, 445)},
    {"text": "180019", "confidence": 1.0, "bbox": [1684, 435, 18, 48], "center": (1693, 459)},
    {"text": "18019", "confidence": 0.67, "bbox": [1667, 435, 48, 48], "center": (1691, 459)}, # garbled blob
    {"text": "PDV", "confidence": 0.95, "bbox": [1650, 520, 18, 25], "center": (1659, 532)},
    {"text": "180001", "confidence": 1.0, "bbox": [1668, 520, 18, 45], "center": (1677, 542)},
    {"text": "DV", "confidence": 0.95, "bbox": [1650, 590, 18, 20], "center": (1659, 600)},
    {"text": "180001", "confidence": 1.0, "bbox": [1668, 590, 18, 45], "center": (1677, 612)},
]

VALVE_PREFIXES = {"BV", "PDV", "DV", "NRV", "CV", "MOV", "PSV", "PRV", "SV", "TV", "PV", "LV", "FV", "AV", "HV"}

def fuse_pid_tags(detections):
    used = [False] * len(detections)
    fused = []

    for i, d1 in enumerate(detections):
        if used[i]:
            continue
        t1 = d1["text"].strip().upper()
        b1 = d1["bbox"]

        if t1 in VALVE_PREFIXES:
            best_j = None
            min_dist = float('inf')

            for j, d2 in enumerate(detections):
                if i == j or used[j]:
                    continue
                t2 = d2["text"].strip()
                b2 = d2["bbox"]

                # Must be a numeric tag (4 to 6 digits)
                if not re.match(r'^\d{4,6}[A-Z]?$', t2):
                    continue

                # Check spatial adjacency:
                # 1. Side-by-side columns (gap_x <= 35, overlapping in y)
                gap_x = max(0, max(b1[0], b2[0]) - min(b1[0] + b1[2], b2[0] + b2[2]))
                overlap_y = max(0, min(b1[1] + b1[3], b2[1] + b2[3]) - max(b1[1], b2[1]))

                # 2. Stacked lines (gap_y <= 35, overlapping in x)
                gap_y = max(0, max(b1[1], b2[1]) - min(b1[1] + b1[3], b2[1] + b2[3]))
                overlap_x = max(0, min(b1[0] + b1[2], b2[0] + b2[2]) - max(b1[0], b2[0]))

                is_side_by_side = (gap_x <= 35 and overlap_y >= 5)
                is_stacked = (gap_y <= 35 and overlap_x >= 5)

                if is_side_by_side or is_stacked:
                    dist = math.hypot(d1["center"][0] - d2["center"][0], d1["center"][1] - d2["center"][1])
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
                fused.append({
                    "text": combined_tag,
                    "cleaned_text": combined_tag,
                    "confidence": max(d1["confidence"], d2["confidence"]),
                    "bbox": [min_x, min_y, w, h],
                    "center": (min_x + w / 2.0, min_y + h / 2.0),
                    "is_fused": True,
                    "category": "VALVE",
                    "characteristic_type": "VALVE"
                })
                used[i] = True
                used[best_j] = True
                continue

        fused.append(d1)
        used[i] = True

    return fused

import math
res = fuse_pid_tags(dets)
print(f"Fused result ({len(res)} items):")
for r in res:
    print(" -", r["text"], r["bbox"], "fused=" + str(r.get("is_fused", False)))
