"""
CAD 4-Branch Layer Extraction Engine Bridge Module
Provides unified, direct import access to the massive-canvas tiled rendering
and semantic 4-branch layer separation engine located in 'branch-binary-tailed'.
"""

import os
import sys
import importlib.util

_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
_BRANCH_DIR = os.path.join(_CURRENT_DIR, "branch-binary-tailed")
_BRANCH_MAIN = os.path.join(_BRANCH_DIR, "main.py")

if not os.path.exists(_BRANCH_MAIN):
    raise ImportError(f"Cannot find branch-binary-tailed engine at {_BRANCH_MAIN}")

# Dynamically load branch-binary-tailed/main.py as a Python module named 'branch_binary_tailed_core'
_spec = importlib.util.spec_from_file_location("branch_binary_tailed_core", _BRANCH_MAIN)
_mod = importlib.util.module_from_spec(_spec)
sys.modules["branch_binary_tailed_core"] = _mod
_spec.loader.exec_module(_mod)

# Expose all public API functions from the 4-branch extraction engine
clean_scanner_margins = _mod.clean_scanner_margins
clean_boundary_artifacts = _mod.clean_boundary_artifacts
extract_branches = _mod.extract_branches
clean_binary_drawing = _mod.clean_binary_drawing
enhance_raster_drawing = _mod.enhance_raster_drawing
render_pdf_page_tiled = _mod.render_pdf_page_tiled
process_pdf = _mod.process_pdf
export_branch_outputs = _mod.export_branch_outputs


def get_tiff_page_count(filepath: str) -> int:
    """Return total number of pages/frames in a TIFF file."""
    try:
        from PIL import Image
        with Image.open(filepath) as img:
            return getattr(img, "n_frames", 1)
    except Exception:
        return 1


def read_tiff_frame(filepath: str, frame_idx: int = 0):
    """Read a specific frame from a multi-frame TIFF file as BGR numpy array."""
    try:
        import cv2
        import numpy as np
        from PIL import Image
        with Image.open(filepath) as img:
            img.seek(frame_idx)
            rgb = img.convert("RGB")
            return cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2BGR)
    except Exception:
        return None


__all__ = [
    "clean_scanner_margins",
    "clean_boundary_artifacts",
    "extract_branches",
    "clean_binary_drawing",
    "enhance_raster_drawing",
    "render_pdf_page_tiled",
    "get_tiff_page_count",
    "read_tiff_frame",
    "process_pdf",
    "export_branch_outputs",
]
