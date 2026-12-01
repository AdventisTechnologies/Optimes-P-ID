"""
Export Separated YOLO vs OCR Bill of Materials (BOM)
Separates:
  1. YOLO Physical Component & Instrument Detections (Symbols)
  2. OCR Alphanumeric Instrument & Valve Tags
  3. Fused / Spatial Associations (Component <-> Tag)
"""

import os
import sys
import json
import csv
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOWNLOADS_DIR = os.path.join(BASE_DIR, "downloads")
EXPORTS_DIR = os.path.join(BASE_DIR, "exports", "database_ready")
os.makedirs(EXPORTS_DIR, exist_ok=True)

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from pid_association import PIDAssociationEngine, is_drawing_number_reference
from pid_standards_validation import validate_pid_classification

import re

def is_yolo_object(c, text, ctype):
    if c.get("is_object") is True or "yolo" in str(c.get("source") or c.get("detection_source") or "").lower():
        return True
    notes = str(c.get("notes") or "")
    if any(w in notes for w in ["Object", "YOLO", "Detector"]):
        return True
    raw = str(c.get("raw_ocr_text") or "").strip().upper()
    return raw in ["VALVE", "PUMP", "MOTOR", "INSTRUMENT", "TANK", "EQUIPMENT", "COMPONENT", "OBJECT", "HEAT_EXCHANGER", "REACTOR"] and not re.search(r'\d', raw)

def is_process_line(text, ctype):
    txt = text.strip().upper()
    if re.match(r'^\d+[\.\)]\s*', txt):
        return False
    if re.match(r'^\d{1,4}\s*[\"-]?\s*[A-Z0-9]+-[A-Z0-9]+-[A-Z0-9]+', txt):
        return True
    if re.match(r'^\d{1,4}-[A-Z0-9]+-[A-Z0-9]+', txt):
        return True
    if re.search(r'\b(?:\d+\s*NB|\d+\s*DN|DN\s*\d+|NB\s*\d+|SCH\s*\d+)\b', txt):
        return True
    if "NB-" in txt or "-NB" in txt:
        return True
    if ctype in ["LINE", "PIPING", "PIPE"]:
        return True
    return False

def is_drawing_note(text, ctype):
    txt = text.strip()
    upper = txt.upper()
    if is_drawing_number_reference(txt):
        return True
    if re.match(r'^\d+[\.\)]\s*', txt):
        return True
    if re.match(r'^(?:NOTE|NOTES|REF|REV|DWG|DETAIL|SECTION|GENERAL|INTERLOCK)\b', upper):
        return True
    if bool(re.search(r'-(?:PE|DG|P9|DWG|DRW|PROJ|REV)-', upper) or len(upper) > 18):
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
    space_words = txt.split()
    if len(space_words) >= 3:
        return True
    if "&" in txt or ";" in txt:
        return True
    if ctype == "NOTE" and len(space_words) >= 2 and not is_valve_tag_pattern(txt) and not is_inst_tag_pattern(txt):
        return True
    return False

def is_valve_tag_pattern(txt):
    upper = txt.strip().upper()
    if is_process_line(upper, ""): return False
    if is_drawing_note(upper, ""): return False
    # All Section 2 standard valve codes per PID Standards & Symbols Legend
    valve_codes = (
        r'3WV|4WV|AGV|BAV|BDV|BFV|BV|CKV|CV|DBV|DV|ESV|FCV|FV|GAV|GLV|GOV|GV|GTV|HCV|HV|'
        r'KGV|LCV|LV|MOV|NRV|NV|PCV|PDCV|PDV|PIN|PLV|PRV|PSE|PSV|PV|PVRV|RD|ROV|SCV|'
        r'SDV|SOV|TCV|TSV|TV|VC|VRV|XV'
    )
    if re.match(rf'^(?:[A-Z0-9]+-)?(?:{valve_codes})[\s\-_]*\d+[A-Z0-9\-_/]*$', upper):
        return True
    if re.match(r'^(?:BV|CV|VC)\d+[\-_]\d+$', upper):
        return True
    return False

