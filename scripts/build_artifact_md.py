import os
import json

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
json_path = os.path.join(base_dir, "exports", "database_ready", "Mam_s_PID_bom_separated.json")

with open(json_path, "r", encoding="utf-8") as f:
    d = json.load(f)

yolo = d["yolo_detections"]
ocr = d["ocr_tags"]
fused = d["fused_associations"]
lines = d["ocr_process_lines"]

md = []
md.append("# Structured Bill of Materials: Separated YOLO vs OCR Streams")
md.append("")
md.append("> **Document**: `Mam's_PID.pdf` | **Total Detections**: 423 | **Drawing Sheets**: 2")
md.append("")
md.append("---")
md.append("")
md.append("## 🔍 Visual Problem Breakdown")
md.append("")
md.append("In the original raw inspection report table, **YOLO deep learning bounding box symbols** (physical valve/instrument symbols) and **OCR alphanumeric text tags** (tag callouts) were interleaved chronologically by balloon number:")
md.append("")
md.append("![Original Mixed Table](/C:/Users/Admin/.gemini/antigravity/brain/db786023-4928-4515-9521-7f6454d06dbe/original_mixed_table.png)")
md.append("")
md.append("> [!NOTE]")
md.append("> Notice in the original table how **Row #11** (`VALVE` symbol) and **Row #19** (`BV 180001` tag) are separated, while **Row #20** (`PDV 180019` tag) and **Row #21** (`VALVE` symbol) are jumbled together. Below, they are separated into distinct streams and then linked together in an associated engineering BOM.")
md.append("")
md.append("---")
md.append("")
md.append("## 📊 Stream Separation Summary")
md.append("")
md.append("| Stream | Detection Engine | Count | Data Type | Primary Attributes |")
md.append("| :--- | :--- | :---: | :--- | :--- |")
md.append("| **Stream 1: YOLO Symbols** | YOLOv11 Object Detector | **114** | Physical graphical symbols | Valves (66), Instruments (26), Equipment (22) |")
md.append("| **Stream 2: OCR Tags** | PaddleOCR Engine | **78** | Alphanumeric Loop Identifiers | Control Valves (`PDV`), Ball Valves (`BV`), Check Valves (`NRV`), Relief Valves (`PSV`) |")
md.append("| **Stream 3: Process Lines** | OCR Text & Specs | **59** | Pipe Size & Material Specs | Diameter (`25 NB`), Schedule, Material (`UPVC`, `CS`) |")
md.append("| **Stream 4: Fused BOM** | Bipartite Spatial Matcher | **52** | Associated Engineering Units | Physical Symbol ⟷ Verified Tag Code |")
md.append("")
md.append("---")
md.append("")
md.append("## 1️⃣ Stream 1: YOLO Detected Components & Instruments (Physical Symbols)")
md.append("")
md.append("These entries represent physical engineering symbols detected graphically on the blueprint drawings by the YOLO deep learning model. They are arranged by **Sheet Number ➔ Component Category ➔ Y/X Coordinates**.")
md.append("")
md.append("### Sheet 1: Physical YOLO Symbols (62 Detections)")
md.append("")
md.append("| Balloon # | Category | Component Class | Coordinates (X, Y) | Bounding Box (W × H) | YOLO Confidence |")
md.append("| :---: | :--- | :--- | :---: | :---: | :---: |")

for y in yolo:
    if y["sheet"] == 1:
        md.append(f"| **#{y['balloon_number']}** | `{y['category']}` | {y['component_type']} | `{y['coordinates']}` | {y['w']} × {y['h']} px | **{y['confidence']}** |")

md.append("")
md.append("### Sheet 2: Physical YOLO Symbols (52 Detections)")
md.append("")
md.append("| Balloon # | Category | Component Class | Coordinates (X, Y) | Bounding Box (W × H) | YOLO Confidence |")
md.append("| :---: | :--- | :--- | :---: | :---: | :---: |")

for y in yolo:
    if y["sheet"] == 2:
        md.append(f"| **#{y['balloon_number']}** | `{y['category']}` | {y['component_type']} | `{y['coordinates']}` | {y['w']} × {y['h']} px | **{y['confidence']}** |")

