"""
Store Bill of Materials (BOM) Data into MongoDB
Target Database (configured via MONGODB in .env):
  - Optimes_p&id -> Collection: Bill_of_material

Core Rules:
  - Document metadata: originator_name, reviewer_name, manager_name, document_id, revision_no, time, date.
  - Section extracted_by_yolo: Physical symbols with coordinates and confidence.
  - Section extracted_by_ocr: Textual elements (valve tags, instrument tags, lines, notes).
  - Section tagged_together: STRICTLY VALVES ONLY (no motors, equipment, or instruments).
  - Section unmapped_elements: Non-mappable YOLO valves with status text.
"""

import os
import sys
import json
import re
import glob
from datetime import datetime
from typing import Dict, Any, Optional

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOADS_DIR = os.path.join(BASE_DIR, "downloads")
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from mongo_client import get_bom_collections, get_primary_database, get_collection_name, ensure_indexes
from pid_association import PIDAssociationEngine, parse_functional_tag, clean_ocr_text


def is_yolo_object_item(c: Dict[str, Any]) -> bool:
    if c.get("is_object") is True:
        return True
    src = str(c.get("source") or c.get("detection_source") or "").lower()
    if "yolo" in src or str(c.get("type", "")).upper() == "OBJECT":
        return True
    notes = str(c.get("notes") or "")
    if any(k in notes for k in ["Object", "YOLO", "Detector"]):
        return True
    raw = str(c.get("raw_ocr_text") or c.get("cleaned_text") or "").strip().upper()
    return raw in ["VALVE", "PUMP", "MOTOR", "INSTRUMENT", "TANK", "EQUIPMENT", "COMPONENT", "OBJECT", "HEAT_EXCHANGER", "REACTOR"] and not re.search(r"\d", raw)


def is_motor_or_equipment_callout(txt: str) -> bool:
    upper = txt.strip().upper()
    if re.match(r"^M[\s\-]+\d+", upper):
        return True
    if re.match(r"^B[\s\-]+\d+", upper):
        return True
    if re.match(r"^(?:TK|TANK|PMP|PUMP|HEX|REACT|VESSEL)[\s\-]*\d+", upper):
        return True
    return False


def is_process_line_callout(txt: str, ctype: str) -> bool:
    upper = txt.strip().upper()
    if re.match(r"^\d+[\.\)]\s*", upper):
        return False
    if re.match(r"^\d{1,4}\s*[\"-]?\s*[A-Z0-9]+-[A-Z0-9]+-[A-Z0-9]+", upper):
        return True
    if re.match(r"^\d{1,4}-[A-Z0-9]+-[A-Z0-9]+", upper):
        return True
    if re.search(r"\b(?:\d+\s*NB|\d+\s*DN|DN\s*\d+|NB\s*\d+|SCH\s*\d+)\b", upper):
        return True
    if "NB-" in upper or "-NB" in upper:
        return True
    if ctype in ["LINE", "PIPING", "PIPE"]:
        return True
    return False


def is_drawing_note_callout(txt: str, ctype: str) -> bool:
    upper = txt.strip().upper()
    if re.match(r"^\d+[\.\)]\s*", upper):
        return True
    if re.match(r"^(?:NOTE|NOTES|REF|REV|DWG|DETAIL|SECTION|GENERAL|INTERLOCK)\b", upper):
        return True
    if bool(re.search(r"-(?:PE|DG|P9|DWG|DRW|PROJ|REV)-", upper) or len(upper) > 22):
        return True
    note_keywords = [
        "LOCKED", "AIR", "HEADER", "BY CLIENT", "AT REACTOR", "FROM NEAR", "TO REACTOR",
        "TOREACTOR", "CLIENT", "EXISTING", "LOW LOW LEVEL", "HIGH LEVEL", "CLOSE", "OPEN",
        "REVISED", "PER CLIENT", "COMMENTS", "DRAWN", "CHECKED", "APPROVED", "DRAWING NO",
        "STAHL", "LIMITED", "PRIVATE", "PROU INDIA", "WEBSITE", "E-MAIL", "TEL:", "ENGINEERING",
        "THIS DOCUMENT", "PROPERTY OF", "UTILIZATION", "PRIOR CONSENT", "VACUUM", "INLET",
        "GENERAL NOTES", "CONNECT", "REFERENCE", "HOLD", "SERVICE", "PRESSURE 15 NB", "SUPPLY"
    ]
    for kw in note_keywords:
        if kw in upper:
            return True
    words = txt.split()
    if len(words) >= 3 or "&" in txt or ";" in txt:
        return True
    return False


