import os
import sys

# Disable oneDNN (MKLDNN) to prevent PIR ArrayAttribute<DoubleAttribute> runtime conversion issues in Paddle 3.x
os.environ["PADDLE_PDX_ENABLE_MKLDNN_BYDEFAULT"] = "0"
os.environ["FLAGS_use_mkldnn"] = "0"

# Register PyTorch CUDA & cuDNN DLL directory early so ONNXRuntime can load CUDAExecutionProvider on GPU
try:
    import torch
    torch_lib = os.path.join(os.path.dirname(torch.__file__), "lib")
    if os.path.exists(torch_lib):
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(torch_lib)
            except Exception:
                pass
        os.environ["PATH"] = torch_lib + os.pathsep + os.environ.get("PATH", "")
except Exception:
    pass

import cv2
import numpy as np
from typing import List, Dict, Any, Tuple, Optional

try:
    from rapidocr_onnxruntime import RapidOCR
except ImportError:
    RapidOCR = None

try:
    from paddleocr import PaddleOCR
except Exception as e:
    PaddleOCR = None


class OCREngine:
    """
    High-Precision Multi-Pass OCR Engine tailored for Engineering Drawings and CAD Blueprints.
    Features:
      1. Primary ONNX Engine (RapidOCR): Ultra-fast, highly accurate on CAD strokes, zero oneDNN crashes.
      2. Global Multi-Orientation Detection (0° upright + 90° CCW for vertical callouts).
      3. Direct PDF Vector Text Extraction (captures exact CAD text strings, tags, and notes).
      4. Inverse Affine Coordinate Remapping to the master drawing space.
    """

    def __init__(self, use_gpu: Optional[bool] = None, lang: str = 'en'):
        self.rapid_ocr = None
        self.ocr_en = None
        self.ocr_kr = None

        # Resolve compute device: check GPU availability
        if use_gpu is None:
            try:
                import torch
                use_gpu = torch.cuda.is_available()
            except Exception:
                use_gpu = False

        # Register PyTorch CUDA DLL path for ONNXRuntime on Windows
        if use_gpu:
            try:
                import torch
                torch_lib = os.path.join(os.path.dirname(torch.__file__), "lib")
                if os.path.exists(torch_lib):
                    if hasattr(os, "add_dll_directory"):
                        try:
                            os.add_dll_directory(torch_lib)
                        except Exception:
                            pass
                    os.environ["PATH"] = torch_lib + os.pathsep + os.environ.get("PATH", "")
            except Exception:
                pass

        # Priority 1: RapidOCR with NVIDIA CUDAExecutionProvider on GPU
        if RapidOCR is not None:
            gpu_name = ""
            vram_gb = 0.0
            try:
                import torch
                if use_gpu and torch.cuda.is_available():
                    d_idx = 0
                    d_name = torch.cuda.get_device_name(d_idx)
                    cap = torch.cuda.get_device_capability(d_idx)
                    vram_gb = torch.cuda.get_device_properties(d_idx).total_memory / (1024 ** 3)
                    gpu_name = f" ({d_name} | CUDA {cap[0]}.{cap[1]} | {vram_gb:.1f} GB VRAM)"
            except Exception:
                pass

            if use_gpu:
                try:
                    self.rapid_ocr = RapidOCR(det_limit_side_len=2560, det_use_cuda=True, rec_use_cuda=True, cls_use_cuda=True)
                    if hasattr(self.rapid_ocr, "text_det") and hasattr(self.rapid_ocr.text_det, "postprocess_op"):
                        self.rapid_ocr.text_det.postprocess_op.box_thresh = 0.25
                        self.rapid_ocr.text_det.postprocess_op.thresh = 0.16
                        self.rapid_ocr.text_det.postprocess_op.unclip_ratio = 1.8
                        self.rapid_ocr.text_det.postprocess_op.max_candidates = 5000
                    print(f" [OCR Init] RapidOCR initialized on GPU (CUDA:0){gpu_name} with high-res limit (2560px)")
                except Exception as e:
                    print(f" [OCR Info] CUDA init note: {e}, attempting default init...")
                    try:
                        self.rapid_ocr = RapidOCR(det_limit_side_len=2560)
                        if hasattr(self.rapid_ocr, "text_det") and hasattr(self.rapid_ocr.text_det, "postprocess_op"):
                            self.rapid_ocr.text_det.postprocess_op.box_thresh = 0.25
                            self.rapid_ocr.text_det.postprocess_op.thresh = 0.16
                            self.rapid_ocr.text_det.postprocess_op.unclip_ratio = 1.8
                            self.rapid_ocr.text_det.postprocess_op.max_candidates = 5000
                        print(f" [OCR Init] RapidOCR initialized successfully with high-res limit (2560px)")
                    except Exception as e2:
                        print(f" [OCR Warning] Failed to initialize RapidOCR: {e2}")
            else:
                try:
                    self.rapid_ocr = RapidOCR(det_limit_side_len=2560)
                    if hasattr(self.rapid_ocr, "text_det") and hasattr(self.rapid_ocr.text_det, "postprocess_op"):
                        self.rapid_ocr.text_det.postprocess_op.box_thresh = 0.25
                        self.rapid_ocr.text_det.postprocess_op.thresh = 0.16
                        self.rapid_ocr.text_det.postprocess_op.unclip_ratio = 1.8
                        self.rapid_ocr.text_det.postprocess_op.max_candidates = 5000
                    print(f" [OCR Init] RapidOCR initialized on CPU with high-res limit (2560px)")
                except Exception as e:
                    print(f" [OCR Warning] Failed to initialize RapidOCR: {e}")

        # Priority 2: PaddleOCR fallback
        if self.rapid_ocr is None and PaddleOCR is not None:
            # Intel Core i9-14900K (24 Cores / 32 Threads): scale threads dynamically
            cpu_threads = min(32, max(8, os.cpu_count() or 16))
            try:
                import torch
                torch.set_num_threads(cpu_threads)
                cv2.setNumThreads(cpu_threads)
            except Exception:
                pass

            try:
                self.ocr_en = PaddleOCR(
                    lang='en',
                    enable_mkldnn=False,
                    use_doc_orientation_classify=False,
                    use_doc_unwarping=False,
                    use_textline_orientation=False,
                    cpu_threads=cpu_threads,
                    text_recognition_batch_size=32
                )
                print(f" [OCR Init] PaddleOCR initialized with {cpu_threads} CPU threads (Intel Core i9 / Multi-core, batch=32, no unwarping)")
            except Exception as e2:
                try:
                    self.ocr_en = PaddleOCR(use_angle_cls=False, lang='en', enable_mkldnn=False, cpu_threads=cpu_threads)
                    print(f" [OCR Init] PaddleOCR initialized with enable_mkldnn=False ({cpu_threads} threads)")
                except Exception as e3:
                    try:
                        self.ocr_en = PaddleOCR(use_angle_cls=False, lang='en')
                        print(f" [OCR Init] PaddleOCR initialized with default params")
                    except Exception as e4:
                        print(f" [OCR Warning] Failed to initialize PaddleOCR: {e4}")

    def _predict_ocr_single(self, img: np.ndarray) -> List:
        """Executes single-shot OCR inference on a tile or small canvas."""
        if img is None or img.size == 0 or img.shape[0] < 8 or img.shape[1] < 8:
            return []
        if self.rapid_ocr is not None:
            try:
                res, _ = self.rapid_ocr(img)
                return res or []
            except Exception as e:
                print(f" [OCR Error] RapidOCR inference error: {e}")
                return []
        elif self.ocr_en is not None:
            try:
                c_img = np.ascontiguousarray(img)
                res = self.ocr_en.ocr(c_img)
                return res or []
            except Exception as e:
                print(f" [OCR Error] PaddleOCR inference error: {e}")
                return []
        return []

    def _predict_ocr(self, img: np.ndarray, tile_size: int = 2500, overlap: int = 200) -> List:
        """
        Unified Tiled OCR Inference Engine:
        Matches the 2500px tiling of the branch extraction engine.
        Prevents internal model downscaling on massive blueprints (e.g. 7000-12000px),
        reading ultra-small text, decimal points, and fine GD&T annotations at native 1:1 pixel scale.
        """
        if img is None or img.size == 0:
            return []

        h, w = img.shape[:2]
        # If image fits comfortably inside tile_size, run single-shot directly
        if h <= tile_size and w <= tile_size:
            raw_single = self._predict_ocr_single(img)
            if isinstance(raw_single, tuple):
                raw_single = raw_single[0]
            if not raw_single:
                return []
            if len(raw_single) == 1 and isinstance(raw_single[0], list) and raw_single[0] and isinstance(raw_single[0][0], list):
                raw_single = raw_single[0]
            norm_single = []
            for it in raw_single:
                if isinstance(it, dict):
                    texts = it.get("rec_texts", [])
                    scores = it.get("rec_scores", [])
                    polys = it.get("rec_polys", it.get("dt_polys", []))
                    for t, s, p in zip(texts, scores, polys):
                        poly_list = p.tolist() if hasattr(p, "tolist") else list(p)
                        norm_single.append([poly_list, (t, s)])
                else:
                    norm_single.append(it)
            return norm_single

        # 1. Compute overlapping tile grids
        def _get_ranges(length: int, t_size: int, ovlp: int):
            if length <= t_size:
                return [(0, length)]
            step = t_size - ovlp
            ranges = []
            start = 0
            while start < length:
                end = min(length, start + t_size)
                ranges.append((start, end))
                if end >= length:
                    break
                start += step
                if start + t_size > length and start < length:
                    final_start = max(0, length - t_size)
                    if final_start > ranges[-1][0]:
                        ranges.append((final_start, length))
                    break
            return ranges

        y_ranges = _get_ranges(h, tile_size, overlap)
        x_ranges = _get_ranges(w, tile_size, overlap)

        tiled_items = []
        for y0, y1 in y_ranges:
            for x0, x1 in x_ranges:
                tile = img[y0:y1, x0:x1]
                # Fast blank paper skip: ignore tiles with virtually zero ink
                if np.count_nonzero(tile < 220) < 50:
                    continue

                raw_tile_res = self._predict_ocr_single(tile)
                if not raw_tile_res:
                    continue

                # Unwrap paddle format if nested
                items = raw_tile_res
                if isinstance(items, tuple):
                    items = items[0]
                if not items:
                    continue
                if len(items) == 1 and isinstance(items[0], list) and items[0] and isinstance(items[0][0], list):
                    items = items[0]

                # Support modern PaddleX / PaddleOCR 3.x dict format:
                # [{'rec_texts': [...], 'rec_scores': [...], 'rec_polys': [...]}]
                expanded_tile_items = []
                for it in items:
                    if isinstance(it, dict):
                        texts = it.get("rec_texts", [])
                        scores = it.get("rec_scores", [])
                        polys = it.get("rec_polys", it.get("dt_polys", []))
                        for t, s, p in zip(texts, scores, polys):
                            poly_list = p.tolist() if hasattr(p, "tolist") else list(p)
                            expanded_tile_items.append([poly_list, (t, s)])
                    else:
                        expanded_tile_items.append(it)

                for it in expanded_tile_items:
                    if not it or len(it) < 2:
                        continue
                    poly = it[0]
                    # Project local tile coordinates to master canvas coordinates
                    shifted_poly = [[float(pt[0] + x0), float(pt[1] + y0)] for pt in poly]
                    if len(it) == 2:
                        tiled_items.append([shifted_poly, it[1]])
                    else:
                        tiled_items.append([shifted_poly, it[1], it[2]])

        # 2. Fast seam deduplication for boundary overlaps
        if len(tiled_items) <= 1:
            return tiled_items

        boxes = []
        for it in tiled_items:
            pts = it[0]
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            bx0, by0, bx1, by1 = min(xs), min(ys), max(xs), max(ys)
            area = max(1.0, (bx1 - bx0) * (by1 - by0))
            if isinstance(it[1], (tuple, list)) and len(it[1]) > 1:
                txt = str(it[1][0]).strip()
                conf = float(it[1][1])
            elif len(it) > 2:
                txt = str(it[1]).strip()
                conf = float(it[2])
            else:
                txt = str(it[1]).strip() if not isinstance(it[1], (tuple, list)) else (str(it[1][0]).strip() if it[1] else "")
                conf = 1.0

            # Quality score: strongly favor complete strings and longer alphanumeric text over cut fragments
            alnum_len = sum(1 for c in txt if c.isalnum())
            score = alnum_len * 15.0 + conf * 10.0 + area * 0.001
            boxes.append((bx0, by0, bx1, by1, area, conf, txt, score))

        order = sorted(range(len(tiled_items)), key=lambda idx: boxes[idx][7], reverse=True)
        keep = []
        suppressed = set()

        for i in order:
            if i in suppressed:
                continue
            keep.append(tiled_items[i])
            x0_a, y0_a, x1_a, y1_a, area_a, conf_a, txt_a, _ = boxes[i]

            for j in order:
                if j == i or j in suppressed:
                    continue
                x0_b, y0_b, x1_b, y1_b, area_b, conf_b, txt_b, _ = boxes[j]
                ix0 = max(x0_a, x0_b)
                iy0 = max(y0_a, y0_b)
                ix1 = min(x1_a, x1_b)
                iy1 = min(y1_a, y1_b)

                if ix1 > ix0 and iy1 > iy0:
                    inter = (ix1 - ix0) * (iy1 - iy0)
                    iou = inter / (area_a + area_b - inter)
                    overlap_b = inter / area_b
                    overlap_a = inter / area_a

                    # If b is a fragment contained in a, or overlaps substantially, suppress fragment b
                    is_substring = (txt_b in txt_a and len(txt_a) >= len(txt_b))
                    if iou >= 0.35 or overlap_b >= 0.50 or overlap_a >= 0.50 or is_substring:
                        suppressed.add(j)

        return keep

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
                           source_tag: str = "ocr") -> List[Dict[str, Any]]:
        """
        Normalizes OCR output into structured detection objects and remaps
        rotated coordinates back to the upright master 0° coordinate system.
        """
        detections = []
        if not raw_result:
            return detections

        items = raw_result
        if isinstance(items, tuple):
            items = items[0]
        if not items:
            return detections

        # PaddleOCR format unwrap: [ [ [poly, (text, conf)], ... ] ]
        if (len(items) == 1 and isinstance(items[0], list) and items[0] 
                and isinstance(items[0][0], list) and len(items[0][0]) >= 2 
                and isinstance(items[0][0][1], (tuple, list))):
            items = items[0]

        # Support modern PaddleOCR / PaddleX dict output format: [{'rec_texts': [...], 'rec_scores': [...], 'rec_polys': [...]}]
        expanded_items = []
        for it in items:
            if isinstance(it, dict):
                texts = it.get("rec_texts", [])
                scores = it.get("rec_scores", [])
                polys = it.get("rec_polys", it.get("dt_polys", []))
                for t, s, p in zip(texts, scores, polys):
                    poly_list = p.tolist() if hasattr(p, "tolist") else list(p)
                    expanded_items.append([poly_list, (t, s)])
            else:
                expanded_items.append(it)
        items = expanded_items

        for item in items:
            if not item or len(item) < 2:
                continue

            poly_pts = item[0]  # [[x1, y1], [x2, y2], [x3, y3], [x4, y4]]
            if isinstance(item[1], (tuple, list)):
                text = str(item[1][0]).strip()
                conf = float(item[1][1]) if len(item[1]) > 1 else 1.0
            elif isinstance(item[1], str):
                text = item[1].strip()
                conf = float(item[2]) if len(item) > 2 else 1.0
            else:
                continue

            if not text:
                continue

            # Symbol and non-alphanumeric noise rejection (OCR should NOT extract symbols)
            if not any(c.isalnum() for c in text):
                continue
            if len(text) == 1 and not text.isalnum():
                continue
            if text in ["Ø", "⌀", "◇", "Ra", "Rz", "Ⓜ", "Ⓛ", "Ⓡ", "∠", "⟂", "⌖", "⏥", "—", "○", "◎", "⌓", "⌒", "⌯", "↗", "⌰", "△", "▲", "▽", "▼", "±", "[", "]", "(", ")"]:
                continue

            pts_orig = []
            for pt in poly_pts:
                px, py = float(pt[0]), float(pt[1])
                if orientation == 0:
                    ox, oy = px, py
                elif orientation == 90:  # 90 deg CCW
                    ox = orig_w - 1.0 - py
                    oy = px
                elif orientation == 180:  # 180 deg
                    ox = orig_w - 1.0 - px
                    oy = orig_h - 1.0 - py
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
                "confidence": round(conf, 4),
                "orientation": orientation,
                "polygon": pts_orig,
                "bbox": [int(x_min), int(y_min), int(w), int(h)],
                "center": (center_x, center_y),
                "x_min": x_min,
                "y_min": y_min,
                "x_max": x_max,
                "y_max": y_max,
                "width": int(w),
                "height": int(h),
                "source": source_tag
            })

        return detections

    def extract_pdf_vector_text(self, pdf_file: str, target_w: int, target_h: int, page_num: int = 0) -> List[Dict[str, Any]]:
        """
        Directly extracts all vector text blocks from the blueprint PDF for the specified page.
        Maps coordinates accurately to the (target_w, target_h) pixel space.
        """
        detections = []
        if not pdf_file or not os.path.exists(pdf_file) or not pdf_file.lower().endswith(".pdf"):
            return detections

        try:
            import pymupdf
            doc = pymupdf.open(pdf_file)
            if len(doc) <= page_num:
                return detections

            page = doc[page_num]
            rect = page.rect
            if rect.width <= 0 or rect.height <= 0:
                return detections

            rot_mat = page.rotation_matrix if page.rotation != 0 else None
            scale_x = target_w / float(rect.width)
            scale_y = target_h / float(rect.height)

            p_display = page_num + 1
            blocks = page.get_text("blocks")
            for b in blocks:
                # b format: (x0, y0, x1, y1, "text", block_no, block_type)
                if len(b) >= 5 and b[6] == 0:
                    raw_text = b[4].strip()
                    if not raw_text:
                        continue

                    # Group clean non-empty lines with alphanumeric characters
                    lines = [ln.strip() for ln in raw_text.split("\n") if ln.strip() and any(c.isalnum() for c in ln)]
                    if not lines:
                        continue

                    full_text = " ".join(lines).strip()
                    if not full_text or not any(c.isalnum() for c in full_text):
                        continue
                    if len(full_text) == 1 and not full_text.isalnum():
                        continue
                    if full_text in ["Ø", "⌀", "◇", "Ra", "Rz", "Ⓜ", "Ⓛ", "Ⓡ", "∠", "⟂", "⌖", "⏥", "—", "○", "◎", "⌓", "⌒", "⌯", "↗", "⌰", "△", "▲", "▽", "▼", "±", "[", "]", "(", ")"]:
                        continue

                    r = pymupdf.Rect(b[:4])
                    if rot_mat is not None:
                        r = (r * rot_mat).normalize()

                    bx0 = max(0, int(r.x0 * scale_x))
                    by0 = max(0, int(r.y0 * scale_y))
                    bx1 = min(target_w - 1, int(r.x1 * scale_x))
                    by1 = min(target_h - 1, int(r.y1 * scale_y))
                    bw = max(1, bx1 - bx0)
                    bh = max(1, by1 - by0)

                    polygon = [
                        [float(bx0), float(by0)],
                        [float(bx1), float(by0)],
                        [float(bx1), float(by1)],
                        [float(bx0), float(by1)]
                    ]

                    detections.append({
                        "text": full_text,
                        "confidence": 0.999,
                        "orientation": 0,
                        "polygon": polygon,
                        "bbox": [bx0, by0, bw, bh],
                        "center": (bx0 + bw / 2.0, by0 + bh / 2.0),
                        "x_min": float(bx0),
                        "y_min": float(by0),
                        "x_max": float(bx1),
                        "y_max": float(by1),
                        "width": bw,
                        "height": bh,
                        "source": "pdf_vector",
                        "page_number": p_display,
                        "sheet": p_display
                    })
        except Exception as e:
            print(f" [OCR Info] PDF vector text extraction notice: {e}")

        return detections

    def run_multi_pass_ocr(self, text_layer: np.ndarray = None, gray_master: np.ndarray = None,
                           run_90_pass: bool = True, pdf_file: Optional[str] = None,
                           page_num: int = 0, gray_img: Optional[np.ndarray] = None) -> List[Dict[str, Any]]:
        """
        Executes comprehensive multi-pass OCR for a specific page:
        Primary Input: Grayscale Master Drawing Image (preserves complete stroke anti-aliasing and context).
        Supplementary Input: Branch 1 Text Layer (for low-contrast or isolated annotations).
        - Pass 1: Direct PDF vector text stream ingestion for page_num.
        - Pass 2 (0° Upright): Primary Grayscale Master OCR.
        - Pass 3 (90° CCW): Primary Grayscale Master Vertical / Height Callouts.
        - Pass 4 (270° CW): Primary Grayscale Master Reverse Vertical Pipe Callouts.
        - Pass 5 (180° Inverted): Primary Grayscale Master Inverted Callouts.
        - Pass 6: Supplementary 0° Clean Text Layer OCR (if provided and distinct).
        """
        # Determine primary canvas: prioritize Grayscale Master as requested
        primary = None
        if gray_img is not None:
            primary = gray_img
        elif gray_master is not None:
            primary = gray_master
        elif text_layer is not None:
            primary = text_layer

        if primary is None or primary.size == 0:
            return []

        if len(primary.shape) == 2:
            img_bgr = cv2.cvtColor(primary, cv2.COLOR_GRAY2BGR)
        else:
            img_bgr = primary.copy()

        h, w = img_bgr.shape[:2]
        p_display = page_num + 1
        all_detections = []

        # -------------------------------------------------------------
        # Pass 1: Direct PDF Vector Text Extraction for THIS page only
        # -------------------------------------------------------------
        if pdf_file and os.path.exists(pdf_file) and pdf_file.lower().endswith(".pdf"):
            pdf_vector_dets = self.extract_pdf_vector_text(pdf_file, target_w=w, target_h=h, page_num=page_num)
            if pdf_vector_dets:
                print(f"    Direct PDF Vector Text Stream (Page {p_display}): {len(pdf_vector_dets)} blocks extracted")
                all_detections.extend(pdf_vector_dets)

        if self.rapid_ocr is None and self.ocr_en is None:
            return all_detections

        # -------------------------------------------------------------
        # Pass 2: 0° Upright OCR (Primary Grayscale Master)
        # -------------------------------------------------------------
        try:
            res_0 = self._predict_ocr(img_bgr)
            dets_0 = self._format_ocr_result(res_0, orientation=0, orig_w=w, orig_h=h, source_tag="ocr_gray_0")
            all_detections.extend(dets_0)
        except Exception as e:
            print(f" [OCR Error] Pass 0 failed: {e}")

        # -------------------------------------------------------------
        # Pass 3: 90° CCW Rotated OCR (Primary Grayscale Master)
        # -------------------------------------------------------------
        if run_90_pass:
            try:
                img_90 = cv2.rotate(img_bgr, cv2.ROTATE_90_COUNTERCLOCKWISE)
                res_90 = self._predict_ocr(img_90)
                dets_90 = self._format_ocr_result(res_90, orientation=90, orig_w=w, orig_h=h, source_tag="ocr_gray_90")
                all_detections.extend(dets_90)
            except Exception as e:
                print(f" [OCR Error] Pass 90 failed: {e}")

        # -------------------------------------------------------------
        # Pass 4: 270° CCW (90° CW) Rotated OCR (Primary Grayscale Master)
        # -------------------------------------------------------------
        try:
            img_270 = cv2.rotate(img_bgr, cv2.ROTATE_90_CLOCKWISE)
            res_270 = self._predict_ocr(img_270)
            dets_270 = self._format_ocr_result(res_270, orientation=270, orig_w=w, orig_h=h, source_tag="ocr_gray_270")
            all_detections.extend(dets_270)
        except Exception as e:
            print(f" [OCR Error] Pass 270 failed: {e}")

        # -------------------------------------------------------------
        # Pass 5: 180° Inverted OCR (Primary Grayscale Master)
        # -------------------------------------------------------------
        try:
            img_180 = cv2.rotate(img_bgr, cv2.ROTATE_180)
            res_180 = self._predict_ocr(img_180)
            dets_180 = self._format_ocr_result(res_180, orientation=180, orig_w=w, orig_h=h, source_tag="ocr_gray_180")
            all_detections.extend(dets_180)
        except Exception as e:
            print(f" [OCR Error] Pass 180 failed: {e}")

        # -------------------------------------------------------------
        # Pass 6-8: Supplementary Branch 1 Text Layer Multi-Orientation OCR (0°, 90°, 270°)
        # Pure isolated text with background geometry/lines subtracted for maximum text visibility
        # -------------------------------------------------------------
        if text_layer is not None and text_layer is not primary:
            try:
                tl_bgr = cv2.cvtColor(text_layer, cv2.COLOR_GRAY2BGR) if len(text_layer.shape) == 2 else text_layer
                
                # 6A. 0° Upright OCR on Branch 1 Text Layer
                tl_res_0 = self._predict_ocr(tl_bgr)
                tl_dets_0 = self._format_ocr_result(tl_res_0, orientation=0, orig_w=w, orig_h=h, source_tag="ocr_text_0")
                all_detections.extend(tl_dets_0)
                
                # 6B. 90° CCW Rotated OCR on Branch 1 Text Layer (Vertical pipe/height callouts)
                if run_90_pass:
                    tl_90 = cv2.rotate(tl_bgr, cv2.ROTATE_90_COUNTERCLOCKWISE)
                    tl_res_90 = self._predict_ocr(tl_90)
                    tl_dets_90 = self._format_ocr_result(tl_res_90, orientation=90, orig_w=w, orig_h=h, source_tag="ocr_text_90")
                    all_detections.extend(tl_dets_90)
                
                # 6C. 270° CW Rotated OCR on Branch 1 Text Layer
                tl_270 = cv2.rotate(tl_bgr, cv2.ROTATE_90_CLOCKWISE)
                tl_res_270 = self._predict_ocr(tl_270)
                tl_dets_270 = self._format_ocr_result(tl_res_270, orientation=270, orig_w=w, orig_h=h, source_tag="ocr_text_270")
                all_detections.extend(tl_dets_270)
            except Exception as e:
                print(f" [OCR Error] Text Layer Pass failed: {e}")

        # -------------------------------------------------------------
        # Pass 10: Korean / Multilingual OCR for Drawing Notes & Tables
        # -------------------------------------------------------------
        if self.ocr_kr is not None:
            try:
                res_kr = self.ocr_kr.ocr(img_bgr)
                dets_kr = self._format_ocr_result(res_kr, orientation=0, orig_w=w, orig_h=h, source_tag="ocr_kr")
                for d in dets_kr:
                    txt = d["text"]
                    if any('\uac00' <= char <= '\ud7a3' for char in txt):
                        all_detections.append(d)
            except Exception:
                pass

        for det in all_detections:
            det["page_number"] = p_display
            det["sheet"] = p_display

        return all_detections


if __name__ == "__main__":
    print("Testing OCREngine module...")
    engine = OCREngine()
    dummy = np.full((1000, 1000, 3), 255, dtype=np.uint8)
    cv2.putText(dummy, "CPI-0001 450-WP-01", (100, 200), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 2)
    results = engine.run_multi_pass_ocr(dummy, run_90_pass=False)
    print(f"Detected {len(results)} items:")
    for r in results:
        print(f" - Text: {r['text']}, Conf: {r['confidence']:.2f}, Box: {r['bbox']}")
