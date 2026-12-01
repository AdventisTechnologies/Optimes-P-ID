import json, os, re

json_path = os.path.join(os.path.dirname(__file__), "..", "exports", "database_ready", "hierarchical_documents_all.json")
with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

def is_yolo_item(item):
    if item.get("is_object") is True:
        return True
    src = str(item.get("source") or item.get("detection_source") or "").lower()
    if "yolo" in src:
        return True
    raw = str(item.get("raw_ocr_text") or item.get("text") or "").strip().upper()
    if raw in ["VALVE", "PUMP", "MOTOR", "INSTRUMENT", "TANK", "EQUIPMENT", "COMPONENT", "OBJECT"] and not any(ch.isdigit() for ch in raw):
        return True
    return False

def is_note_text(text, ctype=""):
    t = text.strip().upper()
    if not t:
        return True
    words = t.split()
    if re.match(r"^\d+[\.\)]", t):  # e.g. 1., 2., 1)
        return True
    sentence_keywords = ["AIR", "FOR", "FROM", "TO", "GENERAL", "NOTES", "REVISION", "DETAILS", "CONNECT", "REFERENCE", "DRAWING", "SEE", "HOLD", "SPEC", "LIMIT", "SERVICE", "TITLE", "LEGEND", "PRESSURE", "SYSTEM", "PLANT", "PROJECT", "CLIENT", "CONTRACTOR"]
    if any(w in sentence_keywords for w in words):
        return True
    if len(words) >= 4 or "&" in t or ";" in t or "," in t:
        return True
    if ctype == "NOTE" and len(words) > 1 and not re.match(r"^[A-Z]{1,4}\s*[-_]?\s*\d+", t):
        return True
    return False

def is_process_line_text(text, ctype=""):
    t = text.strip().upper()
    if re.match(r"^\d{2,3}-[A-Z0-9]+-[A-Z0-9]+-\d+", t):
        return True
    if any(k in t for k in ["NB-", "-NB", " NB", "SCH", "PIPE", "LINE", "INCH", "OD"]):
        return True
    if ctype in ["LINE", "PIPING"]:
        return True
    return False

def is_valve_tag_text(text, ctype=""):
    if is_note_text(text, ctype) or is_process_line_text(text, ctype):
        return False
    t = text.strip().upper()
    if ctype == "VALVE_TAG":
        return True
    valve_prefixes = ["BV", "PDV", "NRV", "DV", "XV", "CV", "PSV", "HV", "MOV", "SOV", "BAV", "BFV", "GLV", "GAV", "CKV", "VC"]
    if any(t.startswith(vp) or re.search(r"\b" + vp + r"\b", t) for vp in valve_prefixes):
        if re.search(r"\d+", t) and len(t.split()) <= 2:
            return True
    return False

def is_inst_tag_text(text, ctype=""):
    if is_note_text(text, ctype) or is_process_line_text(text, ctype):
        return False
    t = text.strip().upper()
    if ctype == "INSTRUMENT_TAG":
        return True
    inst_prefixes = ["PT", "PI", "PIT", "FT", "FI", "FIT", "LT", "LI", "LIT", "LG", "TT", "TI", "TIT", "AT", "AIT", "PSH", "PSL", "TSH", "LSH", "LSL", "XA", "ZT", "ZSC", "ZSO", "P"]
    if any(t.startswith(ip) or re.search(r"\b" + ip + r"\b", t) for ip in inst_prefixes):
        if re.search(r"\d+", t) and len(t.split()) <= 2:
            return True
    return False

for doc in data.get("documents", []):
    doc_id = doc.get("document_id")
    if doc_id in ["P24006PEDGP91509B01", "Mam's_PID"]:
        sheets = doc.get("sheets", [])
        chars = sheets[0].get("objects", []) if sheets else []
        print(f"Doc {doc_id}: Total={len(chars)}")
        vtags = [c for c in chars if not is_yolo_item(c) and is_valve_tag_text(c.get("cleaned_text") or c.get("text") or "", c.get("characteristic_type") or c.get("type") or "")]
        itags = [c for c in chars if not is_yolo_item(c) and is_inst_tag_text(c.get("cleaned_text") or c.get("text") or "", c.get("characteristic_type") or c.get("type") or "")]
        lines = [c for c in chars if not is_yolo_item(c) and is_process_line_text(c.get("cleaned_text") or c.get("text") or "", c.get("characteristic_type") or c.get("type") or "")]
        notes = [c for c in chars if not is_yolo_item(c) and is_note_text(c.get("cleaned_text") or c.get("text") or "", c.get("characteristic_type") or c.get("type") or "")]
        print(f"  Valve Tags ({len(vtags)}): {[x.get('cleaned_text') or x.get('text') for x in vtags[:6]]}")
        print(f"  Inst Tags ({len(itags)}): {[x.get('cleaned_text') or x.get('text') for x in itags[:6]]}")
        print(f"  Lines ({len(lines)}): {[x.get('cleaned_text') or x.get('text') for x in lines[:4]]}")
        print(f"  Notes ({len(notes)}): sample={[x.get('cleaned_text') or x.get('text') for x in notes[:4]]}")