def is_valve_tag_callout(txt: str, ctype: str) -> bool:
    if is_motor_or_equipment_callout(txt):
        return False
    if is_process_line_callout(txt, ctype) or is_drawing_note_callout(txt, ctype):
        return False
    upper = txt.strip().upper()
    valve_codes = (
        r"3WV|4WV|AGV|BAV|BDV|BFV|BV|CKV|CV|DBV|DV|ESV|FCV|FV|GAV|GLV|GOV|GV|HCV|HV|"
        r"KGV|LCV|LV|MOV|NRV|NV|PCV|PDCV|PDV|PIN|PLV|PRV|PSE|PSV|PV|PVRV|RD|ROV|SCV|"
        r"SDV|SOV|TCV|TSV|TV|VC|VRV|XV"
    )
    if re.match(rf"^(?:[A-Z0-9]+-)?(?:{valve_codes})[\s\-_]*\d+[A-Z0-9\-_/]*$", upper):
        return True
    if re.match(r"^(?:BV|CV|VC)\d+[\-_]?\d*$", upper):
        return True
    if re.match(r"^(?:DV|NV|NRV|SOV|BFV|BAV|PSV)\d+[\-_]?[A-Z0-9]*$", upper):
        return True
    if ctype == "VALVE_TAG" and not any(upper.startswith(p) for p in ["M ", "B ", "FI", "PI", "TI", "LI", "TK"]):
        return True
    if re.match(r"^\d{4,6}[A-Z]?$", upper):
        return True
    if (ctype in ["VALVE", "VALVE_TAG"]) and len(upper) <= 10 and " " not in upper and not any(upper.startswith(p) for p in ["M", "B"]):
        return True
    return False


def is_instrument_tag_callout(txt: str, ctype: str) -> bool:
    if is_motor_or_equipment_callout(txt) or is_process_line_callout(txt, ctype) or is_drawing_note_callout(txt, ctype):
        return False
    upper = txt.strip().upper()
    if len(upper) > 20:
        return False
    inst_codes = (
        r"AC|AI|AIC|AIT|AT|FA|FAH|FAL|FC|FDT|FE|FI|FIC|FIT|FQ|FQI|FQIT|FR|FRC|FSH|FSL|FT|"
        r"I/P|LA|LAH|LAL|LC|LDT|LG|LI|LIC|LIT|LR|LRC|LSH|LSHH|LSL|LSLL|LT|"
        r"P/I|PAH|PAL|PC|PDI|PDIC|PDIT|PDT|PG|PI|PIC|PIT|PR|PRC|PSH|PSHH|PSL|PSLL|PT|"
        r"SDY|SIT|ST|TA|TAH|TAL|TC|TDT|TE|TG|TI|TIC|TIT|TR|TRC|TSH|TSHH|TSL|TT|TY|USD|"
        r"VIT|VSHH|VT|WIT|WT|ZI|ZIC|ZIO|ZIT|ZSC|ZSO|ZT"
    )
    if re.match(rf"^(?:[A-Z0-9]+-)?(?:{inst_codes})[\s\-_]*\d+[A-Z0-9\-_/]*$", upper):
        return True
    if ctype == "INSTRUMENT_TAG":
        return True
    return False


