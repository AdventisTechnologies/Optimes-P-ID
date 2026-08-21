import os
import re
import json
import csv
import math
from typing import List, Dict, Any, Tuple
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


class BallooningEngine:
    """
    Automated Inspection Ballooning & Report Generation Engine for Engineering Drawings.
    Adheres to AS9102 (First Article Inspection / FAI) and ISO 9001 Quality Inspection Standards:
      - Only balloons actual inspection characteristics (Dimensions, GD&T, Tolerances, Threads, Surface Finishes).
      - Intelligently filters out title block metadata, border grid zones, revision table rows, and noise.
      - Renders high-contrast, non-occluding inspection balloons (①, ②, ③...) with leader lines.
      - Exports structured FAI Form 3 databases in JSON and CSV.
    """

    # Color Palette for OCR Categories (BGR format)
    CATEGORY_COLORS = {
        "DIAMETER": (30, 180, 40),        # Emerald Green
        "RADIUS": (50, 200, 120),         # Mint Green
        "LINEAR": (220, 100, 20),         # Royal Blue
        "GDT": (200, 30, 200),            # Bright Magenta
        "THREAD": (20, 140, 240),         # Amber Orange
        "ANGLE": (210, 190, 20),          # Cyan
        "CHAMFER": (200, 160, 40),        # Sky Blue
        "SURFACE_FINISH": (180, 60, 160),  # Purple
        "NOTE": (130, 130, 130),          # Slate Gray
        "UNKNOWN": (100, 100, 100)        # Dark Gray
    }

    def __init__(self, balloon_radius: int = 24, balloon_border_color: Tuple[int, int, int] = (200, 40, 10)):
        self.balloon_radius = balloon_radius
        self.balloon_border_color = balloon_border_color

    @classmethod
    def is_balloonable_characteristic(cls, item: Dict[str, Any], canvas_w: int, canvas_h: int) -> bool:
        """
        AS9102 Inspection Domain Filter:
        Determines whether a detection is a valid inspection characteristic or non-balloonable drawing metadata.
        """
        text = item.get("text", "").strip()
        parsed = item.get("parsed", {})
        dim_type = parsed.get("type", "UNKNOWN")
        bbox = item.get("bbox", [0, 0, 0, 0])
        bx, by, bw, bh = bbox

        # 1. Reject single-letter / punctuation noise
        if len(text) <= 1:
            return False
        if re.match(r'^[A-Za-z][\.\',;:]?$', text):  # e.g. 'L.', 'C.', 'A.', "C'"
            return False

        # 2. Reject Sheet Border Grid Zone Coordinates (Letters/Numbers near perimeter)
        margin_x = canvas_w * 0.05
        margin_y = canvas_h * 0.05
        is_perimeter = (bx < margin_x or bx + bw > canvas_w - margin_x or by < margin_y or by + bh > canvas_h - margin_y)

        if is_perimeter:
            if re.match(r'^[A-HJ-NP-Z0-9]$', text, re.IGNORECASE):
                return False
            if re.match(r'^[1-8]$', text):
                return False

        # 3. Reject View Titles & Projection Callouts (e.g. 'SECTION A-A', 'DETAIL B', 'SCALE (1:1)', 'A-A(1:1)')
        if re.search(r'\b(?:SECTION|DETAIL|VIEW)\s+[A-Z](?:-[A-Z])?\b', text, re.IGNORECASE):
            return False
        if re.search(r'\b[A-Z]-[A-Z]\s*\(\s*\d+\s*:\s*\d+\s*\)', text, re.IGNORECASE):
            return False
        if re.search(r'\bSCALE\s*\d+\s*:\s*\d+\b', text, re.IGNORECASE):
            return False

        # 4. Reject Title Block & Revision Table Metadata Boilerplate
        title_block_blacklist = [
            "MANDO", "CORPORATION", "CORPORAT ON", "DRAWING NO", "DWG NO", "DWG. NO.",
            "ZONE REV.", "ZONE REV", "REVISIONS", "REVISION", "APPROVED", "CHECKED", "DESIGNED", "DRAWN",
            "CAD GENERATED", "PRO/ENGINEER", "THIRD ANGLE", "DO NOT SCALE", "CONFIDENTIAL",
            "MATERIAL:", "FINISH:", "SCALE:", "SHEET:", "SIZE:", "REV:", "WEIGHT:", "UNIT:", "UNITS:"
        ]
        text_upper = text.upper()
        for kw in title_block_blacklist:
            if kw == text_upper or text_upper.startswith(kw + " ") or text_upper.endswith(" " + kw):
                return False

        # Reject date strings (e.g. 2016-03-07, 06/18/2023, 12.06.08, 03/11/2022)
        if re.match(r'^(?:\d{4}[-/\.]\d{2}[-/\.]\d{2}|\d{2}[-/\.]\d{2}[-/\.]\d{2,4})$', text):
            return False
        if re.match(r'^ECO[-_]?\d+', text_upper):
            return False

        # 5. GD&T Feature Control Frames -> ALWAYS BALLOONABLE
        if dim_type == "GDT" or parsed.get("gdt_info") is not None:
            return True

        # 6. Threads & Surface Finishes -> ALWAYS BALLOONABLE
        if dim_type in ["THREAD", "SURFACE_FINISH"]:
            return True

        # 7. Diameters, Radii, Angles, Chamfers -> ALWAYS BALLOONABLE if accompanied by numbers
        if dim_type in ["DIAMETER", "RADIUS", "ANGLE", "CHAMFER"]:
            if parsed.get("nominal") is not None or any(c.isdigit() for c in text):
                return True
            return False

        # 8. Linear Dimensions with valid numbers / tolerances -> BALLOONABLE
        if dim_type == "LINEAR":
            if parsed.get("nominal") is not None:
                # Discard pure single digits in perimeter margins (revision indices)
                if re.match(r'^\d$', text) and is_perimeter:
                    return False
                return True

        # 9. General Notes: Only balloon specific actionable manufacturing requirements
        if dim_type == "NOTE":
            if re.search(r'\b(?:BURR|HEAT\s*TREAT|HARDNESS|ANODIZE|COATING|PLATING|TOLERANCE|UNLESS|SPECIFIED|SURFACE|FINISH|ROUGHNESS|DEBURR|CHAMFER)\b', text, re.IGNORECASE):
                return True
            return False

        return False

    def filter_characteristics(self, characteristics: List[Dict[str, Any]], canvas_w: int, canvas_h: int) -> List[Dict[str, Any]]:
        """Filters a raw list of unique detections to retain only valid AS9102 inspection characteristics."""
        return [c for c in characteristics if self.is_balloonable_characteristic(c, canvas_w, canvas_h)]

    def _find_best_balloon_position(self, bbox: List[int], existing_balloons: List[Tuple[int, int]],
                                   canvas_w: int, canvas_h: int, radius: int) -> Tuple[int, int, Tuple[int, int]]:
        """Calculates optimal non-colliding balloon position."""
        bx, by, bw, bh = bbox
        margin = radius + 8

        candidates = [
            ((bx - margin, by - margin // 2), (bx, by)),
            ((bx + bw + margin, by - margin // 2), (bx + bw, by)),
            ((bx + bw // 2, by - margin - 4), (bx + bw // 2, by)),
            ((bx - margin - 6, by + bh // 2), (bx, by + bh // 2)),
            ((bx + bw + margin + 6, by + bh // 2), (bx + bw, by + bh // 2)),
            ((bx - margin, by + bh + margin // 2), (bx, by + bh)),
            ((bx + bw + margin, by + bh + margin // 2), (bx + bw, by + bh)),
            ((bx + bw // 2, by + bh + margin + 4), (bx + bw // 2, by + bh)),
        ]

        best_pos = candidates[0][0]
        best_anchor = candidates[0][1]
        min_collision_penalty = float('inf')

        for (cx, cy), anchor in candidates:
            if cx - radius < 10 or cx + radius >= canvas_w - 10 or cy - radius < 10 or cy + radius >= canvas_h - 10:
                continue

            penalty = 0.0
            for (ex_x, ex_y) in existing_balloons:
                dist = math.hypot(cx - ex_x, cy - ex_y)
                if dist < radius * 2.2:
                    penalty += (radius * 2.2 - dist) * 10.0

            dist_anchor = math.hypot(cx - anchor[0], cy - anchor[1])
            penalty += dist_anchor * 0.1

            if penalty < min_collision_penalty:
                min_collision_penalty = penalty
                best_pos = (int(cx), int(cy))
                best_anchor = anchor

        return best_pos, best_anchor

    def render_auto_ballooned_image(self, base_drawing: np.ndarray,
                                   characteristics: List[Dict[str, Any]]) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
        """
        Renders sequential inspection balloons (①, ②, ③...) with leader lines strictly on valid characteristics.
        """
        if len(base_drawing.shape) == 2:
            canvas = cv2.cvtColor(base_drawing, cv2.COLOR_GRAY2BGR)
        else:
            canvas = base_drawing.copy()

        h, w = canvas.shape[:2]
        # Automatically apply domain filter to only balloon valid characteristics
        valid_characteristics = self.filter_characteristics(characteristics, w, h)

        scale_factor = max(1.0, max(h, w) / 2500.0)
        radius = int(self.balloon_radius * scale_factor)

        existing_balloons: List[Tuple[int, int]] = []
        enriched_list = []

        for idx, item in enumerate(valid_characteristics, start=1):
            bbox = item["bbox"]
            pos, anchor = self._find_best_balloon_position(bbox, existing_balloons, w, h, radius)
            existing_balloons.append(pos)

            line_thickness = max(2, int(2 * scale_factor))
            cv2.line(canvas, anchor, pos, self.balloon_border_color, line_thickness, cv2.LINE_AA)
            cv2.circle(canvas, anchor, max(3, int(4 * scale_factor)), self.balloon_border_color, -1)

            cv2.circle(canvas, pos, radius, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(canvas, pos, radius, self.balloon_border_color, max(2, int(2.5 * scale_factor)), cv2.LINE_AA)

            num_str = str(idx)
            font = cv2.FONT_HERSHEY_DUPLEX
            font_scale = 0.65 * scale_factor
            font_thick = max(1, int(2 * scale_factor))

            (tw, th), _ = cv2.getTextSize(num_str, font, font_scale, font_thick)
            tx = pos[0] - tw // 2
            ty = pos[1] + th // 2

            cv2.putText(canvas, num_str, (tx, ty), font, font_scale, (10, 10, 10), font_thick, cv2.LINE_AA)

            char_record = item.copy()
            char_record["balloon_number"] = idx
            char_record["balloon_center"] = {"x": pos[0], "y": pos[1]}
            char_record["anchor_point"] = {"x": anchor[0], "y": anchor[1]}
            enriched_list.append(char_record)

        return canvas, enriched_list

    def render_ocr_annotated_image(self, base_drawing: np.ndarray,
                                   characteristics: List[Dict[str, Any]]) -> np.ndarray:
        """Renders color-coded badges for all detected items using high-contrast Unicode TrueType fonts."""
        if len(base_drawing.shape) == 2:
            canvas = cv2.cvtColor(base_drawing, cv2.COLOR_GRAY2BGR)
        else:
            canvas = base_drawing.copy()

        h, w = canvas.shape[:2]
        # Filter for clear presentation
        valid_characteristics = self.filter_characteristics(characteristics, w, h)
        scale_factor = max(1.0, max(h, w) / 2500.0)

        for item in valid_characteristics:
            bx, by, bw, bh = item["bbox"]
            parsed = item.get("parsed", {})
            dim_type = parsed.get("type", "UNKNOWN")
            color = self.CATEGORY_COLORS.get(dim_type, (100, 100, 100))
            cv2.rectangle(canvas, (bx, by), (bx + bw, by + bh), color, max(2, int(2 * scale_factor)), cv2.LINE_AA)

        canvas_rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
        canvas_pil = Image.fromarray(canvas_rgb)
        draw = ImageDraw.Draw(canvas_pil)

        font_paths = [
            "C:/Windows/Fonts/malgun.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/gulim.ttc"
        ]
        font_file = None
        for fp in font_paths:
            if os.path.exists(fp):
                font_file = fp
                break

        font_size = max(12, int(15 * scale_factor))
        try:
            badge_font = ImageFont.truetype(font_file, font_size) if font_file else ImageFont.load_default()
        except Exception:
            badge_font = ImageFont.load_default()

        for item in valid_characteristics:
            bx, by, bw, bh = item["bbox"]
            parsed = item.get("parsed", {})
            dim_type = parsed.get("type", "UNKNOWN")
            bgr_color = self.CATEGORY_COLORS.get(dim_type, (100, 100, 100))
            rgb_color = (bgr_color[2], bgr_color[1], bgr_color[0])

            cleaned_txt = parsed.get("cleaned_text", item.get("text", ""))
            conf_pct = int(item.get("confidence", 0.0) * 100)
            badge_text = f"{cleaned_txt} ({conf_pct}%)"

            bbox_text = draw.textbbox((0, 0), badge_text, font=badge_font)
            tw = bbox_text[2] - bbox_text[0]
            th = bbox_text[3] - bbox_text[1]

            badge_y = max(th + 8, by - 6)
            badge_x = bx

            rect_x0 = badge_x
            rect_y0 = badge_y - th - 5
            rect_x1 = badge_x + tw + 8
            rect_y1 = badge_y + 4

            draw.rectangle([rect_x0, rect_y0, rect_x1, rect_y1], fill=rgb_color)
            draw.text((badge_x + 4, badge_y - th - 2), badge_text, fill=(255, 255, 255), font=badge_font)

        return cv2.cvtColor(np.array(canvas_pil), cv2.COLOR_RGB2BGR)

    @classmethod
    def export_reports(cls, characteristics: List[Dict[str, Any]], drawing_name: str,
                       image_dims: Tuple[int, int], output_dir: str = "downloads") -> Tuple[str, str]:
        """Exports AS9102 / First Article Inspection reports to JSON and CSV formats."""
        os.makedirs(output_dir, exist_ok=True)
        base_name = os.path.splitext(os.path.basename(drawing_name))[0]
        json_path = os.path.join(output_dir, f"{base_name}_inspection_report.json")
        csv_path = os.path.join(output_dir, f"{base_name}_inspection_report.csv")

        # 1. JSON Export
        report_data = {
            "drawing_file": os.path.basename(drawing_name),
            "image_dimensions": {"width": image_dims[1], "height": image_dims[0]},
            "total_characteristics": len(characteristics),
            "characteristics": []
        }

        for item in characteristics:
            parsed = item.get("parsed", {})
            record = {
                "balloon_number": item.get("balloon_number"),
                "characteristic_type": parsed.get("type", "UNKNOWN"),
                "raw_ocr_text": item.get("text", ""),
                "cleaned_text": parsed.get("cleaned_text", ""),
                "nominal_value": parsed.get("nominal"),
                "upper_tolerance": parsed.get("upper_tol"),
                "lower_tolerance": parsed.get("lower_tol"),
                "min_limit": parsed.get("min_val"),
                "max_limit": parsed.get("max_val"),
                "quantity": parsed.get("quantity", 1),
                "units": parsed.get("units", "mm"),
                "is_basic": parsed.get("is_basic", False),
                "is_reference": parsed.get("is_reference", False),
                "fit_class": parsed.get("fit_class"),
                "thread_spec": parsed.get("thread_spec"),
                "gdt_info": parsed.get("gdt_info"),
                "notes": parsed.get("notes"),
                "bounding_box": item.get("bbox"),
                "balloon_center": item.get("balloon_center"),
                "confidence": round(float(item.get("confidence", 0.0)), 3)
            }
            report_data["characteristics"].append(record)

        with open(json_path, 'w', encoding='utf-8') as jf:
            json.dump(report_data, jf, indent=2, ensure_ascii=False)

        # 2. CSV Export
        csv_headers = [
            "Balloon #", "Type", "Requirement / Callout", "Nominal",
            "Upper Tol", "Lower Tol", "Min Limit", "Max Limit",
            "Qty", "Units", "Fit Class", "Thread / GD&T Spec", "Confidence", "Box (X, Y, W, H)"
        ]

        with open(csv_path, 'w', newline='', encoding='utf-8-sig') as cf:
            writer = csv.writer(cf)
            writer.writerow(csv_headers)

            for item in characteristics:
                parsed = item.get("parsed", {})
                gdt_str = ""
                if parsed.get("gdt_info"):
                    gi = parsed["gdt_info"]
                    gdt_str = f"{gi.get('characteristic')}: {gi.get('tolerance_value')} Datums: {gi.get('datums')}"
                elif parsed.get("thread_spec"):
                    gdt_str = parsed["thread_spec"]

                bbox_str = f"({item['bbox'][0]}, {item['bbox'][1]}, {item['bbox'][2]}, {item['bbox'][3]})" if 'bbox' in item else ""

                writer.writerow([
                    item.get("balloon_number", ""),
                    parsed.get("type", ""),
                    parsed.get("cleaned_text", item.get("text", "")),
                    parsed.get("nominal", ""),
                    parsed.get("upper_tol", ""),
                    parsed.get("lower_tol", ""),
                    parsed.get("min_val", ""),
                    parsed.get("max_val", ""),
                    parsed.get("quantity", 1),
                    parsed.get("units", "mm"),
                    parsed.get("fit_class", ""),
                    gdt_str,
                    f"{round(float(item.get('confidence', 0.0)) * 100, 1)}%",
                    bbox_str
                ])

        return json_path, csv_path
