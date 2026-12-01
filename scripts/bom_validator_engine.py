"""
OptiMES P&ID - Bill of Materials (BOM) & Validator Sheet Cross-Verification Engine
Compares two documents (CSV or JSON):
  1. Validator Sheet (Instrument schedule, Valve list, Line list, Equipment index)
  2. Bill of Material Datasheet (BOM extracted from drawing or uploaded CSV/JSON)

Checks whether the Bill of Material contains all validator items (instruments, tags, valves, piping, equipment).
Identifies:
  - MATCHED: Present in both with matching tag and category.
  - MISSING_IN_BOM: Listed in validator sheet but not found in the BOM.
  - EXTRA_IN_BOM: Present in BOM but not listed in the validator sheet.
  - ATTRIBUTE_MISMATCH: Present in both but with category/spec discrepancy.
"""

import os
import sys
import json
import csv
import io
import re
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOADS_DIR = os.path.join(BASE_DIR, "downloads")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports", "database_ready")


def normalize_tag(tag: str) -> str:
    """Normalize engineering tag string for robust comparison (e.g., 'BAV-01-1001' -> 'BAV011001')."""
    if not tag:
        return ""
    clean = str(tag).strip().upper()
    # Remove surrounding quotes, whitespace, and special formatting
    clean = re.sub(r"^[#\s]+", "", clean)
    # Standardize hyphen/space separators
    normalized = re.sub(r"[\s\-_.:/]+", "", clean)
    return normalized


def classify_category_heuristic(text: str, default_cat: str = "OTHER") -> str:
    """Classify component category into standard ISA-5.1 buckets: VALVE, INSTRUMENT, PIPING, MOTOR, EQUIPMENT, OTHER."""
    upper = (text or "").strip().upper()
    if not upper:
        return default_cat.upper()

    if upper in ["VALVE", "INSTRUMENT", "PIPING", "LINE", "MOTOR", "EQUIPMENT", "PUMP", "TANK"]:
        if upper in ["LINE", "PIPE"]:
            return "PIPING"
        if upper in ["PUMP", "TANK"]:
            return "EQUIPMENT"
        return upper

    # Valve prefixes & keywords
    valve_patterns = [
        r"^(?:BAV|BFV|GV|GLV|CV|FCV|PCV|TCV|LCV|PRV|PSV|SOV|XV|HV|NV|BV|CKV|NRV|BALL\s*VALVE|BUTTERFLY\s*VALVE|GATE\s*VALVE|GLOBE\s*VALVE|CHECK\s*VALVE|CONTROL\s*VALVE)",
        r"\bVALVE\b", r"\bVALVES\b"
    ]
    for p in valve_patterns:
        if re.search(p, upper):
            return "VALVE"

    # Instrument prefixes & keywords
    inst_patterns = [
        r"^(?:PI|PT|PIT|TI|TT|TIT|FI|FT|FIT|FQI|LI|LT|LIT|LG|AI|AT|AIT|SI|ST|SIT|XI|XT|PDIT|PDI|TE|FE|PE|LE)\b",
        r"\b(?:INSTRUMENT|INSTRUMENTS|TRANSMITTER|INDICATOR|GAUGE|RECORDER|SENSOR|ELEMENT|CONTROLLER)\b"
    ]
    for p in inst_patterns:
        if re.search(p, upper):
            return "INSTRUMENT"

    # Piping & line callout patterns
    if re.search(r"^\d{1,4}\s*[\"-]?\s*[A-Z0-9]+-[A-Z0-9]+-[A-Z0-9]+", upper) or re.search(r"\b(?:LINE|PIPING|PIPE|SCH|NB|DN)\b", upper):
        return "PIPING"

    # Motor / Pump / Equipment
    if re.search(r"^(?:M|MOT|MOTOR)[\s\-]*\d+", upper) or "MOTOR" in upper:
        return "MOTOR"
    if re.search(r"^(?:P|PMP|PUMP|TK|TANK|HEX|VESSEL|REACT|REACTOR|BLOWER|COMPRESSOR)[\s\-]*\d+", upper) or any(k in upper for k in ["PUMP", "TANK", "VESSEL", "EXCHANGER"]):
        return "EQUIPMENT"

    return default_cat.upper()