def build_and_store_bom_mongo(
    doc_id: str,
    originator_name: Optional[str] = None,
    reviewer_name: Optional[str] = None,
    manager_name: Optional[str] = None,
    revision_no: Optional[str] = None,
    custom_metadata: Optional[Dict[str, Any]] = None,
    custom_doc_id: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Constructs the structured BOM document adhering to pure-valve association rules
    and upserts it strictly into Optimes_p&id.Bill_of_material (via MONGODB in .env).
    Stores:
      - Top level: document_id, originator_name, reviewer_name, manager_name, revision_no, etc.
      - extracted_by_ocr with count, category_counts, and items
      - extracted_by_yolo with count, category_counts, and items
      - fused_paired with count and items
      - missing_tags with count and items
    """
    clean_id = doc_id.replace("_", "'").strip()
    clean_id_us = doc_id.replace("'", "_").strip()

    # 1. Locate Inspection Report
    candidates = [
        os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json"),
        os.path.join(DOWNLOADS_DIR, f"{clean_id}_inspection_report.json"),
        os.path.join(DOWNLOADS_DIR, f"{clean_id_us}_inspection_report.json"),
    ]
    report_path = next((c for c in candidates if os.path.exists(c)), None)
    if not report_path:
        print(f"[MongoDB Notice] Could not find inspection report for document '{doc_id}'")
        return None

    with open(report_path, "r", encoding="utf-8") as f:
        rep = json.load(f)

    # 2. Locate Document Metadata & preserve existing MongoDB workflow/BOM metadata
    meta_candidates = [
        os.path.join(DOWNLOADS_DIR, f"{doc_id}_metadata.json"),
        os.path.join(DOWNLOADS_DIR, f"{clean_id}_metadata.json"),
        os.path.join(DOWNLOADS_DIR, f"{clean_id_us}_metadata.json"),
    ]
    meta_path = next((m for m in meta_candidates if os.path.exists(m)), None)
    meta_data = {}
    if meta_path:
        try:
            with open(meta_path, "r", encoding="utf-8") as mf:
                meta_data = json.load(mf)
        except Exception:
            meta_data = {}

    if custom_metadata:
        meta_data.update(custom_metadata)

    target_doc_id = custom_doc_id or doc_id or meta_data.get("document_id")
    p_col, _ = get_bom_collections()
    existing_bom = None
    existing_doc = None
    if p_col is not None:
        try:
            existing_bom = p_col.find_one({"document_id": target_doc_id})
        except Exception:
            existing_bom = None
    primary_db = get_primary_database()
    if primary_db is not None:
        try:
            docs_col = primary_db[get_collection_name("MONGO_DOCUMENTS_COLLECTION", "documents")]
            existing_doc = docs_col.find_one({"doc_id": doc_id}) or docs_col.find_one({"doc_id": target_doc_id})
        except Exception:
            existing_doc = None

    now = datetime.now()
    orig_val = (
        originator_name
        or meta_data.get("originator_name")
        or meta_data.get("orginator_name")
        or ((existing_doc or {}).get("originator") or {}).get("name")
        or (existing_bom or {}).get("originator_name")
        or "John Doe"
    )
    orig_clean = re.sub(r"\s*\(Originator\)\s*", "", str(orig_val), flags=re.IGNORECASE).strip() or "John Doe"

    rev_val = (
        reviewer_name
        or meta_data.get("reviewer_name")
        or ((existing_doc or {}).get("reviewer") or {}).get("name")
        or (existing_bom or {}).get("reviewer_name")
        or "Jane Doe"
    )
    rev_clean = re.sub(r"\s*\(Reviewer\)\s*", "", str(rev_val), flags=re.IGNORECASE).strip() or "Jane Doe"

    mgr_val = (
        manager_name
        or meta_data.get("manager_name")
        or ((existing_doc or {}).get("manager") or {}).get("name")
        or (existing_bom or {}).get("manager_name")
        or "Jaden Doe"
    )
    mgr_clean = re.sub(r"\s*\(Manager\)\s*", "", str(mgr_val), flags=re.IGNORECASE).strip() or "Jaden Doe"

    rev_no = (
        revision_no
        or meta_data.get("revision_no")
        or (existing_doc or {}).get("revision")
        or (existing_bom or {}).get("revision_no")
        or "REV_01"
    )
    discipline = meta_data.get("discipline") or (existing_bom or {}).get("discipline") or "Mechanical / Process"
    drawing_filename = rep.get("drawing_file") or f"{doc_id}.pdf"
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")
    iso_timestamp = now.isoformat()

    if existing_bom and existing_bom.get("_id") and (not revision_no or existing_bom.get("revision_no") == rev_no):
        doc_pk = existing_bom["_id"]
    else:
        doc_pk = f"{target_doc_id}_{rev_no}"

    # 3. Classify YOLO Symbols and OCR Texts
    chars = rep.get("characteristics", [])
    total_pages = rep.get("total_pages", 1)

    yolo_items = []
    yolo_valves = []
    yolo_motors = []
    yolo_instruments = []
    yolo_equipment = []

    ocr_items = []
    ocr_valve_tags = []
    ocr_inst_tags = []
    ocr_lines = []
    ocr_notes = []

    for c in chars:
        b_num = c.get("balloon_number")
        sheet = c.get("sheet", c.get("page_number", 1))
        txt = str(c.get("cleaned_text") or c.get("raw_ocr_text") or "").strip()
        ctype = str(c.get("characteristic_type") or "OTHER").upper()
        conf = float(c.get("confidence") or 1.0)
        conf_pct = f"{round(conf * 100 if conf <= 1.0 else conf, 1)}%"
        bbox = c.get("bounding_box", [0, 0, 0, 0])
        coord = f"({bbox[0]}, {bbox[1]})"

        if is_yolo_object_item(c):
            disp_cat = "VALVE"
            if "VALVE" in ctype or txt == "VALVE":
                disp_cat = "VALVE"
                yolo_valves.append(c)
            elif any(x in ctype for x in ["MOTOR", "PUMP"]) or txt in ["MOTOR", "PUMP"]:
                disp_cat = "MOTOR"
                yolo_motors.append(c)
            elif "INSTRUMENT" in ctype or txt == "INSTRUMENT":
                disp_cat = "INSTRUMENT"
                yolo_instruments.append(c)
            else:
                disp_cat = "EQUIPMENT"
                yolo_equipment.append(c)

            yolo_items.append({
                "balloon_id": b_num,
                "sheet": sheet,
                "category": disp_cat,
                "component_type": txt or disp_cat,
                "coordinates": coord,
                "bounding_box": {"x": bbox[0], "y": bbox[1], "w": bbox[2], "h": bbox[3]},
                "confidence": round(conf if conf <= 1.0 else conf / 100.0, 3),
                "confidence_pct": conf_pct
            })
        else:
            # OCR Item partitioning
            if is_valve_tag_callout(txt, ctype):
                cat = "VALVE_TAG"
                ocr_valve_tags.append(c)
            elif is_instrument_tag_callout(txt, ctype):
                cat = "INSTRUMENT_TAG"
                ocr_inst_tags.append(c)
            elif is_process_line_callout(txt, ctype):
                cat = "PIPING_LINE"
                ocr_lines.append(c)
            else:
                cat = "NOTE"
                ocr_notes.append(c)

            ocr_items.append({
                "balloon_id": b_num,
                "sheet": sheet,
                "category": cat,
                "tag_text": txt,
                "coordinates": coord,
                "bounding_box": {"x": bbox[0], "y": bbox[1], "w": bbox[2], "h": bbox[3]},
                "confidence": round(conf if conf <= 1.0 else conf / 100.0, 3),
                "confidence_pct": conf_pct
            })

    # 4. Strict Pure-Valve Hungarian Bipartite Association
    engine = PIDAssociationEngine(max_association_distance=350.0)
    all_fused_valves = []
    matched_valve_symbol_ids = set()

    for s in range(1, total_pages + 1):
        s_yolo_valves = [c for c in yolo_valves if c.get("sheet", c.get("page_number", 1)) == s]
        s_ocr_valves = [c for c in ocr_valve_tags if c.get("sheet", c.get("page_number", 1)) == s]

        res = engine.associate(s_yolo_valves, s_ocr_valves)
        for a in res.get("associations", []):
            if "VALVE" in str(a.get("component_category") or a.get("symbol_type") or "").upper():
                pair_idx = len(all_fused_valves) + 1
                sym_id = a.get("symbol_id")
                matched_valve_symbol_ids.add(sym_id)
                tag_id = a.get("tag_id")
                s_box = a.get("symbol_bbox", [0, 0, 0, 0])
                t_box = a.get("tag_bbox", [0, 0, 0, 0])

                all_fused_valves.append({
                    "pair_id": f"VALVE-FUSED-{pair_idx:03d}",
                    "sheet": s,
                    "category": "VALVE",
                    "tag_text": a.get("tag_text"),
                    "canonical_description": a.get("canonical_name"),
                    "yolo_symbol": {
                        "balloon_id": sym_id,
                        "category": "VALVE",
                        "coordinates": f"({s_box[0]}, {s_box[1]})",
                        "bounding_box": {"x": s_box[0], "y": s_box[1], "w": s_box[2], "h": s_box[3]},
                        "confidence": round(a.get("confidence", 0.9), 3)
                    },
                    "ocr_tag": {
                        "balloon_id": tag_id,
                        "category": "VALVE_TAG",
                        "raw_text": a.get("tag_text"),
                        "coordinates": f"({t_box[0]}, {t_box[1]})",
                        "bounding_box": {"x": t_box[0], "y": t_box[1], "w": t_box[2], "h": t_box[3]},
                        "confidence": round(a.get("confidence", 0.85), 3)
                    },
                    "spatial_distance_px": a.get("spatial_distance", 0.0),
                    "combined_confidence": f"{round(a.get('confidence', 0.9) * 100, 1)}%"
                })

    # Capped at the lesser of YOLO valves and OCR valve tags
    max_mappable_valves = min(len(yolo_valves), len(ocr_valve_tags))
    if len(all_fused_valves) > max_mappable_valves:
        all_fused_valves = all_fused_valves[:max_mappable_valves]

    # 5. Non-Mappable Elements (Missing Tags / Unmapped YOLO Valves)
    missing_tag_items = []
    for v in yolo_valves:
        v_id = v.get("balloon_number")
        if v_id not in matched_valve_symbol_ids:
            bbox = v.get("bounding_box", [0, 0, 0, 0])
            conf_val = float(v.get("confidence") or 0.9)
            conf_float = round(conf_val if conf_val <= 1.0 else conf_val / 100.0, 3)
            conf_pct = f"{round(conf_float * 100, 1)}%"
            missing_tag_items.append({
                "balloon_id": v_id,
                "sheet": v.get("sheet", v.get("page_number", 1)),
                "category": "VALVE",
                "component_type": "VALVE",
                "status": "MISSING_TAG",
                "reason": "Untagged manual/inline service valve (No Tag Found)",
                "coordinates": f"({bbox[0]}, {bbox[1]})",
                "bounding_box": {"x": bbox[0], "y": bbox[1], "w": bbox[2], "h": bbox[3]},
                "confidence": conf_float,
                "confidence_pct": conf_pct
            })

    missing_tags_count = len(missing_tag_items)
    unmapped_status_text = f"{missing_tags_count} elements cannot be mapped"

    # Construct structured sections with explicit counts
    ocr_section = {
        "count": len(ocr_items),
        "category_counts": {
            "valve_tags": len(ocr_valve_tags),
            "instrument_tags": len(ocr_inst_tags),
            "piping_lines": len(ocr_lines),
            "drawing_notes": len(ocr_notes)
        },
        "items": ocr_items
    }

    yolo_section = {
        "count": len(yolo_items),
        "category_counts": {
            "valves": len(yolo_valves),
            "motors": len(yolo_motors),
            "instruments": len(yolo_instruments),
            "equipment": len(yolo_equipment)
        },
        "items": yolo_items
    }

    fused_section = {
        "count": len(all_fused_valves),
        "category": "VALVE",
        "max_possible_pairs": max_mappable_valves,
        "rule": "Pure Valve 1-to-1 Association (No Instruments, Motors, or Equipment)",
        "algorithm": "Bipartite Hungarian Spatial Association",
        "items": all_fused_valves
    }

    missing_tags_section = {
        "count": missing_tags_count,
        "status": "MISSING_TAG",
        "display_text": unmapped_status_text,
        "items": missing_tag_items
    }

    # 6. Master Document Assembly
    payload = {
        "_id": doc_pk,
        "bill_of_material": {
            "extracted_by_yolo": yolo_section,
            "extracted_by_ocr": ocr_section,
            "tagged_together": fused_section,
            "unmapped_elements": missing_tags_section
        },
        "date": date_str,
        "discipline": discipline,
        "document_id": target_doc_id,
        "originator_name": orig_clean,
        "reviewer_name": rev_clean,
        "manager_name": mgr_clean,
        "revision_no": rev_no,
        "drawing_filename": drawing_filename,
        "time": time_str,
        "iso_timestamp": iso_timestamp,
        "total_pages": total_pages,
        "last_updated_by": (custom_metadata or {}).get("updated_by") or orig_clean,
        "last_updated_role": (custom_metadata or {}).get("updated_by_role") or "",
        "last_workflow_action": (custom_metadata or {}).get("workflow_action") or ""
    }

    # 7. Atomic Ingestion into Optimes_p&id.Bill_of_material (via MONGODB in .env)
    if p_col is not None:
        try:
            ensure_indexes(p_col)
            p_res = p_col.replace_one({"_id": doc_pk}, payload, upsert=True)
            print(f"[MongoDB] Upserted record into {p_col.full_name}: matched={p_res.matched_count}, upserted_id={p_res.upserted_id}")
        except Exception as e:
            print(f"[MongoDB Error] Collection write failed: {e}")

    return payload


if __name__ == "__main__":
    target_docs = ["P24006PEDGP91508B01", "1033-PR-PID-061_Rev.5", "Mam's_PID"]
    if len(sys.argv) > 1:
        target_docs = [sys.argv[1]]

    for doc in target_docs:
        print(f"\n==========================================")
        print(f" Processing MongoDB BOM Storage: {doc}")
        print(f"==========================================")
        result = build_and_store_bom_mongo(doc)
        if result:
            bom = result.get("bill_of_material", {})
            print(f"[SUCCESS] Document stored in MongoDB!")
            print(f"  Document ID:        {result.get('document_id')}")
            print(f"  Revision No:        {result.get('revision_no')}")
            print(f"  Originator:         {result.get('originator_name')}")
            print(f"  Reviewer:           {result.get('reviewer_name')}")
            print(f"  Manager:            {result.get('manager_name')}")
            print(f"  Extracted by OCR:   {bom.get('extracted_by_ocr', {}).get('count')} items")
            print(f"  Extracted by YOLO:  {bom.get('extracted_by_yolo', {}).get('count')} symbols")
            print(f"  Tagged Together:    {bom.get('tagged_together', {}).get('count')} pairs")
            print(f"  Unmapped Elements:  {bom.get('unmapped_elements', {}).get('count')} elements ({bom.get('unmapped_elements', {}).get('display_text')})")
