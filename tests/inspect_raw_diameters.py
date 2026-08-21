import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import cv2
import numpy as np
import main as pipeline_main
from ocr_engine import OCREngine

ocr = OCREngine()

for pdf in ["1.pdf", "8.pdf", "Test2.pdf", "9.pdf"]:
    if not os.path.exists(pdf):
        continue
    gray, binary, branches = pipeline_main.process_pdf(pdf)
    b1 = branches["text"]
    raw_dets = ocr.run_multi_pass_ocr(b1, run_90_pass=True)
    
    print(f"\n=================== Raw Detections in {pdf} ===================")
    for d in raw_dets:
        t = d["text"].strip()
        # Look for potential diameter callouts (e.g. starting with e, E, o, O, Q, @, $, 0, DIA, %%c, or containing 22.8, 19.4, 10.5, 9.72, 6.4, 25.4, etc.)
        if any(keyword in t.lower() for keyword in ["dia", "ø", "⌀", "%%c"]) or \
           any(num in t for num in ["22.8", "19.4", "10.5", "9.72", "6.40", "2.00", "6.50", "25.4", "14.0", "38", "52", "44"]):
            print(f" Raw OCR: '{t}' | Box: {d['bbox']} | Conf: {d['confidence']:.2f}")