def parse_sheet_content(content_bytes: bytes, filename: str) -> List[Dict[str, Any]]:
    """Parse CSV or JSON bytes into standardized component records."""
    records = []
    fname_lower = filename.lower()

    if fname_lower.endswith(".json"):
        try:
            data = json.loads(content_bytes.decode("utf-8", errors="replace"))
            # Case A: Exported separated BOM format with yolo_detections or ocr_tags or items
            if isinstance(data, dict):
                # Check for fused_associations & ocr_tags
                if "fused_associations" in data:
                    for f in data.get("fused_associations", []):
                        t = f.get("tag_text") or f.get("canonical_name") or f.get("tag_id") or ""
                        if t and str(t).strip() != "—":
                            records.append({
                                "tag": str(t).strip(),
                                "category": f.get("component_category") or f.get("symbol_type") or "VALVE",
                                "description": f.get("description") or f.get("canonical_name") or "",
                                "spec": f.get("spec") or "",
                                "location": f"({f.get('symbol_center', {}).get('x', '')}, {f.get('symbol_center', {}).get('y', '')})",
                                "sheet": int(f.get("sheet", 1)),
                                "source_section": "FUSED_ASSOCIATIONS"
                            })
                    for o in data.get("ocr_tags", []):
                        t = o.get("tag") or ""
                        if t and len(str(t).strip()) >= 2:
                            records.append({
                                "tag": str(t).strip(),
                                "category": o.get("category") or "TAG",
                                "description": "",
                                "spec": "",
                                "location": o.get("coordinates", ""),
                                "sheet": int(o.get("sheet", 1)),
                                "source_section": "OCR_TAGS"
                            })
                elif "bill_of_material" in data:
                    bom_sec = data["bill_of_material"]
                    # Extract from tagged_together
                    for item in bom_sec.get("tagged_together", {}).get("items", []):
                        records.append({
                            "tag": item.get("tag") or item.get("canonical_tag") or item.get("assigned_tag") or "",
                            "category": item.get("category") or "VALVE",
                            "description": item.get("description") or item.get("canonical_description") or "",
                            "spec": item.get("diameter") or item.get("spec") or "",
                            "location": item.get("coordinates") or "",
                            "source_section": "TAGGED_TOGETHER"
                        })
                    # Extract from extracted_by_ocr
                    for item in bom_sec.get("extracted_by_ocr", {}).get("items", []):
                        records.append({
                            "tag": item.get("tag") or item.get("text") or "",
                            "category": item.get("category") or "OCR_TAG",
                            "description": item.get("description") or "",
                            "spec": item.get("spec") or "",
                            "location": item.get("coordinates") or "",
                            "source_section": "OCR_TAGS"
                        })
                    # Extract from extracted_by_yolo
                    for item in bom_sec.get("extracted_by_yolo", {}).get("items", []):
                        records.append({
                            "tag": item.get("symbol_name") or f"YOLO_VALVE_{item.get('balloon_number', '')}",
                            "category": item.get("category") or "VALVE",
                            "description": item.get("description") or "Physical Valve Symbol",
                            "spec": item.get("spec") or "",
                            "location": item.get("coordinates") or "",
                            "source_section": "YOLO_SYMBOLS"
                        })
                elif "characteristics" in data:
                    for c in data["characteristics"]:
                        raw_tag = c.get("cleaned_text") or c.get("raw_ocr_text") or c.get("notes") or ""
                        cat = c.get("characteristic_type") or classify_category_heuristic(raw_tag)
                        records.append({
                            "tag": raw_tag,
                            "category": cat,
                            "description": c.get("notes") or "",
                            "spec": c.get("diameter") or "",
                            "location": f"({c.get('balloon_center', {}).get('x', '')}, {c.get('balloon_center', {}).get('y', '')})",
                            "source_section": "CHARACTERISTICS"
                        })
                elif "items" in data:
                    for it in data["items"]:
                        records.append({
                            "tag": it.get("tag") or it.get("name") or it.get("item") or it.get("id") or "",
                            "category": it.get("category") or classify_category_heuristic(it.get("tag") or ""),
                            "description": it.get("description") or it.get("desc") or "",
                            "spec": it.get("spec") or it.get("size") or "",
                            "location": str(it.get("location") or it.get("coordinates") or ""),
                            "source_section": "ITEMS"
                        })
                else:
                    # Generic dictionary keys
                    for k, val in data.items():
                        if isinstance(val, list):
                            for v in val:
                                if isinstance(v, dict):
                                    t = v.get("tag") or v.get("name") or v.get("id") or str(v)
                                    records.append({
                                        "tag": str(t),
                                        "category": v.get("category") or classify_category_heuristic(str(t)),
                                        "description": v.get("description") or "",
                                        "spec": v.get("spec") or "",
                                        "location": "",
                                        "source_section": k
                                    })
            elif isinstance(data, list):
                for it in data:
                    if isinstance(it, dict):
                        t = it.get("tag") or it.get("name") or it.get("item") or it.get("id") or ""
                        records.append({
                            "tag": str(t),
                            "category": it.get("category") or classify_category_heuristic(str(t)),
                            "description": it.get("description") or it.get("desc") or "",
                            "spec": it.get("spec") or it.get("size") or "",
                            "location": str(it.get("location") or it.get("coordinates") or ""),
                            "source_section": "LIST"
                        })
                    else:
                        records.append({
                            "tag": str(it),
                            "category": classify_category_heuristic(str(it)),
                            "description": "",
                            "spec": "",
                            "location": "",
                            "source_section": "LIST"
                        })
        except Exception as e:
            print(f"[Parse JSON Error] {e}")

    elif fname_lower.endswith(".csv"):
        try:
            text = content_bytes.decode("utf-8", errors="replace")
            reader = csv.reader(io.StringIO(text))
            rows = list(reader)
            if not rows:
                return []

            header = [h.strip().lower() for h in rows[0]]
            # Find column indices with exact/prioritized matching to avoid substring collision (e.g., 'confidence' matching 'id')
            tag_idx = -1
            cat_idx = -1
            desc_idx = -1
            spec_idx = -1
            coord_idx = -1
            sheet_idx = -1
            doc_idx = -1
            conf_idx = -1
            num_idx = -1
            yolo_balloon_idx = -1
            ocr_balloon_idx = -1

            for i, col in enumerate(header):
                c = col.strip().lower()
                if c in ["ocr extrated", "ocr extracted", "diameter/tag", "tag / component name", "tag/component name", "tag_text", "tag_id", "canonical_name", "tag", "tag name", "tag no", "tag number", "tag/component", "symbol_tag", "tag id", "ocr tag"]:
                    tag_idx = i
                elif c in ["yolo extrated", "yolo extracted", "category", "type", "class", "section", "symbol_type", "component_category"]:
                    cat_idx = i
                elif c in ["description", "canonical description", "name", "desc", "notes", "legend"]:
                    desc_idx = i
                elif c in ["size/spec", "spec", "diameter", "size", "rating", "piping spec"]:
                    spec_idx = i
                elif c in ["yolo location", "ocr location", "coordinates", "coord", "location", "x, y", "symbol_bbox"]:
                    if coord_idx == -1 or "yolo" in c:
                        coord_idx = i
                elif c in ["sheet", "page"]:
                    sheet_idx = i
                elif c in ["document id", "document_id", "doc_id", "doc id"]:
                    doc_idx = i
                elif c in ["confidence yolo", "confident ocr", "confidence ocr", "confidence", "conf"]:
                    conf_idx = i
                elif c in ["yolo ballown no", "yolo balloon no", "balloon yolo"]:
                    yolo_balloon_idx = i
                elif c in ["ocr ballown no", "ocr balloon no", "balloon ocr"]:
                    ocr_balloon_idx = i
                elif c in ["#", "no", "item", "group"]:
                    num_idx = i

            # Fallback for tag_idx: find column with 'tag' or 'extrated' or 'component' or 'identifier'
            if tag_idx == -1:
                for i, col in enumerate(header):
                    c = col.strip().lower()
                    if i in [doc_idx, conf_idx, sheet_idx, cat_idx, coord_idx, num_idx, yolo_balloon_idx, ocr_balloon_idx]:
                        continue
                    if any(sub in c for sub in ["extrated", "extracted", "diameter", "tag", "component", "identifier"]):
                        tag_idx = i
                        break

            if tag_idx == -1:
                tag_idx = 0

            def recombine_unquoted_coords(row_cells):
                new_row = []
                idx = 0
                while idx < len(row_cells):
                    val = row_cells[idx]
                    if val.strip().startswith("(") and not val.strip().endswith(")") and (idx + 1 < len(row_cells)) and val.strip().count("(") > val.strip().count(")"):
                        combined = f"{val.strip()},{row_cells[idx+1].strip()}"
                        new_row.append(combined)
                        idx += 2
                    else:
                        new_row.append(val)
                        idx += 1
                return new_row

            for row_idx, raw_r in enumerate(rows[1:], start=1):
                if not raw_r or not any(c.strip() for c in raw_r):
                    continue
                r = recombine_unquoted_coords(raw_r)

                raw_tag = r[tag_idx].strip() if tag_idx < len(r) else ""
                yolo_b = r[yolo_balloon_idx].strip() if (yolo_balloon_idx != -1 and yolo_balloon_idx < len(r)) else ""
                ocr_b = r[ocr_balloon_idx].strip() if (ocr_balloon_idx != -1 and ocr_balloon_idx < len(r)) else ""
                balloon_num = yolo_b or ocr_b or (r[num_idx].strip() if (num_idx != -1 and num_idx < len(r)) else f"#{row_idx}")

                cat_val = r[cat_idx].strip() if (cat_idx != -1 and cat_idx < len(r)) else ""
                if not cat_val:
                    cat_val = classify_category_heuristic(raw_tag)

                desc_val = r[desc_idx].strip() if (desc_idx != -1 and desc_idx < len(r)) else ""
                spec_val = r[spec_idx].strip() if (spec_idx != -1 and spec_idx < len(r)) else ""
                coord_val = r[coord_idx].strip() if (coord_idx != -1 and coord_idx < len(r)) else ""
                sheet_val = r[sheet_idx].strip() if (sheet_idx != -1 and sheet_idx < len(r)) else "1"
                sheet_num = int(sheet_val) if sheet_val.isdigit() else 1

                is_unmapped = (not raw_tag or "unmapped" in raw_tag.lower() or raw_tag in ["—", "-", "N/A"])
                if is_unmapped:
                    b_clean = re.sub(r"^[#\s]+", "", balloon_num)
                    display_tag = f"{cat_val.upper()} #{b_clean} (Unmapped)"
                    records.append({
                        "tag": display_tag,
                        "raw_tag": raw_tag,
                        "balloon_no": balloon_num,
                        "is_unmapped": True,
                        "category": cat_val.upper(),
                        "description": f"Physical {cat_val.title()} symbol detected (Balloon {balloon_num}) with no OCR tag found",
                        "spec": spec_val,
                        "location": coord_val,
                        "sheet": sheet_num,
                        "source_section": "CSV_ROW"
                    })
                else:
                    tag_val = re.sub(r"\s*-\s*", "-", raw_tag)
                    if not desc_val:
                        desc_val = f"Component {tag_val} (Balloon {balloon_num})"
                    records.append({
                        "tag": tag_val,
                        "raw_tag": raw_tag,
                        "balloon_no": balloon_num,
                        "is_unmapped": False,
                        "category": cat_val.upper(),
                        "description": desc_val,
                        "spec": spec_val,
                        "location": coord_val,
                        "sheet": sheet_num,
                        "source_section": "CSV_ROW"
                    })
        except Exception as e:
            print(f"[Parse CSV Error] {e}")

    # Deduplicate by normalized tag while retaining rich descriptions
    seen = {}
    deduped = []
    for rec in records:
        if rec.get("is_unmapped"):
            key = f"UNMAPPED_{rec.get('sheet', 1)}_{rec.get('balloon_no', '')}_{rec.get('location', '')}"
            if key not in seen:
                seen[key] = rec
                deduped.append(rec)
            continue

        norm = normalize_tag(rec["tag"])
        if not norm or len(norm) < 2:
            continue
        key = f"{norm}_{rec.get('sheet', 1)}_{rec.get('balloon_no', '')}_{rec.get('location', '')}" if rec.get('balloon_no') or rec.get('location') else norm
        if key not in seen:
            seen[key] = rec
            deduped.append(rec)
        else:
            if not seen[key]["description"] and rec["description"]:
                seen[key]["description"] = rec["description"]
            if not seen[key]["spec"] and rec["spec"]:
                seen[key]["spec"] = rec["spec"]

    return deduped


