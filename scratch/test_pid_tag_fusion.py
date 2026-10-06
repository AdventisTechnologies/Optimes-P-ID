import sys, os
sys.path.insert(0, os.path.abspath('.'))
from deduplication import DeduplicationEngine

engine = DeduplicationEngine()

test_detections = [
    # Pass 270 detections for vertical pipe:
    {"text": "BV", "confidence": 0.99, "bbox": [2015, 510, 16, 21], "center": (2023, 520), "source": "ocr_270"},
    {"text": "180014", "confidence": 0.98, "bbox": [2029, 502, 19, 38], "center": (2038, 521), "source": "ocr_270"},
    # Spurious 0-degree misread across the vertical columns:
    {"text": "18004", "confidence": 0.75, "bbox": [2010, 500, 42, 35], "center": (2031, 517), "source": "ocr_0"},
    
    # Another valve: horizontal BV 180001
    {"text": "BV", "confidence": 0.95, "bbox": [673, 370, 26, 19], "center": (686, 379), "source": "ocr_0"},
    {"text": "180001", "confidence": 1.00, "bbox": [668, 385, 38, 18], "center": (687, 394), "source": "ocr_0"},
]

results = engine.deduplicate(test_detections)
print(f"Deduplicated count: {len(results)}")
for r in results:
    print(f" - '{r['text']}' | Box: {r['bbox']} | Type: {r['parsed']['type']}")
