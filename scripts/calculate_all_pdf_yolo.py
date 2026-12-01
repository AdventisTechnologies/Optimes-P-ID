import json
import glob
import os
import numpy as np

files = sorted(glob.glob("downloads/*_inspection_report.json"))

all_results = []
global_all_confs = []

for f in files:
    doc_id = os.path.basename(f).replace("_inspection_report.json", "")
    try:
        with open(f, "r", encoding="utf-8") as fp:
            d = json.load(fp)
        chars = d.get("characteristics", [])
        
        yolo_chars = []
        for c in chars:
            notes = str(c.get("notes", ""))
            ctype = str(c.get("characteristic_type", "")).upper()
            raw_text = str(c.get("raw_ocr_text", "")).upper()
            # YOLO symbols are physical component objects
            if ("P&ID" in notes and "Object" in notes) or (ctype in ["VALVE", "EQUIPMENT", "INSTRUMENT", "PUMP", "MOTOR", "TANK"] and raw_text == ctype):
                conf = c.get("confidence")
                if conf is not None:
                    try:
                        c_val = float(conf)
                        if c_val <= 1.0:
                            c_val *= 100.0
                        yolo_chars.append({
                            "type": ctype,
                            "conf": c_val,
                            "balloon": c.get("balloon_number"),
                            "sheet": c.get("sheet", 1)
                        })
                    except ValueError:
                        pass
        
        if yolo_chars:
            confs = np.array([x["conf"] for x in yolo_chars])
            global_all_confs.extend(confs)
            
            all_results.append({
                "doc_id": doc_id,
                "count": len(confs),
                "mean": np.mean(confs),
                "median": np.median(confs),
                "min": np.min(confs),
                "max": np.max(confs),
                "std": np.std(confs),
                "p25": np.percentile(confs, 25),
                "p75": np.percentile(confs, 75),
                "ge50": np.mean(confs >= 50.0) * 100,
                "ge60": np.mean(confs >= 60.0) * 100,
                "ge70": np.mean(confs >= 70.0) * 100,
                "ge75": np.mean(confs >= 75.0) * 100,
                "ge80": np.mean(confs >= 80.0) * 100,
            })
        else:
            all_results.append({
                "doc_id": doc_id,
                "count": 0,
                "mean": 0.0,
                "median": 0.0,
                "min": 0.0,
                "max": 0.0,
                "std": 0.0,
                "p25": 0.0,
                "p75": 0.0,
                "ge50": 0.0,
                "ge60": 0.0,
                "ge70": 0.0,
                "ge75": 0.0,
                "ge80": 0.0,
            })
    except Exception as e:
        print(f"Error processing {f}: {e}")

print("==========================================================================================")
print("P&ID DOCUMENT YOLO CONFIDENCE SUMMARY ACROSS ALL PDFs")
print("==========================================================================================")
print(f"{'#':<3} {'Document ID':<45} {'Count':<7} {'Avg %':<8} {'Median %':<9} {'Min-Max %':<14} {'>=70% Surv':<10}")
print("-" * 100)

for idx, r in enumerate(all_results, start=1):
    if r["count"] > 0:
        min_max = f"{r['min']:.1f}-{r['max']:.1f}%"
        print(f"{idx:<3} {r['doc_id']:<45} {r['count']:<7} {r['mean']:<8.2f} {r['median']:<9.2f} {min_max:<14} {r['ge70']:<6.1f}%")
    else:
        print(f"{idx:<3} {r['doc_id']:<45} {0:<7} {'N/A':<8} {'N/A':<9} {'N/A':<14} {'N/A'}")

if global_all_confs:
    g_arr = np.array(global_all_confs)
    print("=" * 100)
    print(f"GLOBAL TOTAL ACROSS ALL {len(all_results)} PDFs: {len(g_arr)} YOLO detections")
    print(f"  Overall Project-Wide Average YOLO Confidence: {np.mean(g_arr):.2f}%")
    print(f"  Overall Median YOLO Confidence:               {np.median(g_arr):.2f}%")
    print(f"  Min / Max YOLO Confidence:                    {np.min(g_arr):.2f}% - {np.max(g_arr):.2f}%")
    print(f"  Standard Deviation:                           {np.std(g_arr):.2f}%")
    print(f"  Detections >= 50%:                            {np.sum(g_arr >= 50)} ({np.mean(g_arr >= 50)*100:.2f}%)")
    print(f"  Detections >= 60%:                            {np.sum(g_arr >= 60)} ({np.mean(g_arr >= 60)*100:.2f}%)")
    print(f"  Detections >= 70%:                            {np.sum(g_arr >= 70)} ({np.mean(g_arr >= 70)*100:.2f}%)")
    print(f"  Detections >= 75%:                            {np.sum(g_arr >= 75)} ({np.mean(g_arr >= 75)*100:.2f}%)")
    print(f"  Detections >= 80%:                            {np.sum(g_arr >= 80)} ({np.mean(g_arr >= 80)*100:.2f}%)")