def format_display_category(cat: str) -> str:
    """Format category into user-facing Tag label (e.g., 'Valve Tag')."""
    cat_upper = (cat or "").strip().upper()
    if "VALVE" in cat_upper:
        return "Valve Tag"
    if "INSTRUMENT" in cat_upper:
        return "Instrument Tag"
    if "MOTOR" in cat_upper:
        return "Motor Tag"
    if "EQUIPMENT" in cat_upper or "PUMP" in cat_upper:
        return "Equipment Tag"
    if "PIPE" in cat_upper or "PIPING" in cat_upper or "LINE" in cat_upper:
        return "Piping Tag"
    if "NOTE" in cat_upper:
        return "Note Tag"
    return f"{cat_upper.title()} Tag" if cat_upper else "Valve Tag"


def compare_validator_and_bom(
    validator_records: List[Dict[str, Any]],
    bom_records: List[Dict[str, Any]],
    validator_filename: str = "validator_sheet.csv",
    bom_filename: str = "bill_of_materials.csv",
    doc_id: str = "P&ID_Document",
    sheet_filter: Optional[Any] = None
) -> Dict[str, Any]:
    """Execute deep cross-reconciliation between Validator Sheet and Bill of Material Datasheet."""

    # Sheet filtering if specified
    active_sheet = None
    if sheet_filter is not None and str(sheet_filter).strip().upper() not in ["ALL", "NONE", ""]:
        try:
            active_sheet = int(sheet_filter)
        except Exception:
            active_sheet = None

    if active_sheet is not None:
        val_records = [v for v in validator_records if int(v.get("sheet", 1)) == active_sheet]
        b_records = [b for b in bom_records if int(b.get("sheet", 1)) == active_sheet]
    else:
        val_records = list(validator_records)
        b_records = list(bom_records)

    # Build BOM lookup table by normalized tag
    bom_lookup: Dict[str, Dict[str, Any]] = {}
    for b in b_records:
        norm = normalize_tag(b["tag"])
        if norm:
            bom_lookup[norm] = b

    # Build Validator lookup table by normalized tag
    val_lookup: Dict[str, Dict[str, Any]] = {}
    for v in val_records:
        norm = normalize_tag(v["tag"])
        if norm:
            val_lookup[norm] = v

    matched_items = []
    missing_in_bom = []
    discrepancy_items = []
    extra_in_bom = []

    # 1. Check each validator item against BOM
    for v in val_records:
        item_sheet = int(v.get("sheet", 1))

        if v.get("is_unmapped"):
            v_cat = classify_category_heuristic(v.get("category", "") or "VALVE")
            missing_in_bom.append({
                "tag": v["tag"],
                "normalized_tag": "",
                "status": "MISSING_IN_BOM",
                "status_display": "Missing in BOM",
                "category": v_cat,
                "category_display": format_display_category(v_cat),
                "bom_category": "NOT_FOUND",
                "sheet": item_sheet,
                "validator_description": v.get("description", ""),
                "bom_description": "Unmapped component (No drawing tag in BOM)",
                "validator_spec": v.get("spec", ""),
                "bom_spec": "—",
                "bom_location": v.get("location", "—"),
                "discrepancy_note": f"Critical: Physical {v_cat.lower()} detected on sheet {item_sheet} (Balloon {v.get('balloon_no', '')}) without tag callout in Bill of Material"
            })
            continue

        v_norm = normalize_tag(v["tag"])
        if not v_norm:
            continue

        if v_norm in bom_lookup:
            b_match = bom_lookup[v_norm]
            # Check for attribute or category discrepancies
            v_cat = classify_category_heuristic(v.get("category", "") or v["tag"])
            b_cat = classify_category_heuristic(b_match.get("category", "") or b_match["tag"])

            is_mismatch = (v_cat != b_cat and v_cat != "OTHER" and b_cat != "OTHER")
            discrepancy_note = ""
            if is_mismatch:
                discrepancy_note = f"Category mismatch: Validator indicates '{v_cat}' but BOM lists '{b_cat}'"

            item_entry = {
                "tag": v["tag"],
                "normalized_tag": v_norm,
                "status": "ATTRIBUTE_DISCREPANCY" if is_mismatch else "MATCHED",
                "status_display": "Discrepancy in BOM" if is_mismatch else "Validated & Matched",
                "category": v_cat,
                "category_display": format_display_category(v_cat),
                "bom_category": b_cat,
                "sheet": item_sheet,
                "validator_description": v.get("description", ""),
                "bom_description": b_match.get("description", ""),
                "validator_spec": v.get("spec", ""),
                "bom_spec": b_match.get("spec", ""),
                "bom_location": b_match.get("location", "") or v.get("location", ""),
                "discrepancy_note": discrepancy_note
            }
            if is_mismatch:
                discrepancy_items.append(item_entry)
            else:
                matched_items.append(item_entry)
        else:
            # Missing in Bill of Material
            v_cat = classify_category_heuristic(v.get("category", "") or v["tag"])
            missing_in_bom.append({
                "tag": v["tag"],
                "normalized_tag": v_norm,
                "status": "MISSING_IN_BOM",
                "status_display": "Missing in BOM",
                "category": v_cat,
                "category_display": format_display_category(v_cat),
                "bom_category": "NOT_FOUND",
                "sheet": item_sheet,
                "validator_description": v.get("description", ""),
                "bom_description": "Item absent from Bill of Material",
                "validator_spec": v.get("spec", ""),
                "bom_spec": "—",
                "bom_location": v.get("location", "—"),
                "discrepancy_note": f"Critical: Tag '{v['tag']}' required by validation reference but absent in Bill of Material"
            })

    # 2. Check for extra items in BOM not listed in validator sheet
    for b in b_records:
        b_norm = normalize_tag(b["tag"])
        if not b_norm:
            continue
        if b_norm not in val_lookup:
            b_cat = classify_category_heuristic(b.get("category", "") or b["tag"])
            extra_in_bom.append({
                "tag": b["tag"],
                "normalized_tag": b_norm,
                "status": "EXTRA_IN_BOM",
                "status_display": "Missing in Reference",
                "category": b_cat,
                "category_display": format_display_category(b_cat),
                "bom_category": b_cat,
                "sheet": int(b.get("sheet", 1)),
                "validator_description": "Unlisted in Validator Sheet",
                "bom_description": b.get("description", ""),
                "validator_spec": "—",
                "bom_spec": b.get("spec", ""),
                "bom_location": b.get("location", ""),
                "discrepancy_note": "Unscheduled: Found in Bill of Material / Drawing, but not present in Validator Sheet"
            })

    # 3. Compute Summary Metrics & Category Breakdowns
    total_validator = len(val_records)
    total_bom = len(b_records)
    total_matched = len(matched_items)
    total_missing = len(missing_in_bom)
    total_extra = len(extra_in_bom)
    total_discrepancies = len(discrepancy_items)

    compliance_rate = round((total_matched / max(total_validator, 1)) * 100, 1)

    # Category breakdowns for Validator items
    category_counts = {
        "VALVE": {"validator": 0, "matched": 0, "missing": 0},
        "INSTRUMENT": {"validator": 0, "matched": 0, "missing": 0},
        "PIPING": {"validator": 0, "matched": 0, "missing": 0},
        "MOTOR": {"validator": 0, "matched": 0, "missing": 0},
        "EQUIPMENT": {"validator": 0, "matched": 0, "missing": 0},
        "OTHER": {"validator": 0, "matched": 0, "missing": 0}
    }
    for item in validator_records:
        cat = classify_category_heuristic(item.get("category", "") or item["tag"])
        if cat in category_counts:
            category_counts[cat]["validator"] += 1
    for item in matched_items:
        cat = item["category"]
        if cat in category_counts:
            category_counts[cat]["matched"] += 1
    for item in missing_in_bom:
        cat = item["category"]
        if cat in category_counts:
            category_counts[cat]["missing"] += 1

    # Consolidated list for the table view
    all_table_items = []
    # Order: Missing first (highest priority), then Discrepancies, then Extra, then Matched
    for item in missing_in_bom:
        all_table_items.append(item)
    for item in discrepancy_items:
        all_table_items.append(item)
    for item in extra_in_bom:
        all_table_items.append(item)
    for item in matched_items:
        all_table_items.append(item)

    summary_data = {
        "total_validator_items": total_validator,
        "total_bom_items": total_bom,
        "matched_count": total_matched,
        "missing_in_bom_count": total_missing,
        "extra_in_bom_count": total_extra,
        "attribute_discrepancy_count": total_discrepancies,
        "compliance_rate_pct": compliance_rate,
        "overall_status": "COMPLIANT" if (total_missing == 0 and total_discrepancies == 0) else "DISCREPANCIES_DETECTED"
    }

    metadata_data = {
        "report_id": f"VR-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "document_id": doc_id,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "validator_filename": validator_filename,
        "bom_filename": bom_filename
    }

    report = {
        **metadata_data,
        "metadata": metadata_data,
        "summary": summary_data,
        "metrics": summary_data,
        "category_breakdown": category_counts,
        "items": all_table_items,
        "reconciliation_items": all_table_items
    }

    return report


