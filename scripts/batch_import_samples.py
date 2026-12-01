import os
import glob
import time
import json
import hashlib
import requests

BASE_URL = "http://127.0.0.1:7500"
SAMPLES_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend", "samples")
DOCS_DIR = os.path.join(os.path.dirname(__file__), "..", "docs")
os.makedirs(DOCS_DIR, exist_ok=True)

def file_hash(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def batch_process():
    pdf_files = sorted(glob.glob(os.path.join(SAMPLES_DIR, "*.pdf")))
    print(f"============================================================")
    print(f"BATCH IMPORT PROCESSOR: {len(pdf_files)} PDF Files in {SAMPLES_DIR}")
    print(f"Role: Originator | Target: Import & Process without submitting")
    print(f"============================================================\n")

    # Group duplicate files by hash to ensure clean unique runs
    seen_hashes = {}
    unique_files = []
    duplicates = []
    for p in pdf_files:
        h = file_hash(p)
        base = os.path.basename(p)
        if h in seen_hashes:
            duplicates.append((base, seen_hashes[h]))
        else:
            seen_hashes[h] = base
            unique_files.append(p)

    print(f"Identified {len(unique_files)} unique P&ID drawings ({len(duplicates)} duplicates skipped).")
    if duplicates:
        print("Duplicates skipped:")
        for dup, orig in duplicates:
            print(f"  - {dup} (identical to {orig})")
    print("\n" + "-" * 70)

    stats = []

    for idx, pdf_path in enumerate(unique_files, start=1):
        filename = os.path.basename(pdf_path)
        file_size_mb = os.path.getsize(pdf_path) / (1024 * 1024)
        print(f"\n[{idx}/{len(unique_files)}] Importing: {filename} ({file_size_mb:.2f} MB)...")

        t_start_total = time.time()

        # Step 1: Upload to Import Inspector
        t_inspect_start = time.time()
        try:
            with open(pdf_path, "rb") as f:
                insp_resp = requests.post(
                    f"{BASE_URL}/api/import/inspect",
                    files={"file": (filename, f, "application/pdf")},
                    timeout=60
                )
            t_inspect = time.time() - t_inspect_start
            if insp_resp.status_code != 200:
                print(f"  ❌ Inspect failed: {insp_resp.status_code} - {insp_resp.text}")
                stats.append({
                    "filename": filename,
                    "status": "Inspect Failed",
                    "error": insp_resp.text,
                    "pages": 0,
                    "total_time_sec": round(t_inspect, 2),
                    "time_per_page_sec": 0
                })
                continue
            insp_data = insp_resp.json()
            doc_id = insp_data.get("doc_id")
            total_pages = insp_data.get("total_pages", 1)
            print(f"  ✓ Inspected: doc_id='{doc_id}', total_pages={total_pages} (Inspect Time: {t_inspect:.2f}s)")
        except Exception as e:
            print(f"  ❌ Inspect request error: {e}")
            stats.append({
                "filename": filename,
                "status": "Inspect Error",
                "error": str(e),
                "pages": 0,
                "total_time_sec": 0,
                "time_per_page_sec": 0
            })
            continue

        # Step 2: Run Full Multi-Page Processing Pipeline
        t_proc_start = time.time()
        try:
            proc_resp = requests.post(
                f"{BASE_URL}/api/process/{doc_id}",
                params={
                    "pages": "all",
                    "use_yolo": "true",
                    "originator_name": "Vishal. R",
                    "force": "true"
                },
                timeout=600
            )
            t_proc = time.time() - t_proc_start
            t_total = time.time() - t_start_total
            time_per_page = t_total / total_pages if total_pages > 0 else t_total

            if proc_resp.status_code != 200:
                print(f"  ❌ Processing failed: {proc_resp.status_code} - {proc_resp.text[:200]}")
                stats.append({
                    "filename": filename,
                    "doc_id": doc_id,
                    "status": "Processing Failed",
                    "error": proc_resp.text[:200],
                    "pages": total_pages,
                    "file_size_mb": round(file_size_mb, 2),
                    "inspect_time_sec": round(t_inspect, 2),
                    "process_time_sec": round(t_proc, 2),
                    "total_time_sec": round(t_total, 2),
                    "time_per_page_sec": round(time_per_page, 2)
                })
                continue

            proc_data = proc_resp.json()
            chars = proc_data.get("characteristics", [])
            types_count = proc_data.get("summary_stats", {}).get("types_breakdown", {})
            workflow_stage = proc_data.get("workflow_stage", "draft")

            # Count stream breakdown
            yolo_count = sum(1 for c in chars if c.get("stream") == "YOLO" or "YOLO" in c.get("detection_method", ""))
            ocr_count = sum(1 for c in chars if c.get("stream") == "OCR" or "OCR" in c.get("detection_method", ""))

            # Query association data for fused pairs & missing
            fused_count = 0
            missing_count = 0
            try:
                assoc_resp = requests.get(f"{BASE_URL}/api/pid/association/{doc_id}?page=1&max_distance=350", timeout=15)
                if assoc_resp.status_code == 200:
                    assoc_data = assoc_resp.json()
                    fused_count = len(assoc_data.get("associations", []))
                    missing_count = len(assoc_data.get("unassociated_symbols", []))
            except Exception:
                pass

            item_stat = {
                "filename": filename,
                "doc_id": doc_id,
                "pages": total_pages,
                "file_size_mb": round(file_size_mb, 2),
                "inspect_time_sec": round(t_inspect, 2),
                "process_time_sec": round(t_proc, 2),
                "total_time_sec": round(t_total, 2),
                "time_per_page_sec": round(time_per_page, 2),
                "total_characteristics": len(chars),
                "yolo_symbols": yolo_count,
                "ocr_tags": ocr_count,
                "fused_pairs": fused_count,
                "missing_elements": missing_count,
                "workflow_stage": workflow_stage,
                "status": "Success (Draft)"
            }
            stats.append(item_stat)

            print(f"  ✓ Processed in {t_total:.2f}s | {time_per_page:.2f}s/page")
            print(f"    Elements: {len(chars)} (YOLO: {yolo_count}, OCR: {ocr_count}) | Fused: {fused_count} | Missing: {missing_count}")
            print(f"    Stage: '{workflow_stage}' (Draft retained - NOT submitted to Reviewer)")

        except Exception as e:
            t_total = time.time() - t_start_total
            print(f"  ❌ Process error: {e}")
            stats.append({
                "filename": filename,
                "doc_id": doc_id,
                "status": "Error",
                "error": str(e),
                "pages": total_pages,
                "file_size_mb": round(file_size_mb, 2),
                "total_time_sec": round(t_total, 2),
                "time_per_page_sec": round(t_total / total_pages if total_pages > 0 else t_total, 2)
            })

    # Save JSON report
    json_path = os.path.join(DOCS_DIR, "BATCH_IMPORT_STATS.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

    # Generate Markdown Summary Report
    md_path = os.path.join(DOCS_DIR, "BATCH_IMPORT_STATS.md")
    total_processed_pages = sum(s.get("pages", 0) for s in stats if s.get("status", "").startswith("Success"))
    total_duration_all = sum(s.get("total_time_sec", 0) for s in stats)
    avg_page_time = (total_duration_all / total_processed_pages) if total_processed_pages > 0 else 0

    with open(md_path, "w", encoding="utf-8") as mf:
        mf.write("# P&ID Batch Import & Inspection Timing Benchmarks\n\n")
        mf.write(f"**Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        mf.write(f"**Role:** Originator (Draft Mode - No Automatic Reviewer Submission)\n")
        mf.write(f"**Total Drawings Ingested:** {len(stats)}\n")
        mf.write(f"**Total Sheets / Pages Processed:** {total_processed_pages}\n")
        mf.write(f"**Total Processing Time:** {total_duration_all:.2f}s ({total_duration_all/60:.2f} minutes)\n")
        mf.write(f"**Average Time Per Page:** {avg_page_time:.2f}s / page\n\n")
        mf.write("## Detailed Drawing Breakdown\n\n")
        mf.write("| # | Drawing Name | Pages | Size (MB) | Total Time (s) | Time / Page (s) | Characteristics | YOLO | OCR | Fused | Missing | Workflow Stage |\n")
        mf.write("|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|\n")

        for idx, s in enumerate(stats, start=1):
            if s.get("status", "").startswith("Success"):
                mf.write(f"| {idx} | `{s['filename']}` | {s['pages']} | {s['file_size_mb']} | {s['total_time_sec']}s | {s['time_per_page_sec']}s | {s['total_characteristics']} | {s['yolo_symbols']} | {s['ocr_tags']} | {s['fused_pairs']} | {s['missing_elements']} | **{s['workflow_stage']}** |\n")
            else:
                mf.write(f"| {idx} | `{s['filename']}` | {s.get('pages', 0)} | {s.get('file_size_mb', 0)} | {s['total_time_sec']}s | - | ❌ Failed | - | - | - | - | Error |\n")

    print("\n" + "=" * 70)
    print("BATCH IMPORT COMPLETED SUCCESSFULLY!")
    print(f"Total drawings: {len(stats)} | Total pages: {total_processed_pages}")
    print(f"Total processing time: {total_duration_all:.2f}s | Avg time/page: {avg_page_time:.2f}s")
    print(f"Reports generated:")
    print(f"  - Markdown: {md_path}")
    print(f"  - JSON:     {json_path}")
    print("=" * 70)

if __name__ == "__main__":
    batch_process()
