import os
import json
import glob

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOADS_DIR = os.path.join(BASE_DIR, "downloads")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports", "database_ready")

CATEGORY_CONFIG = [
    {
        "key": "valve",
        "category_code": "VALVE",
        "title": "Valve ( \u22c8 )",
        "symbol": "\u22c8",
        "icon": "assets/module_window/Valve Instrument Diagram.svg"
    },
    {
        "key": "motor",
        "category_code": "MOTOR",
        "title": "Equipment / Motor ( \u24c2 )",
        "symbol": "\u24c2",
        "icon": "assets/module_window/Motor Instrument Diagram.svg"
    },
    {
        "key": "instrument",
        "category_code": "INSTRUMENT",
        "title": "Instrument ( \u2b21 )",
        "symbol": "\u2b21",
        "icon": "assets/module_window/Instrument Diagram.svg"
    },
    {
        "key": "notes",
        "category_code": "NOTES",
        "title": "Notes ( ABC )",
        "symbol": "ABC",
        "icon": ""
    }
]

def classify_item(c):
    ctype = str(c.get("characteristic_type") or "OTHER").upper()
    raw = str(c.get("raw_ocr_text") or c.get("cleaned_text") or "").upper()
    assigned = str(c.get("assigned_tag") or "").upper()
    combined = f"{ctype} {raw} {assigned}"

    try:
        from pid_standards_validation import validate_pid_classification
        # DB records can store OCR, cleaned text, and linked tags separately.
        validations = [c.get("standards_validation")] if c.get("standards_validation") else []
        for candidate in (c.get("raw_ocr_text"), c.get("cleaned_text"), c.get("assigned_tag")):
            if candidate:
                validations.append(validate_pid_classification(candidate, {"type": ctype}))
        suggested_categories = [
            str((validation or {}).get("suggested_category") or "").upper()
            for validation in validations
        ]
        if "VALVE_TAG" in suggested_categories:
            return "valve", "Valve ( \\u22c8 )"
        if any(category in {"NOTE", "DRAWING_REFERENCE"} for category in suggested_categories):
            return "notes", "Notes ( ABC )"
    except Exception:
        pass

    # All valves (control valves, manual, check, safety) belong to Valve category per P&ID Standards Section 2
    if "VALVE" in combined or any(k in raw or k in assigned for k in [
        "BAV", "BV", "BFV", "NRV", "CKV", "PSV", "PRV", "GLV", "GAV", "MOV", "SOV", 
        "CV", "FCV", "PCV", "TCV", "LCV", "XV", "SDV", "BDV", "DBV", "PDV", "DV", "HCV", "HV"
    ]):
        return "valve", "Valve ( \u22c8 )"
    elif any(k in combined for k in [
        "MOTOR", "PUMP", "EQUIPMENT", "TANK", "VESSEL", "REACTOR", "HEAT_EXCHANGER",
        "PMP", "TK", "CMP", "BLW", "HEX", "COL", "AG", "MX"
    ]):
        return "motor", "Equipment / Motor ( \u24c2 )"
    elif "INSTRUMENT" in combined or any(k in raw or k in assigned for k in [
        "PIT", "TIT", "FIT", "LIT", "AIT", "PT", "TT", "FT", "LT", "AT", 
        "PI", "TI", "FI", "LI", "PG", "TG", "PSH", "PSL", "TSH", "LSH", "LSL", "RO", "FE"
    ]):
        return "instrument", "Instrument ( \u2b21 )"
    else:
        return "notes", "Notes ( ABC )"

