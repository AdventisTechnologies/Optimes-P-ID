"""
Script to generate validation reports for P24006PEDGP91501B01, Bioxcent, and Mam's_PID.
"""
import os
import shutil
import json
import csv
from bom_validator_engine import parse_sheet_content, compare_validator_and_bom, get_default_pid_bom_records

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES_DIR = os.path.join(BASE_DIR, "samples")
FRONTEND_SAMPLES_DIR = os.path.join(BASE_DIR, "frontend", "samples")
DOWNLOADS_DIR = os.path.join(BASE_DIR, "downloads")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports", "database_ready")

USER_UPLOADED_DIR = r"C:/Users/Admin/.gemini/antigravity/brain/decca699-3650-45a0-b298-b6a7679d4de0/.user_uploaded"

src_files = [
    (
        "P24006PEDGP91501B01",
        os.path.join(USER_UPLOADED_DIR, "media_1795418554119_0e0c6b1a.csv"),
        "P24006PEDGP91501B01_Fused_and_Missing_BOM.csv"
    ),
    (
        "Bioxcent",
        os.path.join(USER_UPLOADED_DIR, "media_1795418554119_80cd8ef4.csv"),
        "Bioxcent_Fused_and_Missing_BOM.csv"
    ),
    (
        "Mam's_PID",
        os.path.join(USER_UPLOADED_DIR, "media_1795418554119_778cd4ae.csv"),
        "Mam's_PID_Fused_and_Missing_BOM.csv"
    )
]

def run():
    results = {}
    for doc_id, src_path, orig_name in src_files:
        print(f"\n==========================================")
        print(f"Processing Document: {doc_id}")
        print(f"==========================================")

        # 1. Copy reference files to samples, frontend/samples, and downloads
        dest_samples_1 = os.path.join(SAMPLES_DIR, f"{doc_id}_validation_reference.csv")
        dest_samples_2 = os.path.join(SAMPLES_DIR, orig_name)
        dest_frontend_1 = os.path.join(FRONTEND_SAMPLES_DIR, f"{doc_id}_validation_reference.csv")
        dest_frontend_2 = os.path.join(FRONTEND_SAMPLES_DIR, orig_name)
        dest_downloads_1 = os.path.join(DOWNLOADS_DIR, f"{doc_id}_validation_reference.csv")
        dest_downloads_2 = os.path.join(DOWNLOADS_DIR, orig_name)

        # Also support underscore version for Mam's_PID
        underscore_id = doc_id.replace("'", "_")
        dest_samples_alt = os.path.join(SAMPLES_DIR, f"{underscore_id}_validation_reference.csv")
        dest_downloads_alt = os.path.join(DOWNLOADS_DIR, f"{underscore_id}_validation_reference.csv")

        for dst in [dest_samples_1, dest_samples_2, dest_frontend_1, dest_frontend_2, dest_downloads_1, dest_downloads_2, dest_samples_alt, dest_downloads_alt]:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src_path, dst)

        # 2. Parse Validator Sheet
        with open(src_path, "rb") as f:
            val_records = parse_sheet_content(f.read(), orig_name)
        print(f"Parsed {len(val_records)} validator records from {orig_name}")

        # 3. Get BOM records
        bom_records = get_default_pid_bom_records(doc_id)
        print(f"Loaded {len(bom_records)} BOM records for {doc_id}")

        # 4. Compare Validator and BOM
        report = compare_validator_and_bom(
            validator_records=val_records,
            bom_records=bom_records,
            validator_filename=orig_name,
            bom_filename=f"{doc_id}_BOM",
            doc_id=doc_id
        )

        # 5. Save JSON report
        paths_to_save_json = [
            os.path.join(DOWNLOADS_DIR, f"{doc_id}_validation_report.json"),
            os.path.join(EXPORTS_DIR, f"{doc_id}_validation_report.json")
        ]
        if doc_id != underscore_id:
            paths_to_save_json.append(os.path.join(DOWNLOADS_DIR, f"{underscore_id}_validation_report.json"))
            paths_to_save_json.append(os.path.join(EXPORTS_DIR, f"{underscore_id}_validation_report.json"))

        for jp in paths_to_save_json:
            os.makedirs(os.path.dirname(jp), exist_ok=True)
            with open(jp, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2)
            print(f"Saved JSON report: {jp}")

        # 6. Save CSV report
        paths_to_save_csv = [
            os.path.join(DOWNLOADS_DIR, f"{doc_id}_validation_report.csv"),
            os.path.join(EXPORTS_DIR, f"{doc_id}_validation_report.csv")
        ]
        if doc_id != underscore_id:
            paths_to_save_csv.append(os.path.join(DOWNLOADS_DIR, f"{underscore_id}_validation_report.csv"))
            paths_to_save_csv.append(os.path.join(EXPORTS_DIR, f"{underscore_id}_validation_report.csv"))

        for cp in paths_to_save_csv:
            os.makedirs(os.path.dirname(cp), exist_ok=True)
            with open(cp, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["#", "Status", "Category", "Tag / Identifier", "Sheet", "Validator Description", "BOM Description", "BOM Spec", "Coordinates", "Discrepancy Notes"])
                for idx, it in enumerate(report.get("items", []), start=1):
                    writer.writerow([
                        idx,
                        it.get("status_display") or it.get("status", ""),
                        it.get("category_display") or it.get("category", ""),
                        it.get("tag", ""),
                        it.get("sheet", 1),
                        it.get("validator_description", ""),
                        it.get("bom_description", ""),
                        it.get("bom_spec", ""),
                        it.get("bom_location", ""),
                        it.get("discrepancy_note", "")
                    ])
            print(f"Saved CSV report: {cp}")

        m = report["summary"]
        results[doc_id] = m
        print(f"Summary for {doc_id}:")
        print(f"  - Items In Reference: {m.get('total_validator_items')}")
        print(f"  - Items In BOM:       {m.get('total_bom_items')}")
        print(f"  - Validated & Matched:{m.get('matched_count')} ({m.get('compliance_rate_pct')}%)")
        print(f"  - Missing In BOM:     {m.get('missing_in_bom_count')}")
        print(f"  - Missing In Ref:     {m.get('extra_in_bom_count')}")

    print("\n==========================================")
    print("ALL THREE VALIDATION REPORTS GENERATED SUCCESSFULLY!")
    print("==========================================")
    return results

if __name__ == "__main__":
    run()
