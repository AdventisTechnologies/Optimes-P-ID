import math
import re
from typing import List, Dict, Any, Tuple, Optional
import numpy as np
from engineering_parser import EngineeringParser


class DeduplicationEngine:
    """
    Spatial Non-Maximum Suppression (NMS), GD&T Reconstruction, and Deduplication Engine.
    Combines PaddleOCR text detections and YOLO engineering annotations.
    
    Guarantees:
      1. Exactly ONE valid characteristic per physical location (Zero Duplicate Guarantee).
      2. Parent-Child & Enclosing Frame Fusion: Unifies GD&T frames and enclosed OCR tokens.
      3. Symbol-Prefix Fusion: Merges adjacent YOLO symbols (Ø, R, ◇, ⟂) with numeric dimensions.
      4. ASME Y14.5 Feature Control Frame Compartment Fusion (Symbol + Tol + Datums -> Unified GD&T).
      5. Atomic Dimension Isolation: Keeps discrete dimensions separate.
    """

    def __init__(self, iou_threshold: float = 0.25, overlap_threshold: float = 0.40, proximity_ratio: float = 0.45):
        self.iou_threshold = iou_threshold
        self.overlap_threshold = overlap_threshold
        self.proximity_ratio = proximity_ratio

    @staticmethod
    def _box_area(bbox: List[int]) -> float:
        return float(max(1, bbox[2]) * max(1, bbox[3]))

    @staticmethod
    def _box_intersection(b1: List[int], b2: List[int]) -> float:
        x1 = max(b1[0], b2[0])
        y1 = max(b1[1], b2[1])
        x2 = min(b1[0] + b1[2], b2[0] + b2[2])
        y2 = min(b1[1] + b1[3], b2[1] + b2[3])
        if x2 <= x1 or y2 <= y1:
            return 0.0
        return float((x2 - x1) * (y2 - y1))

    @classmethod
    def calculate_iou(cls, b1: List[int], b2: List[int]) -> float:
        """Calculates Intersection over Union (IoU) between two [x, y, w, h] boxes."""
        inter = cls._box_intersection(b1, b2)
        if inter <= 0.0:
            return 0.0
        area1 = cls._box_area(b1)
        area2 = cls._box_area(b2)
        union = area1 + area2 - inter
        return inter / max(union, 1.0)

    @classmethod
    def calculate_max_overlap_ratio(cls, b1: List[int], b2: List[int]) -> float:
        """
        Calculates containment ratio: Inter / min(Area1, Area2).
        Detects if a fragmented sub-box is enclosed inside a larger master box.
        """
        inter = cls._box_intersection(b1, b2)
        if inter <= 0.0:
            return 0.0
        area1 = cls._box_area(b1)
        area2 = cls._box_area(b2)
        min_area = max(min(area1, area2), 1.0)
        return inter / min_area

    @classmethod
    def are_boxes_colliding(cls, d1: Dict[str, Any], d2: Dict[str, Any],
                            iou_thresh: float = 0.25, overlap_thresh: float = 0.40,
                            prox_ratio: float = 0.45) -> bool:
        """Determines if two detections represent the EXACT same physical callout location."""
        b1, b2 = d1["bbox"], d2["bbox"]

        # 1. IoU overlap check
        iou = cls.calculate_iou(b1, b2)
        if iou >= iou_thresh:
            return True

        # 2. Containment / inclusion check (one box inside another at same spot)
        overlap = cls.calculate_max_overlap_ratio(b1, b2)
        if overlap >= overlap_thresh:
            return True

        # 3. Center proximity check (for oriented detections of same text)
        c1, c2 = d1["center"], d2["center"]
        dist = math.hypot(c1[0] - c2[0], c1[1] - c2[1])
        diag1 = math.hypot(b1[2], b1[3])
        diag2 = math.hypot(b2[2], b2[3])
        min_diag = min(diag1, diag2)

        if dist < min_diag * prox_ratio and overlap > 0.15:
            return True

        return False

    @staticmethod
    def _dimension_quality_score(item: Dict[str, Any]) -> float:
        """
        Computes domain quality score for arbitration when two detections collide.
        Prioritizes complete engineering dimensions, symbols (Ø, ±, R, °, GD&T),
        and higher OCR confidence.
        """
        parsed = item.get("parsed", {})
        score = item.get("confidence", 0.5) * 10.0

        # High priority for valid engineering feature types
        dim_type = parsed.get("type", "UNKNOWN")
        if dim_type == "GDT":
            score += 40.0
        elif dim_type in ["DIAMETER", "RADIUS", "THREAD", "CHAMFER", "ANGLE", "SURFACE_FINISH"]:
            score += 30.0
        elif dim_type == "LINEAR" and parsed.get("nominal") is not None:
            score += 20.0
        elif dim_type == "NOTE":
            score += 15.0

        # Bonus for tolerance parameters
        if parsed.get("upper_tol") is not None:
            score += 10.0

        # Bonus if from YOLO annotation or fused
        if item.get("is_fused") or item.get("source") == "yolo_model":
            score += 5.0

        # Penalty for single isolated letters/punctuation
        text = item.get("text", "").strip()
        if len(text) <= 1 and not text.isdigit():
            score -= 15.0
        elif "?" in text:
            score -= 5.0

        return score

    @classmethod
    def fuse_enclosed_gdt_frames(cls, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Parent-Child Fusion: Merges YOLO / geometric GD&T bounding boxes with
        contained OCR text tokens inside the frame.
        Example: YOLO Frame box enclosing OCR tokens ['r', '00.13', 'A'] -> fused into '[ ⟂ | 0.13 | A ]'
        """
        if not detections:
            return []

        # Separate into potential frame containers and candidate tokens
        frames = []
        others = []

        for det in detections:
            text = det.get("text", "").strip()
            cls_name = det.get("class_name", "")
            is_frame = ("gdt" in cls_name.lower() or "frame" in cls_name.lower() or 
                        det.get("parsed", {}).get("type") == "GDT" or "Feature Control" in text)
            
            if is_frame and det["bbox"][2] >= 45:
                frames.append(det)
            else:
                others.append(det)

        if not frames:
            return detections

        used_others = [False] * len(others)
        fused_frames = []

        for frame in frames:
            fb = frame["bbox"]
            enclosed_tokens = []

            for idx, other in enumerate(others):
                if used_others[idx]:
                    continue
                ob = other["bbox"]

                # Check if other is substantially contained within frame
                inter = cls._box_intersection(fb, ob)
                other_area = cls._box_area(ob)
                containment = inter / max(other_area, 1.0)

                if containment >= 0.50:
                    enclosed_tokens.append((other, idx))

            if enclosed_tokens:
                # Sort enclosed tokens left-to-right
                enclosed_tokens.sort(key=lambda t: t[0]["bbox"][0])
                
                # Combine token text
                token_texts = [t[0]["text"].strip() for t in enclosed_tokens]
                combined_txt = " ".join(token_texts)
                
                # Determine leading symbol if frame has one
                frame_sym = frame.get("symbol", "⟂")
                if frame_sym in ["GDT_FRAME", "GDT_CELL"]:
                    frame_sym = "⟂"
                    
                combined_txt = re.sub(r'^[rlRL]\b', frame_sym, combined_txt)
                if not any(sym in combined_txt for sym in ["⟂", "⌖", "⫽", "∠", "⏥", "—", "○", "⌭", "⌓", "⌒", "◎", "⌯", "↗", "⌰"]):
                    combined_txt = f"{frame_sym} {combined_txt}"
                    
                parsed_gdt = EngineeringParser.parse_characteristic(combined_txt)
                if parsed_gdt["type"] != "GDT":
                    # Force GDT construction
                    parsed_gdt["type"] = "GDT"
                    parsed_gdt["cleaned_text"] = f"[ {combined_txt} ]"

                # Mark enclosed tokens as used
                for _, idx in enclosed_tokens:
                    used_others[idx] = True

                fused_item = frame.copy()
                fused_item["text"] = parsed_gdt["cleaned_text"]
                fused_item["parsed"] = parsed_gdt
                fused_item["is_fused"] = True
                fused_item["confidence"] = max(frame["confidence"], max(t[0]["confidence"] for t in enclosed_tokens))
                fused_frames.append(fused_item)
            else:
                fused_frames.append(frame)

        # Retain all unused non-frame tokens
        remaining_others = [others[i] for i in range(len(others)) if not used_others[i]]
        return fused_frames + remaining_others

    @classmethod
    def fuse_adjacent_symbols(cls, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Symbol-Prefix Fusion: Fuses adjacent standalone symbols (e.g. YOLO-detected 'Ø', 'R', 'C', '◇')
        with adjacent OCR numeric dimensions immediately following to the right.
        Example: [ 'Ø' at (100, 200, 20, 25) ] + [ '22.8 ±0.1' at (124, 200, 100, 25) ] -> 'Ø22.8 ±0.1'
        """
        if not detections:
            return []

        used = [False] * len(detections)
        result = []

        # Sort left-to-right
        sorted_indices = sorted(range(len(detections)), key=lambda i: (detections[i]["bbox"][1] // 40, detections[i]["bbox"][0]))

        for idx in range(len(sorted_indices)):
            i = sorted_indices[idx]
            if used[i]:
                continue

            current = detections[i].copy()
            b1 = current["bbox"]
            t1 = current["text"].strip()
            
            is_symbol_prefix = t1 in ["Ø", "R", "C", "◇", "±", "SR", "CR", "M"]

            if is_symbol_prefix:
                c1_right = b1[0] + b1[2]
                c1_y = b1[1] + b1[3] / 2.0

                # Look for adjacent numeric token to the right
                matched_j = None
                for jdx in range(idx + 1, len(sorted_indices)):
                    j = sorted_indices[jdx]
                    if used[j]:
                        continue
                    b2 = detections[j]["bbox"]
                    t2 = detections[j]["text"].strip()
                    gap_x = b2[0] - c1_right
                    diff_y = abs((b2[1] + b2[3] / 2.0) - c1_y)
                    avg_h = (b1[3] + b2[3]) / 2.0

                    if 0 <= gap_x <= 40 and diff_y <= avg_h * 0.5:
                        if any(c.isdigit() for c in t2):
                            matched_j = j
                            break

                if matched_j is not None:
                    b2 = detections[matched_j]["bbox"]
                    t2 = detections[matched_j]["text"].strip()

                    min_x = min(b1[0], b2[0])
                    min_y = min(b1[1], b2[1])
                    max_x = max(b1[0] + b1[2], b2[0] + b2[2])
                    max_y = max(b1[1] + b1[3], b2[1] + b2[3])
                    w = max_x - min_x
                    h = max_y - min_y

                    comb_text = f"{t1}{t2}" if t1 in ["Ø", "R", "C", "◇"] else f"{t1} {t2}"
                    parsed_comb = EngineeringParser.parse_characteristic(comb_text)

                    fused_item = {
                        "text": parsed_comb["cleaned_text"],
                        "confidence": max(current["confidence"], detections[matched_j]["confidence"]),
                        "bbox": [min_x, min_y, w, h],
                        "center": (min_x + w / 2.0, min_y + h / 2.0),
                        "x_min": float(min_x),
                        "y_min": float(min_y),
                        "x_max": float(max_x),
                        "y_max": float(max_y),
                        "width": float(w),
                        "height": float(h),
                        "parsed": parsed_comb,
                        "is_fused": True
                    }

                    result.append(fused_item)
                    used[i] = True
                    used[matched_j] = True
                    continue

            result.append(current)
            used[i] = True

        return result

    @classmethod
    def reconstruct_gdt_frames(cls, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Reconstructs fragmented GD&T Feature Control Frames where OCR separated
        the Characteristic Symbol, Tolerance Value, and Datum Reference into adjacent boxes.
        Example: ['r' (perpendicularity), '00.13' (tolerance), 'A' (datum)] -> '[ ⟂ | 0.13 | A ]'
        """
        if not detections:
            return []

        used = [False] * len(detections)
        result = []

        # Sort left-to-right, top-to-bottom
        sorted_indices = sorted(range(len(detections)), key=lambda i: (detections[i]["bbox"][1] // 30, detections[i]["bbox"][0]))

        for idx in range(len(sorted_indices)):
            i = sorted_indices[idx]
            if used[i]:
                continue

            current = detections[i].copy()
            b1 = current["bbox"]
            t1 = current["text"].strip()

            # Check if this box is a GD&T symbol or leading GD&T compartment
            is_gdt_start = t1.lower() in ["r", "l", "_|_", "⟂", "⌖", "⫽", "∠", "⏥", "◎", "sym"] or \
                           bool(re.match(r'^(?:0?0?\.\d{1,3}|Ø0?\.\d{1,3})$', t1))

            if is_gdt_start:
                matched_group = [current]
                group_indices = [i]
                current_right = b1[0] + b1[2]
                current_y = b1[1] + b1[3] / 2.0

                # Search for adjacent horizontal compartments to the right
                for jdx in range(idx + 1, len(sorted_indices)):
                    j = sorted_indices[jdx]
                    if used[j]:
                        continue

                    b2 = detections[j]["bbox"]
                    t2 = detections[j]["text"].strip()
                    gap_x = b2[0] - current_right
                    diff_y = abs((b2[1] + b2[3] / 2.0) - current_y)
                    avg_h = (b1[3] + b2[3]) / 2.0

                    # Adjacent horizontally (gap < 80px, vertical center within 0.6x line height)
                    if 0 <= gap_x <= 80 and diff_y <= avg_h * 0.6:
                        is_datum = bool(re.match(r'^[A-Z]$', t2))
                        is_tol = bool(re.match(r'^(?:0?0?\.\d{1,3}|Ø0?\.\d{1,3})$', t2))

                        if is_datum or is_tol:
                            matched_group.append(detections[j])
                            group_indices.append(j)
                            current_right = b2[0] + b2[2]

                if len(matched_group) >= 2:
                    comb_text = " ".join([m["text"] for m in matched_group])
                    comb_text = re.sub(r'^[rlRL]\b', '⟂', comb_text)
                    parsed_gdt = EngineeringParser.parse_characteristic(comb_text)

                    if parsed_gdt["type"] == "GDT":
                        all_x1 = [m["bbox"][0] for m in matched_group]
                        all_y1 = [m["bbox"][1] for m in matched_group]
                        all_x2 = [m["bbox"][0] + m["bbox"][2] for m in matched_group]
                        all_y2 = [m["bbox"][1] + m["bbox"][3] for m in matched_group]

                        min_x, min_y = min(all_x1), min(all_y1)
                        max_x, max_y = max(all_x2), max(all_y2)
                        w, h = max_x - min_x, max_y - min_y

                        fused_item = {
                            "text": parsed_gdt["cleaned_text"],
                            "confidence": max(m["confidence"] for m in matched_group),
                            "bbox": [min_x, min_y, w, h],
                            "center": (min_x + w / 2.0, min_y + h / 2.0),
                            "x_min": float(min_x),
                            "y_min": float(min_y),
                            "x_max": float(max_x),
                            "y_max": float(max_y),
                            "width": float(w),
                            "height": float(h),
                            "parsed": parsed_gdt,
                            "is_fused": True
                        }

                        result.append(fused_item)
                        for gi in group_indices:
                            used[gi] = True
                        continue

            result.append(current)
            used[i] = True

        return result

    def deduplicate(self, raw_detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Main unified deduplication & fusion pipeline:
        1. Fuses enclosed GD&T frames and inner OCR tokens (Parent-Child Fusion).
        2. Reconstructs horizontally fragmented GD&T control frames.
        3. Fuses adjacent YOLO prefix symbols (Ø, R, ◇) with numeric values.
        4. Parses all characteristics with EngineeringParser.
        5. Applies Spatial NMS & Collision Arbitration to eliminate multi-pass duplicates.
        6. Maintains Spatial Exclusion Register for zero duplicate guarantee.
        7. Keeps all separate, atomic dimension locations cleanly isolated.
        """
        if not raw_detections:
            return []

        # 1. Parent-child fusion for enclosed GD&T frames
        gdt_fused = self.fuse_enclosed_gdt_frames(raw_detections)

        # 2. Reconstruct multi-compartment horizontal GD&T frames
        gdt_reconstructed = self.reconstruct_gdt_frames(gdt_fused)

        # 3. Fuse adjacent prefix symbols
        symbol_fused = self.fuse_adjacent_symbols(gdt_reconstructed)

        # 4. Parse candidates with EngineeringParser
        enriched = []
        for det in symbol_fused:
            d = det.copy()
            txt = d["text"].strip()
            # Clean single punctuation artifacts
            if len(txt) == 1 and txt in "-_.,;:~'`^":
                continue
            if "parsed" not in d or not d["parsed"]:
                d["parsed"] = EngineeringParser.parse_characteristic(txt)
            enriched.append(d)

        # 5. Sort candidates by domain quality score descending
        sorted_candidates = sorted(enriched, key=self._dimension_quality_score, reverse=True)

        # 6. Spatial Exclusion Register for zero-duplicate guarantee
        final_unique: List[Dict[str, Any]] = []

        for candidate in sorted_candidates:
            collision = False
            for accepted in final_unique:
                if self.are_boxes_colliding(
                    candidate, accepted,
                    iou_thresh=self.iou_threshold,
                    overlap_thresh=self.overlap_threshold,
                    prox_ratio=self.proximity_ratio
                ):
                    collision = True
                    break

            if not collision:
                final_unique.append(candidate)

        # 7. Sort final items into natural reading flow (Top-to-Bottom, Left-to-Right)
        final_unique.sort(key=lambda item: (item["bbox"][1] // 60, item["bbox"][0]))

        return final_unique


# Module self-test
if __name__ == "__main__":
    print("Testing DeduplicationEngine with YOLO & OCR Fusion...")
    engine = DeduplicationEngine()
    test_dets = [
        # PaddleOCR detections
        {"text": "r", "confidence": 0.99, "bbox": [2413, 1039, 25, 27], "center": (2425, 1052), "source": "paddleocr"},
        {"text": "00.13", "confidence": 0.99, "bbox": [2470, 1026, 126, 48], "center": (2533, 1050), "source": "paddleocr"},
        {"text": "A", "confidence": 0.99, "bbox": [2662, 1031, 36, 38], "center": (2680, 1050), "source": "paddleocr"},
        {"text": "22.8 ±0.05", "confidence": 0.98, "bbox": [120, 200, 130, 40], "center": (185, 220), "source": "paddleocr"},
        # YOLO detections
        {"text": "Ø", "confidence": 0.95, "bbox": [95, 200, 22, 40], "center": (106, 220), "source": "yolo_model", "class_name": "diameter_symbol"},
        {"text": "[ ⟂ Feature Control ]", "confidence": 0.96, "bbox": [2400, 1015, 310, 75], "center": (2555, 1052), "source": "yolo_model", "class_name": "gdt_frame"},
        {"text": "50.0", "confidence": 0.95, "bbox": [500, 600, 90, 40], "center": (545, 620), "source": "paddleocr"},
    ]
    results = engine.deduplicate(test_dets)
    print(f"Deduplicated from {len(test_dets)} down to {len(results)} unique callouts:")
    for idx, r in enumerate(results, 1):
        print(f" [{idx}] Text: '{r['text']}' | Box: {r['bbox']} | Type: {r['parsed']['type']}")
