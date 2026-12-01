import json
import numpy as np

# Check Bioxcent bom_separated yolo detections
try:
    with open("exports/database_ready/Bioxcent_bom_separated.json", "r", encoding="utf-8") as f:
        d = json.load(f)
    confs = []
    for y in d.get("yolo_detections", []):
        c = y.get("confidence")
        if c is not None:
            c_val = float(str(c).replace("%", "").strip())
            if c_val <= 1.0:
                c_val *= 100
            confs.append(c_val)
    if confs:
        arr = np.array(confs)
        print(f"Bioxcent ALL YOLO detections in bom_separated ({len(arr)}):")
        print(f"  Average: {np.mean(arr):.2f}% | Median: {np.median(arr):.2f}% | Min: {np.min(arr):.2f}% | Max: {np.max(arr):.2f}%")
except Exception as e:
    print("Error Bioxcent:", e)

# Check Mam's_PID bom_separated yolo detections
try:
    with open("exports/database_ready/Mam's_PID_bom_separated.json", "r", encoding="utf-8") as f:
        d = json.load(f)
    confs = []
    for y in d.get("yolo_detections", []):
        c = y.get("confidence")
        if c is not None:
            c_val = float(str(c).replace("%", "").strip())
            if c_val <= 1.0:
                c_val *= 100
            confs.append(c_val)
    if confs:
        arr = np.array(confs)
        print(f"Mam's_PID ALL YOLO detections in bom_separated ({len(arr)}):")
        print(f"  Average: {np.mean(arr):.2f}% | Median: {np.median(arr):.2f}% | Min: {np.min(arr):.2f}% | Max: {np.max(arr):.2f}%")
except Exception as e:
    print("Error Mam's_PID:", e)
