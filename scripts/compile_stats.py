import os
import glob
import json
import time

SAMPLES_DIR = "frontend/samples"
DOWNLOADS_DIR = "downloads"

# Match reports in downloads
reports = sorted(glob.glob(os.path.join(DOWNLOADS_DIR, "*_inspection_report.json")))
print(f"Total inspection reports found in {DOWNLOADS_DIR}: {len(reports)}")

# Read timing from BATCH_IMPORT_STATS.json if available
timing_map = {}
if os.path.exists("docs/BATCH_IMPORT_STATS.json"):
    try:
        with open("docs/BATCH_IMPORT_STATS.json", encoding="utf-8") as f:
            b_stats = json.load(f)
            for item in b_stats:
                fn = item.get("filename", "")
                doc_id = item.get("doc_id", "")
                timing_map[fn] = item
                if doc_id:
                    timing_map[doc_id] = item
    except Exception as e:
        print("Error reading BATCH_IMPORT_STATS.json:", e)

compiled = []
for r in reports:
    doc_id = os.path.basename(r).replace("_inspection_report.json", "")
    try:
        with open(r, encoding="utf-8") as f:
            data = json.load(f)
        chars = data.get("characteristics", [])
        
        # Max page
        pages = max([c.get("page_number", 1) or 1 for c in chars] or [1])
        
        # Status file
        wf_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_workflow_status.json")
        stage = "draft"
        if os.path.exists(wf_path):
            with open(wf_path, encoding="utf-8") as wf:
                stage = json.load(wf).get("stage", "draft")

        # Association / fused pairs
        fused = 0
        missing = 0
        assoc_path = os.path.join(DOWNLOADS_DIR, f"{doc_id}_association.json")
        # Check types
        types = {}
        for c in chars:
            t = c.get("characteristic_type", "UNKNOWN")
            types[t] = types.get(t, 0) + 1
            
        yolo_symbols = sum(v for k, v in types.items() if k in ["VALVE", "INSTRUMENT", "EQUIPMENT", "LINE", "PROCESS_LINE"])
        ocr_tags = sum(v for k, v in types.items() if k in ["VALVE_TAG", "INSTRUMENT_TAG", "EQUIPMENT_TAG", "TAG", "NOTE"])
        
        # Lookup timing
        t_info = timing_map.get(doc_id) or timing_map.get(f"{doc_id}.pdf") or {}
        tot_time = t_info.get("total_time_sec", None)
        t_page = t_info.get("time_per_page_sec", None)
        f_size = t_info.get("file_size_mb", None)
        fused = t_info.get("fused_pairs", 0)
        missing = t_info.get("missing_elements", 0)

        compiled.append({
            "doc_id": doc_id,
            "pages": pages,
            "file_size_mb": f_size,
            "total_chars": len(chars),
            "yolo_symbols": yolo_symbols,
            "ocr_tags": ocr_tags,
            "fused_pairs": fused,
            "missing": missing,
            "total_time_sec": tot_time,
            "time_per_page_sec": t_page,
            "stage": stage,
            "types": types
        })
    except Exception as e:
        print(f"Error reading {r}: {e}")

print("\n" + "=" * 110)
print(f"{'Doc ID':<35} | {'Pgs':>3} | {'Chars':>5} | {'YOLO':>5} | {'Tags':>5} | {'Fused':>5} | {'Total Time':>10} | {'Time/Pg':>8} | {'Stage':<6}")
print("=" * 110)
for c in compiled:
    tt_str = f"{c['total_time_sec']:.1f}s" if c['total_time_sec'] is not None else "N/A"
    tp_str = f"{c['time_per_page_sec']:.1f}s" if c['time_per_page_sec'] is not None else "N/A"
    print(f"{c['doc_id']:<35} | {c['pages']:>3} | {c['total_chars']:>5} | {c['yolo_symbols']:>5} | {c['ocr_tags']:>5} | {c['fused_pairs']:>5} | {tt_str:>10} | {tp_str:>8} | {c['stage']:<6}")
print("=" * 110)
