"""
P&ID Component-Tag Spatial Association & Taxonomy Engine
=========================================================
Fuses YOLO detected symbols (valves, instruments, pumps, tanks, etc.)
with OCR text extractions using Hungarian Bipartite Matching, standard
ISA 5.1 taxonomy classification, and orientation-aware Euclidean distance.

Generates:
1. 1-to-1 Component-Tag Associations with canonical nomenclature.
2. Aggregated Bill of Materials (BOM) inventory.
3. QA Diagnostics: Orphan Tags (unassigned OCR) and Untagged Symbols.
4. Metric calculations (accuracy, precision, recall, F1-score).
"""

import os
import re
import math
import json
import csv
from typing import Dict, Any, List, Tuple, Optional
import numpy as np
from scipy.optimize import linear_sum_assignment


# ==============================================================================
# 1. ISA 5.1 P&ID Standard Taxonomy Dictionary
# ==============================================================================
ISA_TAXONOMY: Dict[str, Dict[str, str]] = {
    # --- Valves ---
    "BAV": {"canonical": "Ball Valve", "category": "VALVE", "sub_type": "BALL_VALVE", "desc": "Quarter-turn rotational ball valve"},
    "BFV": {"canonical": "Butterfly Valve", "category": "VALVE", "sub_type": "BUTTERFLY_VALVE", "desc": "Rotational disk shut-off/throttling valve"},
    "NRV": {"canonical": "Non-Return / Check Valve", "category": "VALVE", "sub_type": "CHECK_VALVE", "desc": "One-way flow check valve"},
    "CKV": {"canonical": "Check Valve", "category": "VALVE", "sub_type": "CHECK_VALVE", "desc": "One-way non-return valve"},
    "PSV": {"canonical": "Pressure Safety Valve", "category": "VALVE", "sub_type": "RELIEF_VALVE", "desc": "Overpressure relief/safety valve"},
    "PRV": {"canonical": "Pressure Relief Valve", "category": "VALVE", "sub_type": "RELIEF_VALVE", "desc": "Automated pressure reduction valve"},
    "GLV": {"canonical": "Globe Valve", "category": "VALVE", "sub_type": "GLOBE_VALVE", "desc": "Linear motion throttling valve"},
    "GAV": {"canonical": "Gate Valve", "category": "VALVE", "sub_type": "GATE_VALVE", "desc": "Full bore wedge gate valve"},
    "MOV": {"canonical": "Motor Operated Valve", "category": "VALVE", "sub_type": "MOTOR_VALVE", "desc": "Electric actuator motorized valve"},
    "SOV": {"canonical": "Solenoid Operated Valve", "category": "VALVE", "sub_type": "MOTOR_VALVE", "desc": "Electromechanical solenoid valve"},
    "CV":  {"canonical": "Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Process modulating control valve"},
    "FCV": {"canonical": "Flow Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Automated flow regulating valve"},
    "PCV": {"canonical": "Pressure Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Downstream pressure regulating valve"},
    "TCV": {"canonical": "Temperature Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Thermal regulating valve"},
    "LCV": {"canonical": "Level Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Vessel liquid level control valve"},
    "XV":  {"canonical": "Shutdown Valve (ESV)", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Emergency trip isolation valve"},
    "DBV": {"canonical": "Double Block & Bleed Valve", "category": "VALVE", "sub_type": "BALL_VALVE", "desc": "Dual barrier isolate & vent valve"},
    "BV":  {"canonical": "Ball Valve", "category": "VALVE", "sub_type": "BALL_VALVE", "desc": "Ball shut-off valve"},
    "PDV": {"canonical": "Pneumatic Diaphragm Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Pneumatically actuated diaphragm control valve"},
    "DV":  {"canonical": "Diaphragm Valve", "category": "VALVE", "sub_type": "VALVE", "desc": "Diaphragm shut-off/control valve"},

    # --- Instruments & Transmitters ---
    "PIT": {"canonical": "Pressure Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Pressure sensor with digital output"},
    "TIT": {"canonical": "Temperature Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "RTD/Thermocouple transmitter"},
    "FIT": {"canonical": "Flow Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Electromagnetic/Vortex flowmeter"},
    "LIT": {"canonical": "Level Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Radar/Ultrasonic/DP level transmitter"},
    "AIT": {"canonical": "Analytical Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "ANALYZER_INST", "desc": "pH, conductivity, or chlorine analyzer"},
    "PT":  {"canonical": "Pressure Transmitter", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "In-line pressure transducer"},
    "TT":  {"canonical": "Temperature Transmitter", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Thermowell transmitter"},
    "FT":  {"canonical": "Flow Transmitter", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Differential pressure/coriolis flow sensor"},
    "LT":  {"canonical": "Level Transmitter", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Hydrostatic liquid level sensor"},
    "AT":  {"canonical": "Analyzer Transmitter", "category": "INSTRUMENT", "sub_type": "ANALYZER_INST", "desc": "Process stream analytical sensor"},
    "PI":  {"canonical": "Pressure Indicator (Gauge)", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Dial bourdon tube pressure gauge"},
    "TI":  {"canonical": "Temperature Indicator (Gauge)", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Bimetallic temperature dial gauge"},
    "FI":  {"canonical": "Flow Indicator (Sight)", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Rotameter or flow sight glass"},
    "LI":  {"canonical": "Level Indicator (Gauge)", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Magnetic level gauge or reflex glass"},
    "PG":  {"canonical": "Pressure Gauge", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Local pressure dial gauge"},
    "TG":  {"canonical": "Temperature Gauge", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Local temperature thermometer"},
    "PSH": {"canonical": "Pressure Switch High", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "High pressure trip alarm switch"},
    "PSL": {"canonical": "Pressure Switch Low", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Low pressure interlock switch"},
    "TSH": {"canonical": "Temperature Switch High", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Thermal cutoff protection switch"},
    "LSH": {"canonical": "Level Switch High", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Overfill prevention level switch"},
    "LSL": {"canonical": "Level Switch Low", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Pump dry-run protection level switch"},
    "RO":  {"canonical": "Restriction Orifice", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Fixed pressure drop orifice plate"},

    # --- Equipment & Motors ---
    "PMP": {"canonical": "Centrifugal / Process Pump", "category": "EQUIPMENT", "sub_type": "PUMP", "desc": "Mechanical fluid transport pump"},
    "P":   {"canonical": "Process Pump", "category": "EQUIPMENT", "sub_type": "PUMP", "desc": "Process circulation pump"},
    "TK":  {"canonical": "Storage Tank / Vessel", "category": "EQUIPMENT", "sub_type": "TANK", "desc": "Atmospheric/pressurized fluid vessel"},
    "T":   {"canonical": "Process Tank", "category": "EQUIPMENT", "sub_type": "TANK", "desc": "Process reservoir tank"},
    "V":   {"canonical": "Pressure Vessel", "category": "EQUIPMENT", "sub_type": "VESSEL", "desc": "ASME Sec VIII pressure vessel"},
    "M":   {"canonical": "Electric Motor / Drive", "category": "MOTOR", "sub_type": "MOTOR", "desc": "Induction motor prime mover"},
    "HEX": {"canonical": "Heat Exchanger", "category": "EQUIPMENT", "sub_type": "HEAT_EXCHANGER", "desc": "Shell & tube / plate heat exchanger"},
    "E":   {"canonical": "Heat Exchanger", "category": "EQUIPMENT", "sub_type": "HEAT_EXCHANGER", "desc": "Thermal energy transfer exchanger"},
    "BLW": {"canonical": "Air / Gas Blower", "category": "EQUIPMENT", "sub_type": "BLOWER", "desc": "Low pressure high volume gas blower"},
    "CMP": {"canonical": "Gas Compressor", "category": "EQUIPMENT", "sub_type": "COMPRESSOR", "desc": "Reciprocating/Screw gas compressor"},
    "R":   {"canonical": "Chemical Reactor", "category": "EQUIPMENT", "sub_type": "REACTOR", "desc": "Agitated process reaction vessel"},
}


# ==============================================================================
# 2. OCR Cleaning & P&ID Functional Tag Regex Engine
# ==============================================================================
TAG_REGEX_PATTERNS = [
    # Area-Type-Sequence: e.g. TAN-27-TIT-8101 or 27-BAV-0001 or 1033-PR-PID-062
    re.compile(r'\b(?:[A-Z]{2,4}-)?(?:\d{2,4}-)?([A-Z]{2,4})-(\d{3,5}[A-Z]?)\b', re.IGNORECASE),
    # Type-Sequence: e.g. BAV-0010, TIT-8101, MOV-8102, PSV-102
    re.compile(r'\b([A-Z]{2,4})-(\d{3,5}[A-Z]?)\b', re.IGNORECASE),
    # Full hyphenated equipment string: e.g. TAN-27-1"-WP-003-UPVC
    re.compile(r'\b([A-Z0-9]+(?:-[A-Z0-9\.\"]+){2,})\b', re.IGNORECASE),
    # Simple loop tag inside symbol: TIT 002 or 8102 MOV
    re.compile(r'\b([A-Z]{2,4})\s*[-_]?\s*(\d{3,5})\b', re.IGNORECASE),
]

def clean_ocr_text(raw_text: str) -> str:
    """Normalize common OCR misreadings while preserving engineering identifiers."""
    if not raw_text:
        return ""
    text = raw_text.strip()
    # Normalize unicode hyphens & dashes
    text = re.sub(r'[\u2010\u2011\u2012\u2013\u2014\u2015\u2212]', '-', text)
    # Remove leading/trailing non-alphanumerics
    text = re.sub(r'^[^A-Za-z0-9\"\'\-]+|[^A-Za-z0-9\"\'\-]+$', '', text)
    return text


def parse_functional_tag(text: str) -> Optional[Dict[str, Any]]:
    """
    Extracts functional tag code and sequence number using the ISA 5.1 regex engine.
    Example: 'TAN-27-BAV-0002' -> { 'code': 'BAV', 'tag': 'TAN-27-BAV-0002', 'canonical': 'Ball Valve' }
    """
    cleaned = clean_ocr_text(text)
    if not cleaned or len(cleaned) < 2:
        return None

    # Try matching known ISA codes directly inside the token
    for code, info in ISA_TAXONOMY.items():
        # Match word boundary or hyphen-delimited code
        pattern = rf'(?:^|[-_\s])({code})(?:[-_\s\d]|$)'
        match = re.search(pattern, cleaned, re.IGNORECASE)
        if match:
            matched_code = match.group(1).upper()
            return {
                "full_tag": cleaned,
                "isa_code": matched_code,
                "canonical_name": info["canonical"],
                "category": info["category"],
                "sub_type": info.get("sub_type", info["category"]),
                "description": info["desc"]
            }

    # Match Valve + Sequence number combo: e.g. BV 180018, PDV 180001, NRV 180003
    m_combo = re.match(r'^([A-Z]{2,4})\s*[-_]?\s*(\d{4,6}[A-Z]?)$', cleaned, re.IGNORECASE)
    if m_combo:
        code_cand = m_combo.group(1).upper()
        num_cand = m_combo.group(2)
        info = ISA_TAXONOMY.get(code_cand, {
            "canonical": f"{code_cand} Valve",
            "category": "VALVE",
            "sub_type": "VALVE",
            "desc": f"{code_cand} equipment"
        })
        return {
            "full_tag": cleaned,
            "isa_code": code_cand,
            "canonical_name": f"{info['canonical']} #{num_cand}",
            "category": info["category"],
            "sub_type": info.get("sub_type", info["category"]),
            "description": f"{info['desc']} (Tag {num_cand})"
        }

    # Match pure equipment / valve tag sequence number: e.g. 180018, 180003, 180076
    if re.match(r'^\d{4,6}[A-Z]?$', cleaned):
        return {
            "full_tag": cleaned,
            "isa_code": "TAG",
            "canonical_name": f"Item Tag #{cleaned}",
            "category": "VALVE",
            "sub_type": "TAG",
            "description": f"P&ID Tag Number {cleaned}"
        }

    return None


# ==============================================================================
# 3. Spatial Distance Metric (Orientation-Aware Euclidean Edge Distance)
# ==============================================================================
def bbox_center(bbox: List[float]) -> Tuple[float, float]:
    x, y, w, h = bbox
    return (x + w / 2.0, y + h / 2.0)


def edge_to_edge_distance(box1: List[float], box2: List[float]) -> float:
    """
    Computes minimum Euclidean distance between the edges of two axis-aligned bounding boxes.
    If boxes overlap, distance is 0.0.
    Includes slight vertical weighting because in standard CAD drawings,
    tag callouts are typically positioned directly above or below symbols.
    """
    x1, y1, w1, h1 = box1
    x2, y2, w2, h2 = box2

    r1_x1, r1_y1, r1_x2, r1_y2 = x1, y1, x1 + w1, y1 + h1
    r2_x1, r2_y1, r2_x2, r2_y2 = x2, y2, x2 + w2, y2 + h2

    # Horizontal gap
    if r1_x2 < r2_x1:
        dx = r2_x1 - r1_x2
    elif r2_x2 < r1_x1:
        dx = r1_x1 - r2_x2
    else:
        dx = 0.0

    # Vertical gap
    if r1_y2 < r2_y1:
        dy = r2_y1 - r1_y2
    elif r2_y2 < r1_y1:
        dy = r1_y1 - r2_y2
    else:
        dy = 0.0

    # Slight horizontal alignment preference (tags placed above/below have low dx)
    return math.hypot(dx * 1.1, dy * 0.95)


# ==============================================================================
# 4. Hungarian Bipartite Matching Engine
# ==============================================================================
class PIDAssociationEngine:
    """
    Solves optimal bipartite matching between detected P&ID symbols and OCR tag texts
    using the Hungarian Algorithm (scipy.optimize.linear_sum_assignment).
    """

    def __init__(self, max_association_distance: float = 350.0):
        self.max_distance = max_association_distance

    def associate(
        self,
        symbols: List[Dict[str, Any]],
        ocr_texts: List[Dict[str, Any]],
        max_distance: Optional[float] = None,
        filter_mode: str = "standard",
        custom_mappings: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Executes Hungarian bipartite matching between symbols and OCR text items,
        respecting any user-assigned custom mappings.

        Returns:
            - associations: List of matched 1-to-1 pairs with canonical metadata
            - orphan_tags: List of OCR tags that could not be associated with any symbol
            - untagged_symbols: List of symbols without any matching tag
            - bom_inventory: Aggregated component count by canonical name
            - metrics: Association summary statistics
        """
        threshold = max_distance if max_distance is not None else self.max_distance

        # 1. Filter valid symbol candidates (Valves, Instruments, Pumps, Tanks, Objects)
        valid_symbols = []
        for s in symbols:
            bbox = s.get("bounding_box") or s.get("bbox")
            if not bbox or len(bbox) != 4:
                continue
            cat = (s.get("characteristic_type") or s.get("category") or s.get("class_name") or "VALVE").upper()
            if cat in ["VALVE", "INSTRUMENT", "EQUIPMENT", "PUMP", "TANK", "MOTOR", "REACTOR", "HEAT_EXCHANGER", "OBJECT", "COMPONENT"]:
                valid_symbols.append({
                    "id": s.get("id") or s.get("balloon_number") or len(valid_symbols) + 1,
                    "symbol_type": cat,
                    "confidence": s.get("confidence", 1.0),
                    "bbox": bbox,
                    "center": bbox_center(bbox),
                    "raw_symbol": s
                })

        # 2. Filter & parse OCR text candidates
        valid_tags = []
        for idx, t in enumerate(ocr_texts):
            bbox = t.get("bounding_box") or t.get("bbox")
            if not bbox or len(bbox) != 4:
                continue
            raw_txt = t.get("cleaned_text") or t.get("text") or t.get("raw_ocr_text") or ""
            parsed = parse_functional_tag(raw_txt)

            # In standard mode, require a tag-like pattern; in flexible mode, accept any non-empty text
            if filter_mode == "standard":
                if not parsed:
                    continue
            else:
                if not parsed:
                    cleaned = clean_ocr_text(raw_txt)
                    if len(cleaned) < 2:
                        continue
                    parsed = {
                        "full_tag": cleaned,
                        "isa_code": "CUSTOM",
                        "canonical_name": f"Callout ({cleaned})",
                        "category": "OTHER",
                        "description": "Unclassified text label"
                    }

            valid_tags.append({
                "id": t.get("balloon_number") or idx + 1,
                "text": parsed["full_tag"],
                "isa_code": parsed["isa_code"],
                "canonical_name": parsed["canonical_name"],
                "category": parsed["category"],
                "description": parsed["description"],
                "confidence": t.get("confidence", 1.0),
                "bbox": bbox,
                "center": bbox_center(bbox),
                "raw_tag": t
            })

        num_symbols = len(valid_symbols)
        num_tags = len(valid_tags)

        # Early exit if both sets are empty
        if num_symbols == 0 and num_tags == 0:
            return {
                "associations": [],
                "orphan_tags": [],
                "untagged_symbols": [],
                "bom_inventory": {},
                "metrics": {
                    "total_symbols": 0,
                    "total_tags": 0,
                    "matched_count": 0,
                    "association_rate_pct": 0.0,
                    "orphan_tag_count": 0,
                    "untagged_symbol_count": 0
                }
            }

        # 3. Apply custom user-assigned mappings first
        associations = []
        matched_symbol_indices = set()
        matched_tag_indices = set()

        if custom_mappings:
            for s_idx, sym in enumerate(valid_symbols):
                s_id = str(sym["id"])
                if s_id in custom_mappings:
                    m_data = custom_mappings[s_id]
                    if not m_data or not isinstance(m_data, dict):
                        continue
                    m_tag_text = m_data.get("tag_text") or ""
                    m_tag_id = m_data.get("tag_id")
                    if not m_tag_text and m_tag_id is None:
                        continue

                    found_tag = None
                    found_t_idx = None
                    for t_idx, tag in enumerate(valid_tags):
                        if (m_tag_id is not None and str(tag["id"]) == str(m_tag_id)) or \
                           (m_tag_text and tag["text"].strip().lower() == m_tag_text.strip().lower()):
                            found_tag = tag
                            found_t_idx = t_idx
                            break

                    sx, sy = sym["center"]
                    if found_tag:
                        tx, ty = found_tag["center"]
                        t_bbox = found_tag["bbox"]
                        t_code = found_tag["isa_code"]
                        t_canon = m_data.get("canonical_name") or found_tag["canonical_name"]
                        t_cat = found_tag["category"]
                        t_desc = found_tag["description"]
                        t_conf = found_tag["confidence"]
                        t_dist = edge_to_edge_distance(sym["bbox"], found_tag["bbox"])
                        matched_tag_indices.add(found_t_idx)
                    else:
                        parsed = parse_functional_tag(m_tag_text) or {
                            "isa_code": "CUSTOM",
                            "canonical_name": f"{sym['symbol_type'].title()} ({m_tag_text})",
                            "category": sym["symbol_type"],
                            "description": "User-assigned custom tag"
                        }
                        tx, ty = sx + 25, sy - 25
                        t_bbox = [tx - 15, ty - 10, 30, 20]
                        t_code = parsed.get("isa_code", "CUSTOM")
                        t_canon = m_data.get("canonical_name") or parsed.get("canonical_name", m_tag_text)
                        t_cat = parsed.get("category", sym["symbol_type"])
                        t_desc = parsed.get("description", "User-assigned tag")
                        t_conf = 1.0
                        t_dist = 0.0

                    associations.append({
                        "association_id": len(associations) + 1,
                        "symbol_id": sym["id"],
                        "symbol_type": sym["symbol_type"],
                        "symbol_bbox": sym["bbox"],
                        "symbol_center": {"x": round(sx, 1), "y": round(sy, 1)},
                        "tag_id": found_tag["id"] if found_tag else (99000 + len(associations)),
                        "tag_text": m_tag_text or (found_tag["text"] if found_tag else ""),
                        "isa_code": t_code,
                        "canonical_name": t_canon,
                        "component_category": t_cat,
                        "description": t_desc,
                        "tag_bbox": t_bbox,
                        "tag_center": {"x": round(tx, 1), "y": round(ty, 1)},
                        "spatial_distance": round(t_dist, 1),
                        "confidence": round(min(sym["confidence"], t_conf), 3),
                        "manual": True,
                        "connector_vector": {
                            "from": {"x": round(sx, 1), "y": round(sy, 1)},
                            "to": {"x": round(tx, 1), "y": round(ty, 1)}
                        }
                    })
                    matched_symbol_indices.add(s_idx)

        # 4. Build Cost Matrix for remaining unmatched items
        if num_symbols > 0 and num_tags > 0:
            cost_matrix = np.full((num_symbols, num_tags), fill_value=threshold * 5.0, dtype=np.float64)
            for i, sym in enumerate(valid_symbols):
                if i in matched_symbol_indices:
                    cost_matrix[i, :] = 1e9
                    continue
                for j, tag in enumerate(valid_tags):
                    if j in matched_tag_indices:
                        cost_matrix[:, j] = 1e9
                        continue
                    dist = edge_to_edge_distance(sym["bbox"], tag["bbox"])
                    
                    sym_cat = sym["symbol_type"]
                    tag_cat = tag["category"]
                    if (sym_cat == "VALVE" and tag_cat == "VALVE") or \
                       (sym_cat == "INSTRUMENT" and tag_cat == "INSTRUMENT") or \
                       (sym_cat in ["EQUIPMENT", "PUMP", "TANK", "MOTOR"] and tag_cat == "EQUIPMENT"):
                        dist *= 0.85

                    cost_matrix[i, j] = dist

            # 5. Solve Optimal Bipartite Assignment (Hungarian Algorithm)
            row_ind, col_ind = linear_sum_assignment(cost_matrix)

            for r, c in zip(row_ind, col_ind):
                if r in matched_symbol_indices or c in matched_tag_indices:
                    continue
                dist = cost_matrix[r, c]
                if dist <= threshold:
                    sym = valid_symbols[r]
                    tag = valid_tags[c]

                # Connector line vector endpoints: Center of symbol to closest edge of tag
                sx, sy = sym["center"]
                tx, ty = tag["center"]

                associations.append({
                    "association_id": len(associations) + 1,
                    "symbol_id": sym["id"],
                    "symbol_type": sym["symbol_type"],
                    "symbol_bbox": sym["bbox"],
                    "symbol_center": {"x": round(sx, 1), "y": round(sy, 1)},
                    "tag_id": tag["id"],
                    "tag_text": tag["text"],
                    "isa_code": tag["isa_code"],
                    "canonical_name": tag["canonical_name"],
                    "component_category": tag["category"],
                    "description": tag["description"],
                    "tag_bbox": tag["bbox"],
                    "tag_center": {"x": round(tx, 1), "y": round(ty, 1)},
                    "spatial_distance": round(dist, 1),
                    "confidence": round(min(sym["confidence"], tag["confidence"]), 3),
                    "connector_vector": {
                        "from": {"x": round(sx, 1), "y": round(sy, 1)},
                        "to": {"x": round(tx, 1), "y": round(ty, 1)}
                    }
                })
                matched_symbol_indices.add(r)
                matched_tag_indices.add(c)

        # 5. Extract Unmatched Orphans and Untagged Components
        untagged_symbols = [
            valid_symbols[i] for i in range(num_symbols) if i not in matched_symbol_indices
        ]
        orphan_tags = [
            valid_tags[j] for j in range(num_tags) if j not in matched_tag_indices
        ]

        # 6. Aggregate Bill of Materials (BOM) Inventory
        bom_inventory = self._compile_bom_inventory(associations, untagged_symbols)

        # 7. Compute Association Performance Metrics
        metrics = {
            "total_symbols": num_symbols,
            "total_tags": num_tags,
            "matched_count": len(associations),
            "association_rate_pct": round((len(associations) / max(num_symbols, 1)) * 100.0, 1),
            "orphan_tag_count": len(orphan_tags),
            "untagged_symbol_count": len(untagged_symbols),
            "mean_association_distance": round(
                float(np.mean([a["spatial_distance"] for a in associations])) if associations else 0.0, 1
            )
        }

        return {
            "associations": associations,
            "orphan_tags": orphan_tags,
            "untagged_symbols": untagged_symbols,
            "bom_inventory": bom_inventory,
            "metrics": metrics
        }

    @staticmethod
    def _compile_bom_inventory(
        associations: List[Dict[str, Any]],
        untagged_symbols: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Compiles hierarchical Bill of Materials count dictionary."""
        inventory: Dict[str, Dict[str, Any]] = {}

        for a in associations:
            canonical = a["canonical_name"]
            isa_code = a["isa_code"]
            cat = a["component_category"]

            key = f"{canonical} ({isa_code})" if isa_code != "CUSTOM" else canonical
            if key not in inventory:
                inventory[key] = {
                    "canonical_name": canonical,
                    "isa_code": isa_code,
                    "category": cat,
                    "count": 0,
                    "tags": [],
                    "description": a["description"]
                }
            inventory[key]["count"] += 1
            inventory[key]["tags"].append(a["tag_text"])

        # Include untagged symbols grouped by symbol category
        for u in untagged_symbols:
            stype = u["symbol_type"].title()
            key = f"Untagged {stype}"
            if key not in inventory:
                inventory[key] = {
                    "canonical_name": f"Unidentified {stype}",
                    "isa_code": "N/A",
                    "category": u["symbol_type"],
                    "count": 0,
                    "tags": [],
                    "description": f"Detected {u['symbol_type']} without associated tag callout"
                }
            inventory[key]["count"] += 1

        return inventory


# ==============================================================================
# 5. Export Utilities (BOM to CSV & JSON)
# ==============================================================================
def export_bom_csv(bom_inventory: Dict[str, Any], filepath: str) -> str:
    """Exports Bill of Materials inventory to CSV."""
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Item #", "Canonical Component Name", "ISA Code", "Category", "Quantity (Count)", "Associated Tag Numbers", "Engineering Description"])
        for idx, (name, item) in enumerate(sorted(bom_inventory.items(), key=lambda x: x[1]["count"], reverse=True), start=1):
            tag_str = "; ".join(item["tags"][:25])
            if len(item["tags"]) > 25:
                tag_str += f" (+{len(item['tags']) - 25} more)"
            writer.writerow([
                idx,
                item["canonical_name"],
                item["isa_code"],
                item["category"],
                item["count"],
                tag_str,
                item["description"]
            ])
    return filepath