md.append("")
md.append("---")
md.append("")
md.append("## 2️⃣ Stream 2: OCR Extracted Instrument & Valve Tags (Alphanumeric Identifiers)")
md.append("")
md.append("These entries represent alphanumeric instrument and valve tags extracted from the drawing text layer by the high-precision OCR engine. They are arranged by **Functional Tag Prefix ➔ Tag Number**.")
md.append("")
md.append("| Balloon # | Sheet | Tag Code | Functional Family | Canonical Description | Coordinates (X, Y) | OCR Confidence |")
md.append("| :---: | :---: | :--- | :--- | :--- | :---: | :---: |")

for o in ocr:
    tag = o["tag"]
    family = "Other Valve / Tag"
    canon = "Engineering Tag"
    if "PDV" in tag:
        family = "Pressure Differential Control Valve"
        canon = f"Automated Control Valve ({tag})"
    elif "BV" in tag:
        family = "Ball Valve (Isolation)"
        canon = f"Quarter-Turn Ball Valve ({tag})"
    elif "NRV" in tag:
        family = "Non-Return / Check Valve"
        canon = f"One-Way Flow Check Valve ({tag})"
    elif "DV" in tag:
        family = "Diaphragm / Drain Valve"
        canon = f"Drain Valve ({tag})"
    elif "PSV" in tag:
        family = "Pressure Safety Valve"
        canon = f"Safety Relief Valve ({tag})"
    elif any(p in tag for p in ["PIT", "PI", "PT"]):
        family = "Pressure Indicator / Transmitter"
        canon = f"Pressure Sensor Loop ({tag})"
    elif any(p in tag for p in ["FIT", "FI", "FT"]):
        family = "Flow Indicator / Transmitter"
        canon = f"Flow Sensor Loop ({tag})"
    elif any(p in tag for p in ["LIT", "LI", "LT"]):
        family = "Level Indicator / Transmitter"
        canon = f"Level Sensor Loop ({tag})"
    elif any(p in tag for p in ["TIT", "TI", "TT"]):
        family = "Temperature Indicator / Transmitter"
        canon = f"Temperature Sensor Loop ({tag})"

    md.append(f"| **#{o['balloon_number']}** | Sheet {o['sheet']} | **`{o['tag']}`** | {family} | {canon} | `{o['coordinates']}` | **{o['confidence']}** |")

md.append("")
md.append("---")
md.append("")
md.append("## 3️⃣ Stream 3: Fused Engineering Bill of Materials (Component ⟷ Tag Spatial Associations)")
md.append("")
md.append("This is the optimal engineering synthesis where each **physical symbol from Stream 1 (YOLO)** is paired with its **adjacent alphanumeric identifier from Stream 2 (OCR)** using bipartite spatial optimization.")
md.append("")
md.append("| Assoc # | Sheet | Physical Symbol (YOLO) | Alphanumeric Tag (OCR) | Canonical ISA Description | Location (X, Y) | Combined Confidence |")
md.append("| :---: | :---: | :--- | :--- | :--- | :---: | :---: |")

for idx, a in enumerate(fused, 1):
    conf_val = round(a.get("confidence", 1.0) * 100, 1)
    md.append(f"| **{idx:02d}** | Sheet {a['sheet']} | YOLO #{a['symbol_id']} (`{a['symbol_type']}`) | OCR #{a['tag_id']} (`{a['tag_text']}`) | **{a.get('canonical_name', 'Component')}** | `({a['symbol_bbox'][0]}, {a['symbol_bbox'][1]})` | **{conf_val}%** |")

md.append("")
md.append("---")
md.append("")
md.append("## 4️⃣ Stream 4: Piping Line Specifications (Process Lines)")
md.append("")
md.append("Extracted pipeline tags specifying nominal pipe size (NB), pressure schedule, and piping metallurgy:")
md.append("")
md.append("| Balloon # | Sheet | Line Specification | Nominal Bore | Metallurgy / Schedule | Coordinates (X, Y) | Confidence |")
md.append("| :---: | :---: | :--- | :---: | :--- | :---: | :---: |")

for l in lines[:30]:
    text = l["tag"]
    nb = "Standard"
    mat = "Piping Spec"
    if "NB" in text:
        parts = text.split("NB")
        nb = parts[0].strip() + " NB"
        mat = parts[1].strip() if len(parts) > 1 else "UPVC/CS"
    md.append(f"| **#{l['balloon_number']}** | Sheet {l['sheet']} | **`{l['tag']}`** | {nb} | {mat} | `{l['coordinates']}` | **{l['confidence']}** |")

out_file = os.path.join(base_dir, "scratch", "generated_artifact.md")
with open(out_file, "w", encoding="utf-8") as f:
    f.write("\n".join(md))

print(f"Artifact written to {out_file}")

