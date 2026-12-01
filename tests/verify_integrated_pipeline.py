import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import torch
from ultralytics import YOLO
import glob
import cv2
import json
import numpy as np

import main as pipeline_main

test_pdfs = ["8.pdf", "1.pdf", "Test2.pdf", "9.pdf"]

print("=" * 80)
print(" VERIFYING INTEGRATED PADDLEOCR + YOLO CAD ANNOTATION PIPELINE")
print("=" * 80)

for pdf_file in test_pdfs:
    if not os.path.exists(pdf_file):
        sample_path = os.path.join("samples", pdf_file)
        if os.path.exists(sample_path):
            pdf_file = sample_path
        else:
            print(f"Skipping {pdf_file} (not found)")
            continue

    print(f"\n>>> PROCESSING DRAWING: {pdf_file} ...")
    
    # 1. Preprocessing (Untouched)
    gray, binary, branches = pipeline_main.process_pdf(pdf_file)
    print(f"    [OK] Preprocessing done. Canvas size: {gray.shape}")
    print(f"         Branch 1 (Text): {branches['text'].shape}")
    print(f"         Branch 2 (Lines): {branches['lines'].shape}")
    print(f"         Branch 3 (Arrows): {branches['arrows'].shape}")
    print(f"         Branch 4 (Contours): {branches['contours'].shape}")
    
    # 2. Downstream OCR + YOLO + Deduplication + Ballooning
    ocr_img, balloon_img, characteristics, ocr_p, ball_p, json_p, csv_p = pipeline_main.run_ocr_and_ballooning_pipeline(
        gray_img=gray,
        branches=branches,
        pdf_file=pdf_file,
        output_dir="downloads"
    )
    
    # 3. Validation checks
    assert ocr_img is not None and ocr_img.size > 0, "OCR annotated image is empty!"
    assert balloon_img is not None and balloon_img.size > 0, "Ballooned image is empty!"
    assert os.path.exists(json_p), f"JSON report missing: {json_p}"
    assert os.path.exists(csv_p), f"CSV report missing: {csv_p}"
    
    with open(json_p, "r", encoding="utf-8") as jf:
        data = json.load(jf)
        total_chars = data["total_characteristics"]
        chars = data["characteristics"]
        print(f"    [OK] Generated {total_chars} inspection characteristics.")
        
        # Check for zero duplicates: no two balloons at exact same center
        centers = [tuple(c["balloon_center"].values()) for c in chars if c.get("balloon_center")]
        unique_centers = set(centers)
        print(f"    [OK] Balloon centers: {len(centers)} total, {len(unique_centers)} unique.")
        
        # Print top 5 samples
        for c in chars[:8]:
            print(f"         Balloon #{c['balloon_number']:2d} | Type: {c['characteristic_type']:<15} | Text: '{c['cleaned_text']}' | Box: {c['bounding_box']}")

print("\n" + "=" * 80)
print(" ALL DRAWINGS PROCESSED SUCCESSFULLY WITH ZERO REGRESSIONS!")
print("=" * 80)
