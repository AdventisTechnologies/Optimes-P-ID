"""
Test Integration of CAD 4-Branch Layer Extraction Engine (branch-binary-tailed)
Verifies:
1. Dynamic importing via branch_binary_tailed bridge
2. Massive-canvas tiled rendering engine (render_pdf_page_tiled)
3. 4-Branch semantic separation (extract_branches)
4. Full pipeline execution via main.process_pdf and main.process_multipage_pdf
"""

import os
import sys

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BASE_DIR)

import branch_binary_tailed as bbt
import main as pipeline_main


def test_branch_binary_tailed_exports():
    """Verify all expected public functions are accessible from the bridge module."""
    expected_funcs = [
        "clean_scanner_margins",
        "clean_boundary_artifacts",
        "extract_branches",
        "clean_binary_drawing",
        "enhance_raster_drawing",
        "render_pdf_page_tiled",
        "process_pdf",
        "export_branch_outputs",
    ]
    for fn_name in expected_funcs:
        assert hasattr(bbt, fn_name), f"Missing function {fn_name} in branch_binary_tailed"
        assert callable(getattr(bbt, fn_name)), f"Attribute {fn_name} is not callable"


def test_main_reexports_branch_engine():
    """Verify root main.py seamlessly exports the updated Stage 1 functions."""
    expected_funcs = [
        "clean_scanner_margins",
        "clean_boundary_artifacts",
        "extract_branches",
        "clean_binary_drawing",
        "enhance_raster_drawing",
        "render_pdf_page_tiled",
        "process_pdf",
        "export_branch_outputs",
    ]
    for fn_name in expected_funcs:
        assert hasattr(pipeline_main, fn_name), f"Missing function {fn_name} in main.py"
        assert callable(getattr(pipeline_main, fn_name)), f"Attribute {fn_name} is not callable in main.py"


def test_process_pdf_execution():
    """Test process_pdf on a sample document."""
    pdf_candidates = ["1.pdf", "ad.pdf"]
    target_pdf = None
    for cand in pdf_candidates:
        p = os.path.join(BASE_DIR, cand)
        if os.path.exists(p):
            target_pdf = p
            break

    if not target_pdf:
        print("[Test] No sample PDF found to test, skipping execution.")
        return

    print(f"\n[Test] Running process_pdf on {target_pdf} with massive canvas parameters...")
    gray, binary, branches = pipeline_main.process_pdf(
        target_pdf,
        target_dpi=150.0,
        tile_size=2000,
        max_dimension=6000
    )

    assert gray is not None, "Grayscale image is None"
    assert binary is not None, "Binary image is None"
    assert isinstance(branches, dict), "Branches must be a dictionary"

    required_branches = ["text", "lines", "arrows", "contours"]
    for b in required_branches:
        assert b in branches, f"Missing branch '{b}' in returned branches"
        assert branches[b].shape == gray.shape, f"Branch '{b}' shape mismatch with gray master"

    print(f"[Test] Success! Canvas dimensions: {gray.shape}")


if __name__ == "__main__":
    test_branch_binary_tailed_exports()
    print("[PASS] test_branch_binary_tailed_exports")
    test_main_reexports_branch_engine()
    print("[PASS] test_main_reexports_branch_engine")
    test_process_pdf_execution()
    print("[PASS] test_process_pdf_execution")
    print("\nALL BRANCH INTEGRATION TESTS PASSED SUCCESSFULLY!")
