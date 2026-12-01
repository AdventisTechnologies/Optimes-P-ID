import os
import cv2
import numpy as np
from typing import List, Dict, Any, Optional

try:
    import torch
    from ultralytics.nn.tasks import DetectionModel
    torch.serialization.add_safe_globals([DetectionModel])
except Exception:
    torch = None

try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None


class YOLOAnnotationDetector:
    """
    Dedicated YOLOv8 Detector for P&ID Equipment and Symbols.
    Processes Branch 3 (Arrowheads & Pointers) and Branch 4 (Part Body & Contours),
    and merges detections via spatial NMS at the end.
    """

    CLASS_SYMBOL_MAP = {
        "tank": ("TANK", "EQUIPMENT"),
        "pump": ("PUMP", "EQUIPMENT"),
        "heat_exchanger": ("HEAT_EXCHANGER", "EQUIPMENT"),
        "valve": ("VALVE", "VALVE"),
        "reactor": ("REACTOR", "EQUIPMENT"),
        "instrument": ("INSTRUMENT", "INSTRUMENT"),
        "motor": ("MOTOR", "EQUIPMENT"),
    }

    def __init__(self, model_path: Optional[str] = None, conf_thresh: float = 0.70, device: Optional[str] = None):
        self.conf_thresh = conf_thresh
        self.models = []

        # Configure High-Performance Threading and Memory for Intel Core i9-14900K & NVIDIA GeForce RTX 5080 (Blackwell)
        if torch is not None:
            try:
                # Intel Core i9-14900K (24 Cores / 32 Threads): scale up to 24-32 threads dynamically
                optimal_threads = min(32, max(8, os.cpu_count() or 16))
                torch.set_num_threads(optimal_threads)
                cv2.setNumThreads(optimal_threads)
            except Exception:
                pass

            # Enable Tensor Core TF32 and cuDNN benchmark for NVIDIA GeForce RTX 5080 (Blackwell CC 12.0)
            if torch.cuda.is_available():
                torch.backends.cudnn.benchmark = True
                torch.backends.cudnn.deterministic = False
                if hasattr(torch.backends.cuda.matmul, "allow_tf32"):
                    torch.backends.cuda.matmul.allow_tf32 = True
                if hasattr(torch.backends.cudnn, "allow_tf32"):
                    torch.backends.cudnn.allow_tf32 = True
                if hasattr(torch.backends.cuda.matmul, "allow_fp16_reduced_precision_reduction"):
                    torch.backends.cuda.matmul.allow_fp16_reduced_precision_reduction = True
                if hasattr(torch.backends.cuda.matmul, "allow_bf16_reduced_precision_reduction"):
                    torch.backends.cuda.matmul.allow_bf16_reduced_precision_reduction = True

                # Target CUDA Blackwell architecture and memory allocator for 16GB VRAM
                os.environ.setdefault("TORCH_CUDA_ARCH_LIST", "8.9;9.0;12.0;12.0+PTX")
                os.environ.setdefault("CUDA_DEVICE_ORDER", "PCI_BUS_ID")
                # On Windows, expandable_segments is not supported by PyTorch CUDA allocator
                if os.name == "nt":
                    alloc_conf = os.environ.get("PYTORCH_CUDA_ALLOC_CONF", "")
                    clean_conf = ",".join([part for part in alloc_conf.split(",") if "expandable_segments" not in part and part.strip()])
                    os.environ["PYTORCH_CUDA_ALLOC_CONF"] = clean_conf if clean_conf else "max_split_size_mb:512"
                else:
                    os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True,max_split_size_mb:512")

        # Resolve compute device: GPU (cuda:0) if available, otherwise CPU
        if device:
            self.device = device
        elif torch is not None and torch.cuda.is_available():
            self.device = "cuda:0"
        else:
            self.device = "cpu"

        gpu_name = ""
        if self.device != "cpu" and torch is not None and torch.cuda.is_available():
            try:
                d_idx = 0
                d_name = torch.cuda.get_device_name(d_idx)
                cap = torch.cuda.get_device_capability(d_idx)
                vram_gb = torch.cuda.get_device_properties(d_idx).total_memory / (1024 ** 3)
                gpu_name = f" ({d_name} | CUDA {cap[0]}.{cap[1]} | {vram_gb:.1f} GB VRAM)"
            except Exception:
                gpu_name = f" ({torch.cuda.get_device_name(0)})"

        if model_path and os.path.exists(model_path) and YOLO is not None:
            try:
                m = YOLO(model_path)
                self.models.append(m)
                print(f" [YOLO Init] Loaded P&ID YOLO Model: {model_path} on {self.device.upper()}{gpu_name}")
            except Exception as e:
                print(f" [YOLO Warning] Failed to initialize model from {model_path}: {e}")
        elif YOLO is not None:
            loaded_paths = self._locate_models()
            for p in loaded_paths:
                try:
                    m = YOLO(p)
                    self.models.append(m)
                    print(f" [YOLO Init] Loaded P&ID YOLO Model: {p} on {self.device.upper()}{gpu_name}")
                except Exception as e:
                    print(f" [YOLO Warning] Failed to initialize model from {p}: {e}")

        self.model = self.models[0] if self.models else None
        if not self.models:
            print(" [YOLO Info] Ultralytics not installed or no model found.")

    def _locate_models(self) -> List[str]:
        """Discovers trained YOLO model weights, prioritizing the latest trained weight (last.pt) followed by best.pt."""
        candidate_paths = [
            os.path.abspath(os.path.join(os.path.dirname(__file__), "models", "last.pt")),
            os.path.abspath(os.path.join(os.path.dirname(__file__), "yolo", "last.pt")),
            os.path.abspath(os.path.join(os.path.dirname(__file__), "models", "best.pt")),
            os.path.abspath(os.path.join(os.path.dirname(__file__), "yolo", "best.pt")),
            os.path.abspath(os.path.join(os.path.dirname(__file__), "best.pt")),
        ]
        
        import hashlib
        seen_sigs = set()
        chosen = []
        for p in candidate_paths:
            if os.path.exists(p):
                try:
                    size = os.path.getsize(p)
                    with open(p, "rb") as f:
                        head = f.read(65536)
                        f.seek(max(0, size - 65536))
                        tail = f.read(65536)
                        sig = (size, hashlib.md5(head + tail).hexdigest())
                except Exception:
                    sig = (os.path.getsize(p), os.path.basename(p))

                if sig not in seen_sigs:
                    seen_sigs.add(sig)
                    chosen.append(p)
        return chosen

    def _run_yolo_inference(self, target_img: np.ndarray, source_name: str = "yolo_model") -> List[Dict[str, Any]]:
        """
        Runs tiled or standard YOLO inference on an input image layer across loaded models.
        """
        if target_img is None or target_img.size == 0 or not self.models:
            return []

        h, w = target_img.shape[:2]
        if len(target_img.shape) == 2 or (len(target_img.shape) == 3 and target_img.shape[2] == 1):
            img_bgr = cv2.cvtColor(target_img, cv2.COLOR_GRAY2BGR)
        elif len(target_img.shape) == 3 and target_img.shape[2] == 4:
            img_bgr = cv2.cvtColor(target_img, cv2.COLOR_BGRA2BGR)
        else:
            img_bgr = target_img.copy()

        raw_detections: List[Dict[str, Any]] = []

        try:
            for model_idx, cur_model in enumerate(self.models):
                if max(h, w) > 1280:
                    tile_size = 1024
                    overlap = 128
                    stride = tile_size - overlap
                    x_starts = list(range(0, max(1, w - tile_size), stride))
                    if not x_starts or x_starts[-1] != max(0, w - tile_size):
                        x_starts.append(max(0, w - tile_size))
                    y_starts = list(range(0, max(1, h - tile_size), stride))
                    if not y_starts or y_starts[-1] != max(0, h - tile_size):
                        y_starts.append(max(0, h - tile_size))

                    is_cuda = self.device.startswith("cuda")
                    use_half = is_cuda
                    # High-throughput batch size tuned for NVIDIA GeForce RTX 5080 (16GB VRAM, Blackwell CC 12.0)
                    if is_cuda:
                        try:
                            vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
                            if vram_gb >= 14.0:
                                batch_size = 32  # RTX 5080 (16GB) / RTX 4090 (24GB) / RTX 5090
                            elif vram_gb >= 10.0:
                                batch_size = 16  # RTX 4080 / 3080
                            elif vram_gb >= 6.0:
                                batch_size = 8   # RTX 4060 / 3060
                            else:
                                batch_size = 4   # 4GB VRAM fallback
                        except Exception:
                            batch_size = 16
                    else:
                        # High-performance CPU multithreading on Intel Core i9-14900K (24 cores)
                        batch_size = 4

                    # Pre-collect all blueprint patches for fast GPU batching
                    patch_list = []
                    coord_list = []
                    for y0 in y_starts:
                        for x0 in x_starts:
                            x1 = min(x0 + tile_size, w)
                            y1 = min(y0 + tile_size, h)
                            patch = img_bgr[y0:y1, x0:x1]
                            ph, pw = patch.shape[:2]
                            if ph < tile_size or pw < tile_size:
                                padded = np.zeros((tile_size, tile_size, 3), dtype=patch.dtype)
                                padded[:ph, :pw, :] = patch[:, :, :3]
                                patch = padded
                            elif patch.shape[2] != 3:
                                patch = cv2.cvtColor(patch, cv2.COLOR_GRAY2BGR)
                            patch_list.append(patch)
                            coord_list.append((x0, y0))

                    # Execute Batched GPU Inference (utilizes NVIDIA GeForce RTX 5080 Blackwell Tensor Cores & FP16)
                    for b_start in range(0, len(patch_list), batch_size):
                        b_patches = patch_list[b_start:b_start + batch_size]
                        b_coords = coord_list[b_start:b_start + batch_size]

                        results = cur_model.predict(
                            b_patches,
                            conf=self.conf_thresh,
                            imgsz=tile_size,
                            device=self.device,
                            half=use_half,
                            verbose=False
                        )
                        for res_idx, r in enumerate(results):
                            if r.boxes is None:
                                continue
                            x0, y0 = b_coords[res_idx]
                            for box in r.boxes:
                                cls_id = int(box.cls[0])
                                cls_name = cur_model.names.get(cls_id, f"cls_{cls_id}")
                                conf = float(box.conf[0])
                                if conf < self.conf_thresh:
                                    continue
                                bx1, by1, bx2, by2 = box.xyxy[0].tolist()

                                gx1 = max(0, min(w - 1, int(bx1 + x0)))
                                gy1 = max(0, min(h - 1, int(by1 + y0)))
                                gx2 = max(0, min(w - 1, int(bx2 + x0)))
                                gy2 = max(0, min(h - 1, int(by2 + y0)))
                                bw = max(1, gx2 - gx1)
                                bh = max(1, gy2 - gy1)

                                sym_char, cat = self.CLASS_SYMBOL_MAP.get(
                                    cls_name,
                                    (cls_name.upper(), "EQUIPMENT" if cls_name in ["tank", "pump", "reactor", "motor", "heat_exchanger"] else "GDT")
                                )

                                raw_detections.append({
                                    "class_id": cls_id,
                                    "class_name": cls_name,
                                    "symbol": sym_char,
                                    "category": cat,
                                    "confidence": round(conf, 4),
                                    "bbox": [gx1, gy1, bw, bh],
                                    "center": (gx1 + bw / 2.0, gy1 + bh / 2.0),
                                    "source": f"{source_name}_m{model_idx}"
                                })

                    if is_cuda and torch is not None and torch.cuda.is_available():
                        torch.cuda.empty_cache()
                else:
                    results = cur_model.predict(
                        img_bgr,
                        conf=self.conf_thresh,
                        imgsz=1280,
                        device=self.device,
                        half=(self.device.startswith("cuda")),
                        verbose=False
                    )
                    for r in results:
                        if r.boxes is None:
                            continue
                        for box in r.boxes:
                            cls_id = int(box.cls[0])
                            cls_name = cur_model.names.get(cls_id, f"cls_{cls_id}")
                            conf = float(box.conf[0])
                            if conf < self.conf_thresh:
                                continue
                            bx1, by1, bx2, by2 = box.xyxy[0].tolist()

                            gx1 = max(0, min(w - 1, int(bx1)))
                            gy1 = max(0, min(h - 1, int(by1)))
                            gx2 = max(0, min(w - 1, int(bx2)))
                            gy2 = max(0, min(h - 1, int(by2)))
                            bw = max(1, gx2 - gx1)
                            bh = max(1, gy2 - gy1)

                            sym_char, cat = self.CLASS_SYMBOL_MAP.get(
                                cls_name,
                                (cls_name.upper(), "EQUIPMENT" if cls_name in ["tank", "pump", "reactor", "motor", "heat_exchanger"] else "GDT")
                            )

                            raw_detections.append({
                                "class_id": cls_id,
                                "class_name": cls_name,
                                "symbol": sym_char,
                                "category": cat,
                                "confidence": round(conf, 4),
                                "bbox": [gx1, gy1, bw, bh],
                                "center": (gx1 + bw / 2.0, gy1 + bh / 2.0),
                                "source": f"{source_name}_m{model_idx}"
                            })
        except Exception as e:
            print(f" [YOLO Error] Prediction failed on {source_name}: {e}")

        return raw_detections

    def detect_from_branches(
        self,
        branch1_text: Optional[np.ndarray] = None,
        branch3_arrows: Optional[np.ndarray] = None,
        branch4_contours: Optional[np.ndarray] = None,
        full_img: Optional[np.ndarray] = None
    ) -> List[Dict[str, Any]]:
        """
        Receives three branch inputs:
          - Branch 1: Text & Symbol Layer ("text page")
          - Branch 3: Arrowheads & Pointers Layer ("arrow head page")
          - Branch 4: Part Body & Contours Layer ("contra / contour page")
        Processes all three layers with the YOLO model, evaluates a multi-branch composite layer,
        and merges all detections via spatial NMS at the end.
        """
        all_raw_detections: List[Dict[str, Any]] = []

        # 1. Process Branch 1 (Text & Symbol Layer / Text Page)
        if branch1_text is not None and branch1_text.size > 0:
            dets_b1 = self._run_yolo_inference(branch1_text, source_name="branch_1_text")
            all_raw_detections.extend(dets_b1)

        # 2. Process Branch 3 (Arrowheads & Pointers Layer / Arrow Head Page)
        if branch3_arrows is not None and branch3_arrows.size > 0:
            dets_b3 = self._run_yolo_inference(branch3_arrows, source_name="branch_3_arrows")
            all_raw_detections.extend(dets_b3)

        # 3. Process Branch 4 (Part Body & Equipment Contours / Contra Page)
        if branch4_contours is not None and branch4_contours.size > 0:
            dets_b4 = self._run_yolo_inference(branch4_contours, source_name="branch_4_contours")
            all_raw_detections.extend(dets_b4)

        # 4. Process Multi-Branch Composite Layer (combines cross-branch features)
        valid_layers = [l for l in [branch1_text, branch3_arrows, branch4_contours] if l is not None and l.size > 0]
        if len(valid_layers) >= 2:
            base_shape = valid_layers[0].shape
            if all(l.shape == base_shape for l in valid_layers):
                composite = valid_layers[0].copy()
                for l in valid_layers[1:]:
                    composite = np.minimum(composite, l)
                dets_composite = self._run_yolo_inference(composite, source_name="branch_composite")
                all_raw_detections.extend(dets_composite)

        # Fallback to full image if branches empty
        if not all_raw_detections and full_img is not None and full_img.size > 0:
            all_raw_detections = self._run_yolo_inference(full_img, source_name="full_img")

        # 5. At the last: Merge all 3 branch detection streams via Spatial NMS
        filtered = self._nms_annotations(all_raw_detections, iou_thresh=0.40)

        # 6. Format P&ID characteristic records
        formatted_results = []
        for det in filtered:
            enriched = self._enrich_annotation_record(det)
            if enriched:
                formatted_results.append(enriched)

        # Enforce strict confidence threshold (>= 70%)
        formatted_results = [r for r in formatted_results if r and float(r.get("confidence", 0.0)) >= self.conf_thresh]
        return formatted_results

    def detect_annotations(
        self,
        original_img: Optional[np.ndarray] = None,
        gray_img: Optional[np.ndarray] = None,
        full_img: Optional[np.ndarray] = None,
        branch1: Optional[np.ndarray] = None,
        branch3: Optional[np.ndarray] = None,
        branch4: Optional[np.ndarray] = None,
        text_layer: Optional[np.ndarray] = None
    ) -> List[Dict[str, Any]]:
        """
        Runs object detection using the P&ID YOLO model.
        The primary input is the original document's image (original_img / gray_img / full_img).
        Does NOT use branches as the primary input. Does NOT extract text.
        """
        target_img = original_img if original_img is not None else (gray_img if gray_img is not None else full_img)
        if target_img is not None and target_img.size > 0:
            raw_detections = self._run_yolo_inference(target_img, source_name="original_document_image")
            filtered = self._nms_annotations(raw_detections, iou_thresh=0.40)
            formatted_results = []
            for det in filtered:
                enriched = self._enrich_annotation_record(det)
                if enriched:
                    formatted_results.append(enriched)
            # Enforce strict confidence threshold (>= 70%)
            formatted_results = [r for r in formatted_results if r and float(r.get("confidence", 0.0)) >= self.conf_thresh]
            return formatted_results

        b1 = branch1 if branch1 is not None else text_layer
        if b1 is not None or branch3 is not None or branch4 is not None:
            return self.detect_from_branches(
                branch1_text=b1,
                branch3_arrows=branch3,
                branch4_contours=branch4,
                full_img=full_img
            )

        return []

    def _nms_annotations(self, detections: List[Dict[str, Any]], iou_thresh: float = 0.40) -> List[Dict[str, Any]]:
        """Suppresses duplicate bounding boxes while retaining the highest confidence detection."""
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
        cls_name = str(item["class_name"]).lower().strip()
        conf = float(item["confidence"])
        if conf < self.conf_thresh:
            return None
        
        # Determine explicit P&ID object category and label
        obj_label = cls_name.upper()
        if cls_name == "valve":
            cat = "VALVE"
        elif cls_name == "instrument":
            cat = "INSTRUMENT"
        else:
            cat = "EQUIPMENT"  # tank, pump, reactor, motor, heat_exchanger

        polygon = [
            [float(bx), float(by)],
            [float(bx + bw), float(by)],
            [float(bx + bw), float(by + bh)],
            [float(bx), float(by + bh)]
        ]

        return {
            "id": None,
            "text": obj_label,              # e.g. "VALVE", "TANK", "PUMP", "INSTRUMENT"
            "raw_text": obj_label,
            "confidence": conf,
            "category": cat,
            "type": "OBJECT",                # Strictly OBJECT detection, NOT text or GDT!
            "subtype": obj_label,
            "bbox": [bx, by, bw, bh],
            "polygon": polygon,
            "center": (bx + bw / 2.0, by + bh / 2.0),
            "source": "yolo_object_detector",
            "is_object": True,
            "parsed": {
                "raw_text": obj_label,
                "cleaned_text": obj_label,
                "type": cat,                 # "VALVE", "INSTRUMENT", or "EQUIPMENT"
                "category": cat,
                "object_name": obj_label,
                "nominal": None,
                "upper_tol": None,
                "lower_tol": None,
                "min_val": None,
                "max_val": None,
                "quantity": 1,
                "units": "",
                "is_basic": False,
                "is_reference": False,
                "fit_class": None,
                "thread_spec": None,
                "gdt_info": None,
                "notes": f"P&ID {obj_label} Object",
                "is_object": True
            },
            "inspection_ready": True
        }

    def render_annotated_image(self, base_image: np.ndarray, detections: List[Dict[str, Any]]) -> np.ndarray:
        """
        Renders bounding boxes and label badges for all detected P&ID symbols on top of base image.
        """
        if base_image is None or base_image.size == 0:
            return np.zeros((800, 800, 3), dtype=np.uint8)

        if len(base_image.shape) == 2 or (len(base_image.shape) == 3 and base_image.shape[2] == 1):
            canvas = cv2.cvtColor(base_image, cv2.COLOR_GRAY2BGR)
        elif len(base_image.shape) == 3 and base_image.shape[2] == 4:
            canvas = cv2.cvtColor(base_image, cv2.COLOR_BGRA2BGR)
        else:
            canvas = base_image.copy()

        palette = {
            "tank": (235, 120, 30),        # Vibrant Blue
            "pump": (46, 180, 50),         # Green
            "heat_exchanger": (20, 160, 230), # Amber/Orange
            "valve": (50, 50, 220),        # Red
            "reactor": (180, 50, 200),     # Magenta
            "instrument": (20, 200, 220),  # Yellow
            "motor": (140, 90, 40),        # Purple
        }
        default_color = (0, 165, 255)

        for det in detections:
            bbox = det.get("bbox")
            if not bbox:
                continue
            conf = float(det.get("confidence", 0.0))
            if conf < self.conf_thresh:
                continue
            x, y, w, h = [int(v) for v in bbox]
            cls_name = det.get("raw_text") or det.get("class_name") or ""
            cls_name_lower = cls_name.lower().replace(" ", "_")
            color = palette.get(cls_name_lower, default_color)

            # Draw clean bounding box
            cv2.rectangle(canvas, (x, y), (x + w, y + h), color, 2)

            # Prepare compact tag label
            conf = det.get("confidence", 0.0)
            tag = f"{cls_name.upper()} {int(conf * 100)}%" if conf > 0 else cls_name.upper()

            # Measure text size using compact scale with increased bold weight (DUPLEX)
            font = cv2.FONT_HERSHEY_DUPLEX
            font_scale = 0.32
            thickness = 1
            (tw, th), baseline = cv2.getTextSize(tag, font, font_scale, thickness)

            # Position compact label banner (prefer above bbox; if near top border, place below)
            if y - th - 5 >= 0:
                tag_y1 = y - th - 5
                tag_y2 = y
            else:
                tag_y1 = min(canvas.shape[0] - 1, y + h)
                tag_y2 = min(canvas.shape[0], y + h + th + 5)

            tag_x1 = max(0, x)
            tag_x2 = min(canvas.shape[1], x + tw + 6)

            # Render semi-transparent background so underlying drawing text remains visible
            sub_banner = canvas[tag_y1:tag_y2, tag_x1:tag_x2]
            if sub_banner.shape[0] > 0 and sub_banner.shape[1] > 0:
                color_bg = np.full(sub_banner.shape, color, dtype=np.uint8)
                # 35% color tint + 65% underlying drawing -> CAD text & lines remain clearly readable
                cv2.addWeighted(color_bg, 0.35, sub_banner, 0.65, 0, sub_banner)
                # Delicate 1px border
                cv2.rectangle(canvas, (tag_x1, tag_y1), (tag_x2, tag_y2), color, 1)

            # High-weight bold text for maximum legibility without increasing banner size
            cv2.putText(canvas, tag, (tag_x1 + 3, tag_y2 - 2), font, font_scale, (0, 0, 0), thickness, cv2.LINE_AA)
            cv2.putText(canvas, tag, (tag_x1 + 4, tag_y2 - 2), font, font_scale, (0, 0, 0), thickness, cv2.LINE_AA)

        return canvas
