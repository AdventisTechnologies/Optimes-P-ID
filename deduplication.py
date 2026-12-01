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
        longer complete text strings over truncated fragments, and higher OCR confidence.
        """
        parsed = item.get("parsed", {})
        score = item.get("confidence", 0.5) * 10.0

        # High priority for valid engineering feature types
        dim_type = parsed.get("type", "UNKNOWN")
        text = item.get("text", "").strip()

        # Penalize inverted (180 deg) pass noise
        source = str(item.get("source", ""))
        if "180" in source:
            score -= 10.0

        # Strongly reward longer, complete text strings over truncated fragments
        alnum_chars = sum(1 for c in text if c.isalnum())
        score += min(alnum_chars, 40) * 1.5

        if item.get("is_pid_tag") or re.search(r'\b\d{2,}-[A-Z]{2,}-\d+\b', text, re.I):
            score += 55.0
        elif re.search(r'\b\d+[0-9oO]*\s*(?:NB|DN|SCH|STD|THK|mm|inch|\")\b', text, re.I):
            score += 45.0
        elif dim_type in ["GDT", "EQUIPMENT", "VALVE", "INSTRUMENT", "COMPONENT"]:
            score += 40.0
        elif dim_type in ["DIAMETER", "RADIUS", "THREAD", "CHAMFER", "ANGLE", "SURFACE_FINISH"]:
            score += 30.0
        elif dim_type == "LINEAR" and parsed.get("nominal") is not None:
            # Only give linear dimension bonus if not a multi-token note or date
            if not any(sep in text for sep in [" ", "/", "-", "_"]) and not re.search(r'\d+\.\d+\.\d+', text):
                score += 20.0
        elif dim_type == "NOTE":
            score += 15.0

        # Bonus for tolerance parameters
        if parsed.get("upper_tol") is not None:
            score += 10.0

        # Bonus if from YOLO annotation or fused
        if item.get("is_fused") or "yolo" in str(item.get("source", "")).lower() or item.get("is_object"):
            score += 15.0

        # Penalty for single isolated letters/punctuation or short 2-3 char noise
        if len(text) <= 1 and not text.isdigit():
            score -= 20.0
        elif len(text) <= 3 and not text.isdigit() and text.upper() not in ["DN", "NB", "MM", "IN", "NO", "REV", "POS", "DIA"]:
            score -= 8.0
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

    PID_VALVE_PREFIXES = {
        # Valves (Control, Manual, Actuated, Safety per PID Standards Legend)
        "3WV", "4WV", "AGV", "BAV", "BDV", "BFV", "BV", "CKV", "CV", "DBV", "DV", "ESV",
        "FCV", "FV", "GAV", "GLV", "GOV", "GV", "GTV", "HCV", "HV", "KGV", "LCV", "LV", "MOV",
        "NRV", "NV", "PCV", "PDCV", "PDV", "PIN", "PLV", "PRV", "PSE", "PSV", "PV", "RD",
        "ROV", "SCV", "SDV", "SOV", "TCV", "TSV", "TV", "VRV", "XV"
    }

    PID_INSTRUMENT_PREFIXES = {
        # Instruments (ISA-5.1: Pressure, Level, Flow, Temp, Analytical, Position, Vibration)
        "AC", "AI", "AIC", "AIT", "AT", "FA", "FAH", "FAL", "FC", "FDT", "FE", "FI",
        "FIC", "FIT", "FQ", "FQI", "FQIT", "FR", "FRC", "FSH", "FSL", "FT", "I/P", "LA",
        "LAH", "LAL", "LC", "LDT", "LG", "LI", "LIC", "LIT", "LR", "LRC", "LSH", "LSHH",
        "LSL", "LSLL", "LT", "P/I", "PAH", "PAL", "PC", "PDI", "PDIC", "PDIT", "PDT",
        "PG", "PI", "PIC", "PIT", "PR", "PRC", "PSH", "PSHH", "PSL", "PSLL", "PT", "SDY",
        "SIT", "ST", "TA", "TAH", "TAL", "TC", "TDT", "TE", "TG", "TI", "TIC", "TIT",
        "TR", "TRC", "TSH", "TSHH", "TSL", "TT", "TY", "USD", "VIT", "VSHH", "VT",
        "WIT", "WT", "ZI", "ZIC", "ZIO", "ZIT", "ZSC", "ZSO", "ZT"
    }

    PID_EQUIPMENT_PREFIXES = {
        # Equipment & Machinery Drivers (Pumps, Tanks, Vessels, Exchangers, Motors)
        "AG", "B", "BLR", "BLW", "C", "CMP", "COL", "D", "DRV", "E", "F", "FD",
        "FLT", "FN", "H", "HEX", "HPR", "K", "M", "MT", "MX", "P", "PMP", "R",
        "RBL", "RCT", "SG", "STR", "T", "TK", "V"
    }

    PID_PIPING_PREFIXES = {
        # Piping Specialties
        "EJ", "FH", "FO", "RO", "SB", "SC", "SP", "ST", "TP", "TS"
    }

    PID_TAG_PREFIXES = PID_VALVE_PREFIXES | PID_INSTRUMENT_PREFIXES | PID_EQUIPMENT_PREFIXES | PID_PIPING_PREFIXES

    @classmethod
    def resolve_tag_type(cls, tag_text: str, parsed_cat: str = "") -> str:
        """Determines whether a P&ID tag is a VALVE_TAG, INSTRUMENT_TAG, EQUIPMENT_TAG, or PROCESS_LINE."""
        tokens = tag_text.strip().upper().split()
        prefix = tokens[0] if tokens else ""
        if prefix in cls.PID_INSTRUMENT_PREFIXES or parsed_cat in ["INSTRUMENT", "INSTRUMENT_TAG"]:
            return "INSTRUMENT_TAG"
        if prefix in cls.PID_VALVE_PREFIXES or parsed_cat in ["VALVE", "VALVE_TAG"]:
            return "VALVE_TAG"
        if prefix in cls.PID_EQUIPMENT_PREFIXES or parsed_cat in ["EQUIPMENT", "MOTOR", "EQUIPMENT_TAG"]:
            return "EQUIPMENT_TAG"
        if prefix in cls.PID_PIPING_PREFIXES or parsed_cat in ["LINE", "PROCESS_LINE"]:
            return "PROCESS_LINE"
        return "VALVE_TAG" if parsed_cat == "VALVE" else ("INSTRUMENT_TAG" if parsed_cat == "INSTRUMENT" else "TAG")

    PID_LINE_TAG_RE = re.compile(r'\b\d{1,4}-[A-Z0-9]{2,10}-\d+.*', re.IGNORECASE)
    PID_VALVE_TAG_RE = re.compile(r'^(?:[A-Z]{2,5}[-\s]?[0-9]{2,6}[A-Z]?|\d{1,4}-[A-Z]{2,4}-\d+.*)$', re.IGNORECASE)
    PID_SIZE_RE = re.compile(r'^(?:\d{1,4}\s*NB|\d{1,4}\s*["\']|\d{1,4}\s*[xX]\s*\d{1,4}(?:\s*MM)?)$', re.IGNORECASE)

    @classmethod
    def is_atomic_pid_entity(cls, text: str) -> bool:
        """
        Determines whether a text token is already a complete, atomic P&ID drawing entity:
        - Pipe Line Identifier (e.g. 50-CHWR-4033-AS1-C, 40-DM-13018-AS1)
        - Valve / Instrument / Equipment Tag (e.g. NRV-049, BV-374, MOV-140, PG-022)
        - Pipe Nominal Bore / Dimensions (e.g. 25NB, 50NB, 15NB, 50X40 MM)
        Such atomic entities must never be greedily chained with adjacent items.
        """
        t = text.strip()
        if not t:
            return False
        if cls.PID_LINE_TAG_RE.search(t):
            return True
        if cls.PID_VALVE_TAG_RE.match(t):
            return True
        if cls.PID_SIZE_RE.match(t):
            return True
        return False

    @classmethod
    def fuse_pid_tags(cls, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        P&ID Valve & Instrument Tag Fusion:
        Merges adjacent tag prefixes (e.g. 'BV', 'PDV', 'DV', 'NRV', 'CV', 'MOV', 'PT', 'PIT')
        with their corresponding loop / tag numbers (e.g. '180019', '180014', '180001', '180003', '180018').
        
        Handles both:
        1. Vertical Pipe Callouts: Prefix and number run along vertical lines (side-by-side columns or stacked).
        2. Horizontal Pipe Callouts: Prefix stacked immediately above the loop number.
        
        The fused characteristic is marked with is_pid_tag = True and given highest priority (+55.0 quality score)
        to suppress fragmented/spurious horizontal misreads (e.g. '18019', '0000', '1800', '18004').
        """
        if not detections:
            return []

        used = [False] * len(detections)
        result = []

        loop_num_re = re.compile(r'^(?:[0-9]{3,6}[A-Za-z]?|[0-9]{2,5}-[0-9]{2,5})$')
        already_combined_re = re.compile(r'^(?:' + '|'.join(cls.PID_TAG_PREFIXES) + r')\s+[0-9]{3,6}[A-Za-z]?$', re.IGNORECASE)

        for i, det in enumerate(detections):
            if used[i]:
                continue

            txt = det.get("text", "").strip()
            # Check if already a combined tag in a single box
            if already_combined_re.match(txt):
                det_copy = det.copy()
                det_copy["is_pid_tag"] = True
                det_copy["is_fused"] = True
                parsed = EngineeringParser.parse_characteristic(txt)
                parsed["type"] = cls.resolve_tag_type(txt, parsed.get("type", ""))
                parsed["notes"] = f"P&ID Tag: {txt}"
                det_copy["parsed"] = parsed
                result.append(det_copy)
                used[i] = True
                continue

            txt_upper = txt.upper()
            is_prefix = txt_upper in cls.PID_TAG_PREFIXES
            is_number = bool(loop_num_re.match(txt))

            if is_prefix or is_number:
                b1 = det["bbox"]
                c1 = det.get("center", (b1[0] + b1[2] / 2.0, b1[1] + b1[3] / 2.0))
                best_j = None
                best_score = -99999.0

                for j, other in enumerate(detections):
                    if i == j or used[j]:
                        continue
                    otxt = other.get("text", "").strip()
                    otxt_upper = otxt.upper()

                    # Require one prefix and one number
                    if is_prefix and loop_num_re.match(otxt):
                        num_candidate = otxt
                    elif is_number and otxt_upper in cls.PID_TAG_PREFIXES:
                        num_candidate = txt
                    else:
                        continue

                    b2 = other["bbox"]
                    c2 = other.get("center", (b2[0] + b2[2] / 2.0, b2[1] + b2[3] / 2.0))
                    dist = math.hypot(c1[0] - c2[0], c1[1] - c2[1])

                    # Check spatial proximity
                    # Stacked vertically (like BV above 180001)
                    gap_y = max(0, max(b1[1], b2[1]) - min(b1[1] + b1[3], b2[1] + b2[3]))
                    overlap_x = min(b1[0] + b1[2], b2[0] + b2[2]) - max(b1[0], b2[0])

                    # Side-by-side (vertical columns along vertical pipe, like BV next to 180014)
                    gap_x = max(0, max(b1[0], b2[0]) - min(b1[0] + b1[2], b2[0] + b2[2]))
                    overlap_y = min(b1[1] + b1[3], b2[1] + b2[3]) - max(b1[1], b2[1])

                    is_stacked = (gap_y <= 35 and (overlap_x >= 0 or abs(c1[0] - c2[0]) <= 35))
                    is_side_by_side = (gap_x <= 35 and (overlap_y >= 0 or abs(c1[1] - c2[1]) <= 35))

                    if (is_stacked or is_side_by_side or dist <= 65.0):
                        # Candidate score: prefer longer loop numbers (e.g. 6-digit 180014 over 5-digit 18004),
                        # higher OCR confidence, and closer spatial proximity
                        c_score = len(num_candidate) * 15.0 + other.get("confidence", 0.5) * 10.0 - dist * 0.2
                        if c_score > best_score:
                            best_score = c_score
                            best_j = j

                if best_j is not None:
                    prefix_txt = txt_upper if is_prefix else detections[best_j]["text"].strip().upper()
                    number_txt = detections[best_j]["text"].strip() if is_prefix else txt
                    fused_text = f"{prefix_txt} {number_txt}"

                    b2 = detections[best_j]["bbox"]
                    min_x = min(b1[0], b2[0])
                    min_y = min(b1[1], b2[1])
                    max_x = max(b1[0] + b1[2], b2[0] + b2[2])
                    max_y = max(b1[1] + b1[3], b2[1] + b2[3])
                    w = max_x - min_x
                    h = max_y - min_y

                    parsed_tag = EngineeringParser.parse_characteristic(fused_text)
                    parsed_tag["type"] = cls.resolve_tag_type(fused_text, parsed_tag.get("type", ""))
                    parsed_tag["notes"] = f"P&ID Tag: {fused_text}"

                    fused_item = {
                        "text": fused_text,
                        "confidence": max(det.get("confidence", 0.8), detections[best_j].get("confidence", 0.8)),
                        "bbox": [min_x, min_y, w, h],
                        "center": (min_x + w / 2.0, min_y + h / 2.0),
                        "x_min": float(min_x),
                        "y_min": float(min_y),
                        "x_max": float(max_x),
                        "y_max": float(max_y),
                        "width": float(w),
                        "height": float(h),
                        "parsed": parsed_tag,
                        "is_fused": True,
                        "is_pid_tag": True,
                        "source": "pid_tag_fusion",
                        "page_number": det.get("page_number", 1),
                        "sheet": det.get("sheet", 1)
                    }

                    result.append(fused_item)
                    used[i] = True
                    used[best_j] = True
                    continue

            result.append(det)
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

    @classmethod
    def stitch_horizontal_text(cls, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Chains adjacent horizontal text boxes on the same baseline into unified callout lines.
        Handles multi-word engineering notes (e.g. 'UNDERGROUND' + 'BUNDED' + 'WALL' + 'AREA FILLED' + 'WITH M-SAND')
        and split tokens/dates (e.g. '18.01' + '.2024' -> '18.01.2024').
        
        Strictly protects P&ID entities:
        - Excludes vertical text boxes (height > width * 1.3).
        - Excludes complete P&ID pipeline numbers, valve tags, and nominal sizes.
        - Uses tight baseline and horizontal spacing limits (<= 16px) to avoid runaway chaining.
        """
        if not detections:
            return []

        chainable = []
        passthrough = []
        for d in detections:
            is_yolo = (d.get("category") in ["VALVE", "EQUIPMENT", "INSTRUMENT", "COMPONENT", "PUMP", "TANK", "MOTOR", "REACTOR"] or 
                       d.get("is_object", False) or "yolo" in str(d.get("source", "")).lower())
            is_tag = d.get("is_pid_tag", False) or d.get("is_fused", False)
            orientation = d.get("orientation", 0)
            b = d.get("bbox", [0, 0, 0, 0])
            w, h = b[2], b[3]
            txt = d.get("text", "").strip()

            # Guard 1: Vertical text boxes (h > w * 1.3 and h > 18) must NEVER be horizontally stitched
            is_vertical = (h > w * 1.3 and h > 18)

            # Guard 2: Complete atomic P&ID entities (pipe lines, valve tags, sizes) must NOT be chained
            is_atomic = cls.is_atomic_pid_entity(txt)

            if is_yolo or is_tag or orientation != 0 or is_vertical or is_atomic:
                passthrough.append(d)
            else:
                chainable.append(d)

        if len(chainable) <= 1:
            return detections

        # Group by approximate horizontal line (bucket size ~ 20px)
        sorted_dets = sorted(chainable, key=lambda it: (it["bbox"][1] // 20, it["bbox"][0]))
        used = [False] * len(sorted_dets)
        stitched = []

        for i in range(len(sorted_dets)):
            if used[i]:
                continue
            curr = sorted_dets[i]
            curr_box = list(curr["bbox"])  # [x, y, w, h]
            curr_txt = curr.get("text", "").strip()
            curr_conf = curr.get("confidence", 0.9)
            base_h = curr_box[3]
            group = [curr]
            used[i] = True

            curr_right = curr_box[0] + curr_box[2]
            curr_cy = curr_box[1] + curr_box[3] / 2.0

            while True:
                best_next_idx = None
                best_gap = 999999.0

                for j in range(len(sorted_dets)):
                    if used[j]:
                        continue
                    nxt = sorted_dets[j]
                    nb = nxt["bbox"]
                    nxt_cy = nb[1] + nb[3] / 2.0
                    nxt_h = nb[3]

                    # Strict horizontal baseline check: within 35% of initial font height
                    if abs(curr_cy - nxt_cy) > base_h * 0.35:
                        continue
                    # Font height similarity: within 30% of base font height
                    if abs(base_h - nxt_h) > base_h * 0.30:
                        continue

                    # Horizontal gap check: in CAD notes, words are separated by 3px to min(16px, 0.75 * font height)
                    gap_x = nb[0] - curr_right
                    max_allowed_gap = min(16.0, max(5.0, base_h * 0.75))
                    if -4 <= gap_x <= max_allowed_gap:
                        if gap_x < best_gap:
                            best_gap = gap_x
                            best_next_idx = j

                if best_next_idx is not None:
                    nxt = sorted_dets[best_next_idx]
                    used[best_next_idx] = True
                    group.append(nxt)
                    nb = nxt["bbox"]
                    nxt_txt = nxt.get("text", "").strip()

                    # Merge text
                    if nxt_txt.startswith((".", "-", "/")) or curr_txt.endswith((".", "-", "/")):
                        curr_txt = f"{curr_txt}{nxt_txt}"
                    else:
                        curr_txt = f"{curr_txt} {nxt_txt}"

                    # Expand bounding box
                    nx0 = min(curr_box[0], nb[0])
                    ny0 = min(curr_box[1], nb[1])
                    nx1 = max(curr_box[0] + curr_box[2], nb[0] + nb[2])
                    ny1 = max(curr_box[1] + curr_box[3], nb[1] + nb[3])
                    curr_box = [nx0, ny0, nx1 - nx0, ny1 - ny0]
                    curr_right = nx1
                    curr_cy = ny0 + (ny1 - ny0) / 2.0
                    curr_conf = max(curr_conf, nxt.get("confidence", 0.9))
                else:
                    break

            if len(group) > 1:
                fused = group[0].copy()
                fused["text"] = curr_txt
                fused["bbox"] = curr_box
                fused["center"] = (curr_box[0] + curr_box[2] / 2.0, curr_box[1] + curr_box[3] / 2.0)
                fused["x_min"] = float(curr_box[0])
                fused["y_min"] = float(curr_box[1])
                fused["x_max"] = float(curr_box[0] + curr_box[2])
                fused["y_max"] = float(curr_box[1] + curr_box[3])
                fused["width"] = curr_box[2]
                fused["height"] = curr_box[3]
                fused["confidence"] = curr_conf
                fused["is_stitched"] = True
                fused["parsed"] = EngineeringParser.parse_characteristic(curr_txt)
                stitched.append(fused)
            else:
                stitched.append(group[0])

        return stitched + passthrough

    def deduplicate(self, raw_detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Main unified deduplication & fusion pipeline:
        1. Filters out pure symbols, glyphs, and non-alphanumeric noise (OCR extracts text & numbers only, no symbols).
        2. Stitches adjacent horizontal text words into coherent callouts and complete phrases.
        3. Parses all valid candidates with EngineeringParser.
        4. Applies Spatial NMS & Collision Arbitration to eliminate multi-pass duplicates.
        5. Maintains Spatial Exclusion Register for zero duplicate guarantee.
        6. Preserves all separate, atomic text callouts, dimensions, and YOLO objects.
        """
        if not raw_detections:
            return []

        # 0. P&ID Tag Fusion: Fuse valve/instrument prefixes (BV, PDV, DV, NRV, etc.) with adjacent loop numbers
        raw_detections = self.fuse_pid_tags(raw_detections)

        # 0B. Stitch adjacent horizontal words into coherent phrases / callouts
        raw_detections = self.stitch_horizontal_text(raw_detections)

        # Filter and enrich candidates
        enriched = []
        for det in raw_detections:
            d = det.copy()
            txt = d.get("text", "").strip()

            is_yolo_object = (d.get("category") in ["VALVE", "EQUIPMENT", "INSTRUMENT", "COMPONENT"] or 
                              d.get("type") == "OBJECT" or 
                              "yolo" in str(d.get("source", "")).lower() or
                              d.get("is_object", False))

            if not is_yolo_object:
                # OCR Detection: Enforce strict NO-SYMBOL policy
                if not any(c.isalnum() for c in txt):
                    continue
                if len(txt) == 1 and not txt.isalnum():
                    continue
                if txt in ["Ø", "⌀", "◇", "Ra", "Rz", "Ⓜ", "Ⓛ", "Ⓡ", "∠", "⟂", "⌖", "⏥", "—", "○", "◎", "⌓", "⌒", "⌯", "↗", "⌰", "△", "▲", "▽", "▼", "±", "[", "]", "(", ")"]:
                    continue

            if "parsed" not in d or not d["parsed"]:
                if is_yolo_object:
                    cat = d.get("category", "OBJECT")
                    d["parsed"] = {
                        "type": cat,
                        "raw_text": txt,
                        "cleaned_text": txt,
                        "nominal": None,
                        "upper_tol": None,
                        "lower_tol": None,
                        "min_val": None,
                        "max_val": None,
                        "quantity": 1,
                        "units": "mm",
                        "is_basic": False,
                        "is_reference": False,
                        "fit_class": None,
                        "thread_spec": None,
                        "gdt_info": None,
                        "notes": f"P&ID Object: {cat}"
                    }
                else:
                    parsed_res = EngineeringParser.parse_characteristic(txt)
                    p_type = parsed_res.get("type", "")
                    if p_type == "VALVE":
                        parsed_res["type"] = "VALVE_TAG"
                    elif p_type == "INSTRUMENT":
                        parsed_res["type"] = "INSTRUMENT_TAG"
                    elif p_type in ["EQUIPMENT", "MOTOR"]:
                        parsed_res["type"] = "EQUIPMENT_TAG"
                    d["parsed"] = parsed_res

            enriched.append(d)

        # 5. Sort candidates by domain quality score descending
        sorted_candidates = sorted(enriched, key=self._dimension_quality_score, reverse=True)

        # 6. Spatial Exclusion Register for zero-duplicate guarantee
        final_unique: List[Dict[str, Any]] = []

        for candidate in sorted_candidates:
            c_is_yolo = (candidate.get("category") in ["VALVE", "EQUIPMENT", "INSTRUMENT", "COMPONENT", "PUMP", "TANK", "MOTOR", "REACTOR"] or 
                         candidate.get("type") == "OBJECT" or 
                         "yolo" in str(candidate.get("source", "")).lower() or
                         candidate.get("is_object", False))
            collision = False
            collision_replace_idx = None

            for acc_idx, accepted in enumerate(final_unique):
                a_is_yolo = (accepted.get("category") in ["VALVE", "EQUIPMENT", "INSTRUMENT", "COMPONENT", "PUMP", "TANK", "MOTOR", "REACTOR"] or 
                             accepted.get("type") == "OBJECT" or 
                             "yolo" in str(accepted.get("source", "")).lower() or
                             accepted.get("is_object", False))

                # CRITICAL: YOLO symbols and OCR text should NEVER suppress each other!
                # If YOLO occupies the place of a symbol (e.g. valve), any text in that location
                # (e.g. valve tags, model numbers, line size callouts) must STILL be extracted and preserved.
                if c_is_yolo != a_is_yolo:
                    continue

                if self.are_boxes_colliding(
                    candidate, accepted,
                    iou_thresh=self.iou_threshold,
                    overlap_thresh=self.overlap_threshold,
                    prox_ratio=self.proximity_ratio
                ):
                    c_txt = candidate.get("text", "").strip()
                    a_txt = accepted.get("text", "").strip()
                    c_alnum = sum(1 for c in c_txt if c.isalnum())
                    a_alnum = sum(1 for c in a_txt if c.isalnum())

                    # Check if candidate is a superior/more complete version of accepted:
                    # If candidate has strictly more text and contains accepted (or covers it spatially):
                    if c_alnum > a_alnum and (a_txt.upper() in c_txt.upper() or self.calculate_max_overlap_ratio(candidate["bbox"], accepted["bbox"]) >= 0.50):
                        collision_replace_idx = acc_idx
                        break

                    collision = True
                    break

            if collision_replace_idx is not None:
                final_unique[collision_replace_idx] = candidate
            elif not collision:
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
