import sys, os
sys.path.insert(0, os.path.abspath("."))
from scratch.test_real_fusion import all_dets

print("Detections in area x:1640..1720, y:420..630:")
for d in all_dets:
    b = d['bbox']
    if 1640 <= b[0] <= 1720 and 420 <= b[1] <= 630:
        print(f"  Source={d['source']:10s} Text='{d['text']:15s}' (conf: {d['confidence']:.2f}) Box={b}")