def is_inst_tag_pattern(txt):
    upper = txt.strip().upper()
    if is_process_line(upper, ""): return False
    if is_drawing_note(upper, ""): return False
    if len(upper) > 20: return False
    # All Section 3 standard instrument codes per ISA-5.1
    inst_codes = (
        r'AC|AI|AIC|AIT|AT|FA|FAH|FAL|FC|FDT|FE|FI|FIC|FIT|FQ|FQI|FQIT|FR|FRC|FSH|FSL|FT|'
        r'I/P|LA|LAH|LAL|LC|LDT|LG|LI|LIC|LIT|LR|LRC|LSH|LSHH|LSL|LSLL|LT|'
        r'P/I|PAH|PAL|PC|PDI|PDIC|PDIT|PDT|PG|PI|PIC|PIT|PR|PRC|PSH|PSHH|PSL|PSLL|PT|'
        r'SDY|SIT|ST|TA|TAH|TAL|TC|TDT|TE|TG|TI|TIC|TIT|TR|TRC|TSH|TSHH|TSL|TT|TY|USD|'
        r'VIT|VSHH|VT|WIT|WT|ZI|ZIC|ZIO|ZIT|ZSC|ZSO|ZT'
    )
    if re.match(rf'^(?:[A-Z0-9]+-)?(?:{inst_codes})[\s\-_]*\d+[A-Z0-9\-_/]*$', upper):
        return True
    return False