def get_default_pid_bom_records(doc_id: str) -> List[Dict[str, Any]]:
    """Fetch existing BOM records for a P&ID document from exports or inspection report."""
    clean_id = (doc_id or "Mam's_PID").strip()
    variants = [clean_id]
    if "'" in clean_id:
        variants.append(clean_id.replace("'", "_"))
    if "_" in clean_id:
        variants.append(clean_id.replace("_", "'"))

    records = []
    seen = set()

    # 1. Search for separated BOM JSON exports
    for vid in variants:
        sep_json = os.path.join(EXPORTS_DIR, f"{vid}_bom_separated.json")
        if os.path.exists(sep_json):
            try:
                with open(sep_json, "rb") as f:
                    for r in parse_sheet_content(f.read(), f"{vid}_bom_separated.json"):
                        n = normalize_tag(r.get("tag", ""))
                        if n and n not in seen:
                            seen.add(n)
                            records.append(r)
            except Exception as e:
                print(f"[get_default_pid_bom_records] Error reading {sep_json}: {e}")

    # 2. Merge inspection report JSON (full characteristics and tags)
    for vid in variants:
        insp_json = os.path.join(DOWNLOADS_DIR, f"{vid}_inspection_report.json")
        if os.path.exists(insp_json):
            try:
                with open(insp_json, "rb") as f:
                    for r in parse_sheet_content(f.read(), f"{vid}_inspection_report.json"):
                        n = normalize_tag(r.get("tag", ""))
                        if n and n not in seen:
                            seen.add(n)
                            records.append(r)
            except Exception as e:
                print(f"[get_default_pid_bom_records] Error reading {insp_json}: {e}")

    if records:
        return records

    # 3. Check for CSV format
    for vid in variants:
        sep_csv = os.path.join(EXPORTS_DIR, f"{vid}_bom_separated.csv")
        if os.path.exists(sep_csv):
            with open(sep_csv, "rb") as f:
                return parse_sheet_content(f.read(), f"{vid}_bom_separated.csv")

    # Fallback to Mam's_PID
    fallback = os.path.join(EXPORTS_DIR, "Mam's_PID_bom_separated.json")
    if os.path.exists(fallback):
        with open(fallback, "rb") as f:
            return parse_sheet_content(f.read(), "Mam's_PID_bom_separated.json")

    return []