def build_categorized_bom(doc_id=None, page=None, output_json=None, output_csv=None):
    import urllib.parse, re
    # Check if database can be queried directly
    db_docs_data = {}
    try:
        import sys
        if BASE_DIR not in sys.path:
            sys.path.insert(0, BASE_DIR)
        import database
        all_db_docs = database.get_documents_with_counts()
        
        target_docs = all_db_docs
        if doc_id and doc_id != "all":
            raw_id = urllib.parse.unquote(str(doc_id)).strip()
            norm = re.sub(r'[\s_\-\'"]+', '', raw_id.lower().replace(".pdf", ""))
            matched = [
                d for d in all_db_docs
                if re.sub(r'[\s_\-\'"]+', '', d["document_id"].lower().replace(".pdf", "")) == norm or
                   re.sub(r'[\s_\-\'"]+', '', d["drawing_file"].lower().replace(".pdf", "")) == norm or
                   raw_id.lower() in d["document_id"].lower()
            ]
            if matched:
                target_docs = [matched[0]]
            else:
                target_docs = []

        for d in target_docs:
            objs = database.get_document_objects(d["document_id"], sheet_number=page)
            if objs:
                db_docs_data[d["document_id"]] = objs
    except Exception as e:
        print(f"[Warning] BOM DB query fallback: {e}")

    report_files = []
    if not db_docs_data:
        # Collect available inspection reports from filesystem
        if doc_id and doc_id != "all":
            raw_id = urllib.parse.unquote(str(doc_id)).strip()
            norm = re.sub(r'[\s_\-\'"]+', '', raw_id.lower().replace(".pdf", ""))
            candidates = [
                os.path.join(DOWNLOADS_DIR, f"{raw_id}_inspection_report.json"),
                os.path.join(EXPORTS_DIR, f"{raw_id}_ocr_yolo.json"),
                os.path.join(DOWNLOADS_DIR, f"{raw_id}.json")
            ]
            report_files = [p for p in candidates if os.path.exists(p)]
            if not report_files:
                all_files = glob.glob(os.path.join(DOWNLOADS_DIR, "*_inspection_report.json")) + glob.glob(os.path.join(EXPORTS_DIR, "*_ocr_yolo.json"))
                for f in all_files:
                    base = os.path.basename(f).replace("_inspection_report.json", "").replace("_ocr_yolo.json", "")
                    if re.sub(r'[\s_\-\'"]+', '', base.lower()) == norm:
                        report_files.append(f)
                        break
        else:
            report_files = sorted(glob.glob(os.path.join(DOWNLOADS_DIR, "*_inspection_report.json")))
            if not report_files:
                report_files = sorted(glob.glob(os.path.join(EXPORTS_DIR, "*_ocr_yolo.json")))

    global_categories = {
        cfg["title"]: {
            "key": cfg["key"],
            "category_code": cfg["category_code"],
            "title": cfg["title"],
            "symbol": cfg["symbol"],
            "total_count": 0,
            "columns": ["#", "Category", "Diameter/Tag", "Coordinates", "Confidence"],
            "items": []
        }
        for cfg in CATEGORY_CONFIG
    }

    documents_output = []
    total_components = 0

    # Source 1: If populated from DB
    if db_docs_data:
        for cur_doc_id, chars in db_docs_data.items():
            if page is not None:
                chars = [c for c in chars if int(c.get("page_number") or c.get("sheet") or c.get("sheet_number") or 1) == int(page)]

            doc_categories = {
                cfg["title"]: {
                    "key": cfg["key"],
                    "category_code": cfg["category_code"],
                    "title": cfg["title"],
                    "count": 0,
                    "columns": ["#", "Category", "Diameter/Tag", "Coordinates", "Confidence"],
                    "items": []
                }
                for cfg in CATEGORY_CONFIG
            }

            sheet_map = {}
            for idx, c in enumerate(chars):
                s_num = int(c.get("page_number") or c.get("sheet") or c.get("sheet_number") or 1)
                if s_num not in sheet_map:
                    sheet_map[s_num] = {
                        "sheet_number": s_num,
                        "sheet_name": f"Sheet {s_num}",
                        "total_components": 0,
                        "categories": {
                            cfg["title"]: {
                                "key": cfg["key"],
                                "category_code": cfg["category_code"],
                                "title": cfg["title"],
                                "count": 0,
                                "columns": ["#", "Category", "Diameter/Tag", "Coordinates", "Confidence"],
                                "items": []
                            }
                            for cfg in CATEGORY_CONFIG
                        },
                        "components": []
                    }

                b_num = c.get("balloon_number") or c.get("id") or (idx + 1)
                cat_key, cat_title = classify_item(c)
                bbox_info = c.get("bbox") or c.get("bounding_box") or [0, 0, 0, 0]
                if isinstance(bbox_info, dict):
                    bx = int(bbox_info.get("x", 0))
                    by = int(bbox_info.get("y", 0))
                    bw = int(bbox_info.get("width", 0))
                    bh = int(bbox_info.get("height", 0))
                else:
                    bx = int(bbox_info[0]) if len(bbox_info) > 0 else 0
                    by = int(bbox_info[1]) if len(bbox_info) > 1 else 0
                    bw = int(bbox_info[2]) if len(bbox_info) > 2 else 0
                    bh = int(bbox_info[3]) if len(bbox_info) > 3 else 0

                conf = float(c.get("confidence_percent") or c.get("confidence") or 100.0)
                conf_pct = round(conf if conf > 1.0 else conf * 100, 1)

                diam_or_tag = str(c.get("diameter") or c.get("assigned_tag") or c.get("cleaned_text") or c.get("raw_ocr_text") or "—").strip()
                if not diam_or_tag or diam_or_tag == "—":
                    diam_or_tag = str(c.get("characteristic_type") or "—")

                item_record = {
                    "balloon_number": b_num,
                    "category": cat_key.upper(),
                    "category_display": cat_title,
                    "diameter_tag": diam_or_tag,
                    "coordinates": f"({bx}, {by})",
                    "bbox": {
                        "x": bx,
                        "y": by,
                        "width": bw,
                        "height": bh
                    },
                    "confidence": f"{conf_pct}%",
                    "confidence_val": conf_pct,
                    "document_id": cur_doc_id,
                    "sheet_number": s_num
                }
                # Preserve standards evidence and source lineage on the BOM row
                # without changing its established category or display fields.
                item_record["standards_validation"] = c.get("standards_validation")
                item_record["classification_lineage"] = c.get("classification_lineage")
                if not item_record["standards_validation"]:
                    try:
                        from pid_standards_validation import validate_pid_classification
                        item_record["standards_validation"] = validate_pid_classification(
                            diam_or_tag, {"type": c.get("characteristic_type") or cat_key}
                        )
                    except Exception:
                        item_record["standards_validation"] = None
                if not item_record["classification_lineage"]:
                    item_record["classification_lineage"] = {
                        "drawing_file": c.get("drawing_file") or f"{cur_doc_id}.pdf",
                        "pid_number": c.get("pid_number") or cur_doc_id,
                        "page_number": s_num,
                        "balloon_number": b_num,
                        "detection_source": c.get("detection_source") or c.get("source") or "OCR",
                        "raw_text": c.get("raw_ocr_text") or c.get("cleaned_text") or diam_or_tag,
                        "bbox": item_record["bbox"],
                        "matched_rule": (item_record["standards_validation"] or {}).get("rule_id"),
                        "line_number": c.get("line_number"),
                        "line_link_status": "LINKED" if c.get("line_number") else "NOT_LINKED"
                    }

                # Sheet level
                sheet_map[s_num]["categories"][cat_title]["items"].append(item_record)
                sheet_map[s_num]["categories"][cat_title]["count"] += 1
                sheet_map[s_num]["components"].append(item_record)
                sheet_map[s_num]["total_components"] += 1

                # Document level
                doc_categories[cat_title]["items"].append(item_record)
                doc_categories[cat_title]["count"] += 1

                # Global level
                global_categories[cat_title]["items"].append(item_record)
                global_categories[cat_title]["total_count"] += 1
                total_components += 1

            sheets_list = [sheet_map[s] for s in sorted(sheet_map.keys())]
            doc_record = {
                "document_id": cur_doc_id,
                "drawing_file": f"{cur_doc_id}.pdf",
                "total_items": len(chars),
                "sheets": sheets_list,
                "categories": doc_categories
            }
            for s in sheets_list:
                doc_record[f"sheet {s['sheet_number']}"] = s

            documents_output.append(doc_record)

    # Source 2: Filesystem fallback
    else:
        for rpath in report_files:
            cur_doc_id = os.path.basename(rpath).replace("_inspection_report.json", "").replace("_ocr_yolo.json", "")
            with open(rpath, "r", encoding="utf-8") as f:
                data = json.load(f)

            chars = data.get("characteristics") or data.get("detections") or []
            if page is not None:
                chars = [c for c in chars if int(c.get("page_number") or c.get("sheet") or c.get("sheet_number") or 1) == int(page)]

            doc_categories = {
                cfg["title"]: {
                    "key": cfg["key"],
                    "category_code": cfg["category_code"],
                    "title": cfg["title"],
                    "count": 0,
                    "columns": ["#", "Category", "Diameter/Tag", "Coordinates", "Confidence"],
                    "items": []
                }
                for cfg in CATEGORY_CONFIG
            }

            sheet_map = {}
            for idx, c in enumerate(chars):
                s_num = int(c.get("page_number") or c.get("sheet") or c.get("sheet_number") or 1)
                if s_num not in sheet_map:
                    sheet_map[s_num] = {
                        "sheet_number": s_num,
                        "sheet_name": f"Sheet {s_num}",
                        "total_components": 0,
                        "categories": {
                            cfg["title"]: {
                                "key": cfg["key"],
                                "category_code": cfg["category_code"],
                                "title": cfg["title"],
                                "count": 0,
                                "columns": ["#", "Category", "Diameter/Tag", "Coordinates", "Confidence"],
                                "items": []
                            }
                            for cfg in CATEGORY_CONFIG
                        },
                        "components": []
                    }

                b_num = c.get("balloon_number") or c.get("id") or (idx + 1)
                cat_key, cat_title = classify_item(c)
                bbox = c.get("bounding_box") or c.get("bbox") or [0, 0, 0, 0]
                conf = float(c.get("confidence") or 1.0)
                conf_pct = round(conf * 100 if conf <= 1.0 else conf, 1)

                diam_or_tag = str(c.get("diameter") or c.get("assigned_tag") or c.get("cleaned_text") or c.get("raw_ocr_text") or "—").strip()
                if not diam_or_tag or diam_or_tag == "—":
                    diam_or_tag = c.get("characteristic_type") or "—"

                item_record = {
                    "balloon_number": b_num,
                    "category": cat_key.upper(),
                    "category_display": cat_title,
                    "diameter_tag": diam_or_tag,
                    "coordinates": f"({int(bbox[0])}, {int(bbox[1])})",
                    "bbox": {
                        "x": int(bbox[0]) if len(bbox) > 0 else 0,
                        "y": int(bbox[1]) if len(bbox) > 1 else 0,
                        "width": int(bbox[2]) if len(bbox) > 2 else 0,
                        "height": int(bbox[3]) if len(bbox) > 3 else 0
                    },
                    "confidence": f"{conf_pct}%",
                    "confidence_val": conf_pct,
                    "document_id": cur_doc_id,
                    "sheet_number": s_num
                }
                # Keep the database and filesystem BOM paths equally traceable.
                item_record["standards_validation"] = c.get("standards_validation")
                if not item_record["standards_validation"]:
                    try:
                        from pid_standards_validation import validate_pid_classification
                        item_record["standards_validation"] = validate_pid_classification(
                            diam_or_tag, {"type": c.get("characteristic_type") or cat_key}
                        )
                    except Exception:
                        item_record["standards_validation"] = None
                item_record["classification_lineage"] = {
                    "drawing_file": c.get("drawing_file") or f"{cur_doc_id}.pdf",
                    "pid_number": c.get("pid_number") or cur_doc_id,
                    "page_number": s_num,
                    "balloon_number": b_num,
                    "detection_source": c.get("detection_source") or c.get("source") or "OCR",
                    "raw_text": c.get("raw_ocr_text") or c.get("cleaned_text") or diam_or_tag,
                    "bbox": item_record["bbox"],
                    "matched_rule": (item_record["standards_validation"] or {}).get("rule_id"),
                    "line_number": c.get("line_number"),
                    "line_link_status": "LINKED" if c.get("line_number") else "NOT_LINKED"
                }

                # Sheet level
                sheet_map[s_num]["categories"][cat_title]["items"].append(item_record)
                sheet_map[s_num]["categories"][cat_title]["count"] += 1
                sheet_map[s_num]["components"].append(item_record)
                sheet_map[s_num]["total_components"] += 1

                # Document level
                doc_categories[cat_title]["items"].append(item_record)
                doc_categories[cat_title]["count"] += 1

                # Global level
                global_categories[cat_title]["items"].append(item_record)
                global_categories[cat_title]["total_count"] += 1
                total_components += 1

            sheets_list = [sheet_map[s] for s in sorted(sheet_map.keys())]
            doc_record = {
                "document_id": cur_doc_id,
                "drawing_file": f"{cur_doc_id}.pdf",
                "total_items": len(chars),
                "sheets": sheets_list,
                "categories": doc_categories
            }
            for s in sheets_list:
                doc_record[f"sheet {s['sheet_number']}"] = s

            documents_output.append(doc_record)

    result = {
        "total_components": total_components,
        "format_specification": {
            "category_columns": [cfg["title"] for cfg in CATEGORY_CONFIG],
            "item_table_columns": ["#", "Category", "Diameter/Tag", "Coordinates", "Confidence"]
        },
        "categories_summary": {
            title: {
                "category_code": cat["category_code"],
                "title": cat["title"],
                "count": cat["total_count"]
            }
            for title, cat in global_categories.items()
        },
        "categories": global_categories,
        "documents": documents_output
    }

    # Generate CSV lines
    csv_lines = ["Document ID,Sheet,#,Category,Diameter/Tag,Coordinates,Confidence"]
    for doc in documents_output:
        for cat_title, cat_data in doc["categories"].items():
            for item in cat_data["items"]:
                safe_tag = f'"{item["diameter_tag"]}"' if (',' in item["diameter_tag"] or '"' in item["diameter_tag"]) else item["diameter_tag"]
                csv_lines.append(f'{doc["document_id"]},{item["sheet_number"]},{item["balloon_number"]},{item["category"]},{safe_tag},{item["coordinates"]},{item["confidence"]}')
    csv_text = "\n".join(csv_lines) + "\n"

    target_json = output_json or (os.path.join(EXPORTS_DIR, "bill_of_materials_all.json") if not doc_id else None)
    if target_json:
        os.makedirs(os.path.dirname(os.path.abspath(target_json)), exist_ok=True)
        with open(target_json, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

    target_csv = output_csv or (os.path.join(EXPORTS_DIR, "bill_of_materials_all.csv") if not doc_id else None)
    if target_csv:
        os.makedirs(os.path.dirname(os.path.abspath(target_csv)), exist_ok=True)
        with open(target_csv, "w", encoding="utf-8") as f:
            f.write(csv_text)

    return result, csv_text

if __name__ == "__main__":
    res, csv_out = build_categorized_bom()
    print(f"Successfully generated bill_of_materials_all.json and bill_of_materials_all.csv with {res['total_components']} components!")
