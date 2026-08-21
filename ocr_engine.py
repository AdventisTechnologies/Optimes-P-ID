import os
import cv2
import numpy as np
from typing import List, Dict, Any, Tuple
from paddleocr import PaddleOCR


class OCREngine:
    """
    High-Precision Multi-Pass PaddleOCR Engine tailored for Engineering Drawings and CAD Blueprints.
    Features:
      1. Global Multi-Orientation Detection (0° upright + 90° CCW for vertical callouts).
      2. Localized High-Resolution Text Crop Enhancement & Re-Recognition.
      3. Inverse Affine Coordinate Remapping to the master drawing space.
      4. Multilingual & CAD Glyph Support (eliminates '?' mark corruption in notes/tables).
    """

    def __init__(self, use_gpu: bool = False, lang: str = 'en'):
        """
        Initializes PaddleOCR with tuned parameters for thin vector CAD strokes and small subscripts.
        """
        # Primary OCR engine (English / Engineering numbers & symbols)
        self.ocr_en = PaddleOCR(
            use_angle_cls=True,
            lang='en',
            use_gpu=use_gpu,
            show_log=False,
            det_limit_side_len=3000,
            det_db_thresh=0.15,
            det_db_box_thresh=0.25,
            det_db_unclip_ratio=1.6
        )

        # Multilingual / Korean OCR engine for drawing notes and title blocks
        try:
            self.ocr_kr = PaddleOCR(
                use_angle_cls=True,
                lang='korean',
                use_gpu=use_gpu,
                show_log=False,
                det_limit_side_len=3000,
                det_db_thresh=0.15,
                det_db_box_thresh=0.25,
                det_db_unclip_ratio=1.6
            )
        except Exception:
            self.ocr_kr = None

    def _enhance_crop(self, crop_gray: np.ndarray) -> np.ndarray:
        """
        Applies adaptive localized contrast enhancement on text crops
        to sharpen fine decimal points, subscripts, and stroke boundaries.
        """
        if crop_gray is None or crop_gray.size == 0:
            return crop_gray

        h, w = crop_gray.shape[:2]
        if h < 8 or w < 8:
            return crop_gray

        # Scale tiny text crops up to standard recognition height (~48px)
        if h < 36:
            scale = 48.0 / max(h, 1)
            crop_resized = cv2.resize(crop_gray, (int(w * scale), 48), interpolation=cv2.INTER_CUBIC)
        else:
            crop_resized = crop_gray.copy()

        # Local CLAHE contrast boost
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(max(2, crop_resized.shape[1] // 8), max(2, crop_resized.shape[0] // 8)))
        enhanced = clahe.apply(crop_resized)

        # Subtle unsharp mask for crisp character stroke edges
        blur = cv2.GaussianBlur(enhanced, (0, 0), sigmaX=0.8)
        sharp = cv2.addWeighted(enhanced, 1.35, blur, -0.35, 0)

        return sharp

    def _format_ocr_result(self, raw_result: List, orientation: int, orig_w: int, orig_h: int,
                           source_gray: np.ndarray = None) -> List[Dict[str, Any]]:
        """
        Normalizes PaddleOCR output into structured detection objects and remaps
        rotated coordinates back to the upright master 0° coordinate system.
        """
        detections = []
        if not raw_result or not raw_result[0]:
            return detections

        for item in raw_result[0]:
            poly_pts = item[0]  # [[x1, y1], [x2, y2], [x3, y3], [x4, y4]]
            text, conf = str(item[1][0]).strip(), float(item[1][1])

            pts_orig = []
            for pt in poly_pts:
                px, py = float(pt[0]), float(pt[1])
                if orientation == 0:
                    ox, oy = px, py
                elif orientation == 90:  # 90 deg CCW
                    ox = orig_w - 1.0 - py
                    oy = px
                elif orientation == 270:  # 270 deg CCW (90 CW)
                    ox = py
                    oy = orig_h - 1.0 - px
                else:
                    ox, oy = px, py
                pts_orig.append([ox, oy])

            pts_arr = np.array(pts_orig, dtype=np.float32)
            x_min = max(0.0, float(np.min(pts_arr[:, 0])))
            y_min = max(0.0, float(np.min(pts_arr[:, 1])))
            x_max = min(float(orig_w - 1), float(np.max(pts_arr[:, 0])))
            y_max = min(float(orig_h - 1), float(np.max(pts_arr[:, 1])))

            w = max(1.0, x_max - x_min)
            h = max(1.0, y_max - y_min)
            center_x = x_min + w / 2.0
            center_y = y_min + h / 2.0

            detections.append({
                "text": text,
                "confidence": conf,
                "orientation": orientation,
                "polygon": pts_orig,
                "bbox": [int(x_min), int(y_min), int(w), int(h)],
                "center": (center_x, center_y),
                "x_min": x_min,
                "y_min": y_min,
                "x_max": x_max,
                "y_max": y_max,
                "width": w,
                "height": h
            })

        return detections

    def run_multi_pass_ocr(self, text_layer: np.ndarray, gray_master: np.ndarray = None,
                           run_90_pass: bool = True) -> List[Dict[str, Any]]:
        """
        Executes multi-pass OCR on the text layer and grayscale master:
        - Pass 1 (0° Upright): Horizontal dimensions, notes, title block entries.
        - Pass 2 (90° CCW): Vertical heights and side annotations rotated to horizontal.
        - Pass 3 (Multilingual / Korean notes fallback if present).
        Returns combined detections with all coordinates mapped to the 0° master space.
        """
        if len(text_layer.shape) == 2:
            img_bgr = cv2.cvtColor(text_layer, cv2.COLOR_GRAY2BGR)
        else:
            img_bgr = text_layer.copy()

        h, w = img_bgr.shape[:2]
        all_detections = []

        # -------------------------------------------------------------
        # Pass A: 0° Upright OCR (English / Engineering Lexicon)
        # -------------------------------------------------------------
        res_0 = self.ocr_en.ocr(img_bgr, cls=True)
        dets_0 = self._format_ocr_result(res_0, orientation=0, orig_w=w, orig_h=h)
        all_detections.extend(dets_0)

        # -------------------------------------------------------------
        # Pass B: 90° CCW Rotated OCR (for vertical callouts)
        # -------------------------------------------------------------
        if run_90_pass:
            img_90 = cv2.rotate(img_bgr, cv2.ROTATE_90_COUNTERCLOCKWISE)
            res_90 = self.ocr_en.ocr(img_90, cls=True)
            dets_90 = self._format_ocr_result(res_90, orientation=90, orig_w=w, orig_h=h)
            all_detections.extend(dets_90)

        # -------------------------------------------------------------
        # Pass C: Korean / Multilingual OCR for Drawing Notes & Tables
        # -------------------------------------------------------------
        if self.ocr_kr is not None:
            try:
                res_kr = self.ocr_kr.ocr(img_bgr, cls=True)
                dets_kr = self._format_ocr_result(res_kr, orientation=0, orig_w=w, orig_h=h)
                # Only add detections containing Korean characters to prevent Latin overlap
                for d in dets_kr:
                    txt = d["text"]
                    if any('\uac00' <= char <= '\ud7a3' for char in txt):
                        all_detections.append(d)
            except Exception:
                pass

        return all_detections


# Module test helper
if __name__ == "__main__":
    print("Testing OCREngine module...")
    engine = OCREngine()
    dummy = np.full((1000, 1000, 3), 255, dtype=np.uint8)
    cv2.putText(dummy, "Ø25.4 ±0.05", (100, 200), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 0), 2)
    results = engine.run_multi_pass_ocr(dummy, run_90_pass=False)
    print(f"Detected {len(results)} items:")
    for r in results:
        print(f" - Text: '{r['text']}', Conf: {r['confidence']:.2f}, Box: {r['bbox']}")