def generate_separated_bom(doc_id="Mam's_PID"):
    id_with_quote = doc_id.replace("_", "'")
    id_with_underscore = doc_id.replace("'", "_")
    candidates = [
        os.path.join(DOWNLOADS_DIR, f"{doc_id}_inspection_report.json"),
        os.path.join(DOWNLOADS_DIR, f"{id_with_quote}_inspection_report.json"),
        os.path.join(DOWNLOADS_DIR, f"{id_with_underscore}_inspection_report.json"),
        os.path.join(DOWNLOADS_DIR, "Mam's_PID_inspection_report.json"),
    ]
    report_path = None
    for c in candidates:
        if os.path.exists(c):
            report_path = c
            break

    if not report_path:
        print(f"Error: Could not find report for {doc_id} in {DOWNLOADS_DIR}")
        return None

    with open(report_path, "r", encoding="utf-8") as f:
        rep = json.load(f)

    chars = rep.get("characteristics", [])

    yolo_items = []
    ocr_tags = []
    ocr_lines = []
    ocr_notes = []

    for c in chars:
        b = c.get("balloon_number")
        sheet = c.get("sheet", 1)
        text = str(c.get("cleaned_text") or c.get("raw_ocr_text") or "").strip()
        ctype = str(c.get("characteristic_type") or "OTHER").upper()
        conf = float(c.get("confidence") or 1.0)
        conf_pct = round(conf * 100 if conf <= 1.0 else conf, 1)
        bbox = c.get("bounding_box", [0, 0, 0, 0])
        coord = f"({bbox[0]}, {bbox[1]})"

        # YOLO detection
        if is_yolo_object(c, text, ctype):
            disp_cat = "VALVE"
            if "VALVE" in ctype or text == "VALVE": disp_cat = "VALVE"
            elif any(x in ctype for x in ["MOTOR", "PUMP", "EQUIPMENT", "TANK", "VESSEL", "REACTOR"]) or text in ["MOTOR", "PUMP", "EQUIPMENT", "TANK"]: disp_cat = "EQUIPMENT"
            elif "INSTRUMENT" in ctype or text == "INSTRUMENT": disp_cat = "INSTRUMENT"

            yolo_items.append({
                "balloon_number": b,
                "sheet": sheet,
                "stream": "YOLO_DETECTION",
                "category": disp_cat,
                "component_type": text,
                "coordinates": coord,
                "x": bbox[0],
                "y": bbox[1],
                "w": bbox[2],
                "h": bbox[3],
                "confidence": f"{conf_pct}%",
                "confidence_val": conf_pct,
                "raw_item": c
            })
        else:
            # OCR Extractions strictly partitioned
            validation = c.get("standards_validation") or validate_pid_classification(text, {"type": ctype})
            suggested_category = str(validation.get("suggested_category") or "").upper()
            if is_drawing_number_reference(text) or suggested_category == "NOTE":
                rec = {
                    "balloon_number": b,
                    "sheet": sheet,
                    "stream": "OCR_EXTRACTION",
                    "category": "NOTE",
                    "tag": text,
                    "coordinates": coord,
                    "x": bbox[0],
                    "y": bbox[1],
                    "w": bbox[2],
                    "h": bbox[3],
                    "confidence": f"{conf_pct}%",
                    "confidence_val": conf_pct,
                    "raw_item": c
                }
                ocr_notes.append(rec)
            elif suggested_category == "VALVE_TAG":
                rec = {
                    "balloon_number": b,
                    "sheet": sheet,
                    "stream": "OCR_EXTRACTION",
                    "category": "VALVE_TAG",
                    "tag": text,
                    "coordinates": coord,
                    "x": bbox[0],
                    "y": bbox[1],
                    "w": bbox[2],
                    "h": bbox[3],
                    "confidence": f"{conf_pct}%",
                    "confidence_val": conf_pct,
                    "validation_status": validation.get("validation_status"),
                    "review_required": validation.get("review_required", True),
                    "raw_item": c
                }
                ocr_tags.append(rec)
            elif is_process_line(text, ctype):
                rec = {
                    "balloon_number": b,
                    "sheet": sheet,
                    "stream": "OCR_EXTRACTION",
                    "category": "PROCESS_LINE",
                    "tag": text,
                    "coordinates": coord,
                    "x": bbox[0],
                    "y": bbox[1],
                    "w": bbox[2],
                    "h": bbox[3],
                    "confidence": f"{conf_pct}%",
                    "confidence_val": conf_pct,
                    "raw_item": c
                }
                ocr_lines.append(rec)
            elif is_drawing_note(text, ctype):
                rec = {
                    "balloon_number": b,
                    "sheet": sheet,
                    "stream": "OCR_EXTRACTION",
                    "category": "NOTE",
                    "tag": text,
                    "coordinates": coord,
                    "x": bbox[0],
                    "y": bbox[1],
                    "w": bbox[2],
                    "h": bbox[3],
                    "confidence": f"{conf_pct}%",
                    "confidence_val": conf_pct,
                    "raw_item": c
                }
                ocr_notes.append(rec)
            elif is_valve_tag_pattern(text) or ctype == "VALVE_TAG" or re.match(r'^\d{4,6}[A-Z]?$', text) or ((ctype == "VALVE" or ctype == "VALVE_TAG") and len(text) <= 10 and " " not in text):
                rec = {
                    "balloon_number": b,
                    "sheet": sheet,
                    "stream": "OCR_EXTRACTION",
                    "category": "VALVE_TAG",
                    "tag": text,
                    "coordinates": coord,
                    "x": bbox[0],
                    "y": bbox[1],
                    "w": bbox[2],
                    "h": bbox[3],
                    "confidence": f"{conf_pct}%",
                    "confidence_val": conf_pct,
                    "raw_item": c
                }
                ocr_tags.append(rec)
            elif is_inst_tag_pattern(text) or ctype == "INSTRUMENT_TAG":
                rec = {
                    "balloon_number": b,
                    "sheet": sheet,
                    "stream": "OCR_EXTRACTION",
                    "category": "INSTRUMENT_TAG",
                    "tag": text,
                    "coordinates": coord,
                    "x": bbox[0],
                    "y": bbox[1],
                    "w": bbox[2],
                    "h": bbox[3],
                    "confidence": f"{conf_pct}%",
                    "confidence_val": conf_pct,
                    "raw_item": c
                }
                ocr_tags.append(rec)
            else:
                rec = {
                    "balloon_number": b,
                    "sheet": sheet,
                    "stream": "OCR_EXTRACTION",
                    "category": "NOTE",
                    "tag": text,
                    "coordinates": coord,
                    "x": bbox[0],
                    "y": bbox[1],
                    "w": bbox[2],
                    "h": bbox[3],
                    "confidence": f"{conf_pct}%",
                    "confidence_val": conf_pct,
                    "raw_item": c
                }
                ocr_notes.append(rec)

    # Sort YOLO items: Sheet, then Category, then Y, then X
    yolo_items.sort(key=lambda item: (item["sheet"], item["category"], item["y"], item["x"]))

    # Sort OCR tags: Sheet, then Tag Prefix, then Tag Number
    def tag_sort_key(item):
        tag_str = item["tag"]
        parts = tag_str.split()
        prefix = parts[0] if parts else ""
        num = parts[1] if len(parts) > 1 else ""
        return (item["sheet"], prefix, num, item["y"], item["x"])

    ocr_tags.sort(key=tag_sort_key)
    ocr_lines.sort(key=lambda item: (item["sheet"], item["y"], item["x"]))

    # Fused / Bipartite Associations
    engine = PIDAssociationEngine(max_association_distance=350.0)
    all_associations = []
    
    total_sheets = rep.get("total_pages", 2)
    for s in range(1, total_sheets + 1):
        s_yolo = [c for c in chars if c.get("sheet", 1) == s and (c.get("is_object") or c.get("cleaned_text") in ["VALVE", "INSTRUMENT", "EQUIPMENT", "PUMP", "TANK", "MOTOR"])]
        s_ocr = [c for c in chars if c.get("sheet", 1) == s and not (c.get("is_object") or c.get("cleaned_text") in ["VALVE", "INSTRUMENT", "EQUIPMENT", "PUMP", "TANK", "MOTOR"])]
        res = engine.associate(s_yolo, s_ocr)
        for a in res.get("associations", []):
            if "VALVE" in str(a.get("component_category") or a.get("symbol_type") or "").upper():
                a["sheet"] = s
                all_associations.append(a)

    all_associations.sort(key=lambda a: (a["sheet"], a.get("isa_code", ""), a.get("tag_text", "")))

    result = {
        "document_id": doc_id,
        "drawing_file": rep.get("drawing_file", f"{doc_id}.pdf"),
        "total_yolo_detections": len(yolo_items),
        "total_ocr_tags": len(ocr_tags),
        "total_ocr_lines": len(ocr_lines),
        "total_ocr_notes": len(ocr_notes),
        "total_fused_associations": len(all_associations),
        "yolo_detections": yolo_items,
        "ocr_tags": ocr_tags,
        "ocr_process_lines": ocr_lines,
        "fused_associations": all_associations
    }

    # Write JSON output
    out_json = os.path.join(EXPORTS_DIR, f"{doc_id}_bom_separated.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    # Write CSV output with Stream identifier
    out_csv = os.path.join(EXPORTS_DIR, f"{doc_id}_bom_separated.csv")
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Section", "Sheet", "Balloon #", "Category", "Tag / Component Name", "Canonical Description", "Coordinates", "Confidence"])
        
        # Section 1: Fused Associations
        for a in all_associations:
            writer.writerow([
                "FUSED_ASSOCIATION",
                a["sheet"],
                f"YOLO #{a['symbol_id']} <-> OCR #{a['tag_id']}",
                a.get("component_category", "VALVE"),
                a.get("tag_text", ""),
                a.get("canonical_name", ""),
                f"({a['symbol_bbox'][0]}, {a['symbol_bbox'][1]})",
                f"{round(a.get('confidence', 1.0) * 100, 1)}%"
            ])
            
        # Section 2: YOLO Detections
        for y in yolo_items:
            writer.writerow([
                "YOLO_DETECTION",
                y["sheet"],
                y["balloon_number"],
                y["category"],
                y["component_type"],
                f"Physical {y['category']} Symbol",
                y["coordinates"],
                y["confidence"]
            ])

        # Section 3: OCR Tags
        for o in ocr_tags:
            writer.writerow([
                "OCR_TAG",
                o["sheet"],
                o["balloon_number"],
                o["category"],
                o["tag"],
                "Alphanumeric Instrument/Valve Tag",
                o["coordinates"],
                o["confidence"]
            ])

        # Section 4: OCR Process Lines
        for l in ocr_lines:
            writer.writerow([
                "OCR_LINE",
                l["sheet"],
                l["balloon_number"],
                "PROCESS_LINE",
                l["tag"],
                "Piping Line Specification",
                l["coordinates"],
                l["confidence"]
            ])

    print(f"[SUCCESS] Separated BOM written to:")
    print(f"  JSON: {out_json}")
    print(f"  CSV:  {out_csv}")
    return result

if __name__ == "__main__":
    generate_separated_bom("Mam_s_PID")
