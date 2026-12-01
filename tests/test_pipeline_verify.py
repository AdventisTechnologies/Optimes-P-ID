import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import cv2
import json
from main import process_pdf, run_ocr_and_ballooning_pipeline

def test_pdf(pdf_file):
    print(f"\n================ Testing Pipeline on {pdf_file} ================")
    if not os.path.exists(pdf_file):
        sample_path = os.path.join("samples", pdf_file)
        if os.path.exists(sample_path):
            pdf_file = sample_path
        else:
            print(f"File {pdf_file} not found, skipping.")
            return

    gray, binary, branches = process_pdf(pdf_file)
    ocr_img, ballooned_img, characteristics, ocr_p, ball_p, json_p, csv_p = run_ocr_and_ballooning_pipeline(
        gray_img=gray,
        branches=branches,
        pdf_file=pdf_file,
        output_dir="downloads"
    )
    print(f"Total characteristics produced: {len(characteristics)}")
    
    with open(json_p, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    print(f"Sample characteristics from {json_p}:")
    for item in data["characteristics"][:15]:
        print(f"  Balloon #{item['balloon_number']:02d}: '{item['raw_ocr_text']}' -> Clean: '{item['cleaned_text']}' | Type: {item['characteristic_type']} | Nom: {item['nominal_value']} | Thread: {item['thread_spec']} | Fit: {item['fit_class']} | GD&T: {item['gdt_info']}")

if __name__ == "__main__":
    for pdf in ["1.pdf", "9.pdf", "8.pdf"]:
        test_pdf(pdf)
