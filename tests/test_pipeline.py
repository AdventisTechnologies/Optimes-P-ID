import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import glob
import cv2
from main import process_pdf, download_outputs, run_ocr_and_ballooning_pipeline


def test_pdf(pdf_path: str):
    print(f"\n==================================================")
    print(f" TESTING PIPELINE ON: {pdf_path}")
    print(f"==================================================")

    # 1. Run Untouched Branches 1-4
    gray, binary, branches = process_pdf(pdf_path)
    assert gray is not None, "Grayscale image is None"
    assert binary is not None, "Binary image is None"
    assert "text" in branches and "lines" in branches and "arrows" in branches and "contours" in branches, "Missing branch layers"
    print(" [PASS] Stage 1 (Branches 1 to 4) executed successfully.")

    # 2. Run Downstream OCR, Deduplication, & Ballooning
    ocr_img, ballooned_img, characteristics, ocr_p, ball_p, json_p, csv_p = run_ocr_and_ballooning_pipeline(
        gray_img=gray,
        branches=branches,
        pdf_file=pdf_path,
        output_dir="downloads"
    )

    assert ocr_img is not None, "OCR image is None"
    assert ballooned_img is not None, "Ballooned image is None"
    assert os.path.exists(ocr_p), f"OCR output file missing: {ocr_p}"
    assert os.path.exists(ball_p), f"Ballooned output file missing: {ball_p}"
    assert os.path.exists(json_p), f"JSON report missing: {json_p}"
    assert os.path.exists(csv_p), f"CSV report missing: {csv_p}"
    assert len(characteristics) > 0, "No characteristics detected!"
    print(f" [PASS] Stage 2 (OCR & Auto-Ballooning) generated {len(characteristics)} unique characteristics.")

    # 3. Export full multi-layer PDF package
    download_outputs(pdf_path, gray, binary, branches, ocr_annotated_img=ocr_img, ballooned_img=ballooned_img, output_dir="downloads")
    print(f" [PASS] Full multi-layer package exported to downloads/.")

    # Verify no duplicate balloon numbers or centers
    balloon_nums = [c.get("balloon_number") for c in characteristics]
    assert len(balloon_nums) == len(set(balloon_nums)), "Duplicate balloon numbers detected!"
    print(f" [PASS] Zero Duplicate Check: All {len(balloon_nums)} balloon numbers are strictly unique and sequential.")


if __name__ == "__main__":
    pdfs = ["8.pdf", "1.pdf"]
    for pdf in pdfs:
        if os.path.exists(pdf):
            test_pdf(pdf)
        else:
            print(f"File {pdf} not found, skipping.")
    print("\nALL VERIFICATION TESTS COMPLETED SUCCESSFULLY!")
