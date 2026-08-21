import os
import re
import cv2
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
import torch
from ultralytics import YOLO
from engineering_parser import EngineeringParser


class YOLOAnnotationDetector:
    """
    Dedicated Engineering Annotation & GD&T Symbol Detector using the original CAD YOLO model.
    Runs on Branch 1 (Text & Symbol layer) to detect GD&T Feature Control Frames and symbols.
    """

    CLASS_SYMBOL_MAP = {
        "position_symbol": ("⌖", "GDT"),
        "diameter_symbol": ("Ø", "DIAMETER"),
        "tolerance_value": ("±", "TOLERANCE"),
        "material_modifier": ("Ⓜ", "MODIFIER"),
        "datum_reference": ("DATUM", "DATUM"),
        "datum_feature": ("[-A-]", "DATUM"),
        "surface_finish": ("Ra", "SURFACE_FINISH"),
        "angularity": ("∠", "GDT"),
        "flatness": ("⏥", "GDT"),
        "parallelism": ("⫽", "GDT"),
        "perpendicularity": ("⟂", "GDT"),
        "circularity": ("○", "GDT"),
        "concentricity": ("◎", "GDT"),
        "profile": ("⌓", "GDT"),
        "gdt_frame": ("GDT_FRAME", "GDT"),
        "gdt_cell": ("GDT_CELL", "GDT")
    }

    def __init__(self, model_path: Optional[str] = None, conf_thresh: float = 0.25):
        self.conf_thresh = conf_thresh
        self.model = None
        self.model_path = self._resolve_model_path(model_path)
        
        if self.model_path and os.path.exists(self.model_path):
            try:
                self.model = YOLO(self.model_path)
                print(f" [YOLO] Loaded original CAD Annotation model: {self.model_path}")
            except Exception as e:
                print(f" [YOLO Warning] Failed to load YOLO weights ({self.model_path}): {e}")
        else:
            print(f" [YOLO Warning] Model weights not found at: {self.model_path}")

    def _resolve_model_path(self, user_path: Optional[str]) -> Optional[str]:
        if user_path and os.path.exists(user_path):
            return user_path
            
        candidate_paths = [
            os.path.abspath(os.path.join(os.path.dirname(__file__), "models", "yolo11_gdt.pt")),
            os.path.abspath(os.path.join(os.path.dirname(__file__), "yolo11_gdt.pt")),
            os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "cad", "backend", "yolo11_gdt.pt")),
        ]
        
        for p in candidate_paths:
            if os.path.exists(p):
                return p
        return None

    def detect_annotations(self, text_layer: np.ndarray) -> List[Dict[str, Any]]:
        """
        Runs annotation detection on Branch 1 (Text & Symbol layer) without tiled grid spam.
        """
        if text_layer is None or text_layer.size == 0:
            return []

        h, w = text_layer.shape[:2]
        img_bgr = cv2.cvtColor(text_layer, cv2.COLOR_GRAY2BGR) if len(text_layer.shape) == 2 else text_layer.copy()

        raw_detections: List[Dict[str, Any]] = []

        # 1. Direct YOLO inference (standard single pass, no tiling)
        if self.model is not None:
            try:
                results = self.model.predict(img_bgr, conf=self.conf_thresh, imgsz=1280, verbose=False)
                for r in results:
                    for box in r.boxes:
                        cls_id = int(box.cls[0])
                        cls_name = self.model.names.get(cls_id, f"cls_{cls_id}")
                        conf = float(box.conf[0])
                        bx1, by1, bx2, by2 = box.xyxy[0].tolist()

                        gx1 = max(0, min(w - 1, int(bx1)))
                        gy1 = max(0, min(h - 1, int(by1)))
                        gx2 = max(0, min(w - 1, int(bx2)))
                        gy2 = max(0, min(h - 1, int(by2)))
                        bw = max(1, gx2 - gx1)
                        bh = max(1, gy2 - gy1)

                        sym_char, cat = self.CLASS_SYMBOL_MAP.get(cls_name, (cls_name, "GDT"))

                        raw_detections.append({
                            "class_id": cls_id,
                            "class_name": cls_name,
                            "symbol": sym_char,
                            "category": cat,
                            "confidence": round(conf, 4),
                            "bbox": [gx1, gy1, bw, bh],
                            "center": (gx1 + bw / 2.0, gy1 + bh / 2.0),
                            "source": "yolo_model"
                        })
            except Exception as e:
                print(f" [YOLO Error] Prediction failed: {e}")

        # 2. Geometric GD&T Feature Control Frame Detection (from CAD symbol detector)
        geometric_frames = self._detect_geometric_gdt_frames(text_layer)
        raw_detections.extend(geometric_frames)

        # 3. NMS
        filtered = self._nms_annotations(raw_detections, iou_thresh=0.40)

        # 4. Format records
        formatted_results = []
        for det in filtered:
            enriched = self._enrich_annotation_record(det)
            if enriched:
                formatted_results.append(enriched)

        return formatted_results

    def _detect_geometric_gdt_frames(self, gray_or_bgr: np.ndarray) -> List[Dict[str, Any]]:
        """ASME Y14.5 Feature Control Frame detection from CAD."""
        frames = []
        gray = cv2.cvtColor(gray_or_bgr, cv2.COLOR_BGR2GRAY) if len(gray_or_bgr.shape) == 3 else gray_or_bgr
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        contours, _ = cv2.findContours(thresh, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            aspect_ratio = w / float(max(1, h))
            area = cv2.contourArea(cnt)

            if 2.0 <= aspect_ratio <= 10.0 and 800 <= area <= 20000 and w >= 60 and 18 <= h <= 120:
                roi = thresh[y:y+h, x:x+w]
                sub_cnts, _ = cv2.findContours(roi, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

                if len(sub_cnts) >= 2:
                    first_comp = roi[:, :int(w * 0.35)]
                    sym_name, sym_char = self._classify_compartment_symbol(first_comp)

                    frames.append({
                        "class_id": -1,
                        "class_name": f"gdt_{sym_name.lower()}",
                        "symbol": sym_char,
                        "category": "GDT",
                        "confidence": 0.95,
                        "bbox": [x, y, w, h],
                        "center": (x + w / 2.0, y + h / 2.0),
                        "source": "geometric_detector"
                    })

        return frames

    def _classify_compartment_symbol(self, comp_img: np.ndarray) -> Tuple[str, str]:
        h, w = comp_img.shape[:2]
        if h == 0 or w == 0:
            return "Feature_Control", "⌖"

        circles = cv2.HoughCircles(
            comp_img, cv2.HOUGH_GRADIENT, dp=1.2, minDist=10,
            param1=50, param2=15, minRadius=int(h * 0.15), maxRadius=int(h * 0.45)
        )
        if circles is not None and len(circles[0]) >= 2:
            return "Concentricity", "◎"
        elif circles is not None and len(circles[0]) == 1:
            return "Circularity", "○"

        col_sum = np.sum(comp_img, axis=0)
        row_sum = np.sum(comp_img, axis=1)

        if len(col_sum) > w // 2 and col_sum[w // 2] > 0 and len(row_sum) > 2 and row_sum[-2] > 0:
            return "Perpendicularity", "⟂"

        return "Feature_Control", "⌖"

    def _nms_annotations(self, detections: List[Dict[str, Any]], iou_thresh: float = 0.40) -> List[Dict[str, Any]]:
        if not detections:
            return []

        sorted_dets = sorted(detections, key=lambda d: d["confidence"], reverse=True)
        accepted = []

        for candidate in sorted_dets:
            b1 = candidate["bbox"]
            keep = True
            for acc in accepted:
                b2 = acc["bbox"]
                x1 = max(b1[0], b2[0])
                y1 = max(b1[1], b2[1])
                x2 = min(b1[0] + b1[2], b2[0] + b2[2])
                y2 = min(b1[1] + b1[3], b2[1] + b2[3])

                if x2 > x1 and y2 > y1:
                    inter = (x2 - x1) * (y2 - y1)
                    area1 = b1[2] * b1[3]
                    area2 = b2[2] * b2[3]
                    union = area1 + area2 - inter
                    iou = inter / max(1.0, union)
                    overlap = inter / max(1.0, min(area1, area2))

                    if iou > iou_thresh or overlap > 0.60:
                        keep = False
                        break

            if keep:
                accepted.append(candidate)

        return accepted

    def _enrich_annotation_record(self, item: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        bx, by, bw, bh = item["bbox"]
        cls_name = item["class_name"]
        sym = item["symbol"]
        conf = item["confidence"]

        if item["category"] == "GDT":
            formatted_text = f"[ {sym} ]" if sym not in ["GDT_FRAME", "GDT_CELL"] else "[ ⟂ Feature Control ]"
        elif item["category"] == "DIAMETER":
            formatted_text = f"{sym}"
        elif item["category"] == "SURFACE_FINISH":
            formatted_text = "Ra 1.6"
        elif item["category"] == "DATUM":
            formatted_text = "[ -A- ]"
        else:
            formatted_text = sym

        polygon = [
            [float(bx), float(by)],
            [float(bx + bw), float(by)],
            [float(bx + bw), float(by + bh)],
            [float(bx), float(by + bh)]
        ]

        parsed = EngineeringParser.parse_characteristic(formatted_text)

        return {
            "text": formatted_text,
            "confidence": conf,
            "orientation": 0,
            "polygon": polygon,
            "bbox": [int(bx), int(by), int(bw), int(bh)],
            "center": (bx + bw / 2.0, by + bh / 2.0),
            "x_min": float(bx),
            "y_min": float(by),
            "x_max": float(bx + bw),
            "y_max": float(by + bh),
            "width": float(bw),
            "height": float(bh),
            "source": item.get("source", "yolo_model"),
            "class_name": cls_name,
            "is_annotation": True,
            "parsed": parsed
        }
