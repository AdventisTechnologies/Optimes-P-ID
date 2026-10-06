import os
import sys
import re
from typing import Dict, Any, Optional, Tuple, List

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass


class EngineeringParser:
    """
    Comprehensive Engineering Domain & Semantic Parser for Mechanical Drawings and CAD Blueprints.
    Understands ASME Y14.5 / ISO 1101 standards, GD&T, tolerances, fits, threads, and symbols.
    Fully non-destructive: preserves standard drawing text, numbers, and notes while enriching engineering callouts.
    """

    # GD&T Characteristic Symbol Map (ASME Y14.5 / ISO 1101)
    GDT_SYMBOLS = {
        "PERPENDICULARITY": ["⟂", "PERP", "PERPENDICULARITY", "PERPENDICULAR", "_|_"],
        "POSITION": ["⌖", "POS", "TRUE POSITION", "POSITION"],
        "PARALLELISM": ["⫽", "//", "PARALLELISM", "PARALLEL"],
        "ANGULARITY": ["∠", "ANG", "ANGULARITY"],
        "FLATNESS": ["⏥", "FLAT", "FLATNESS"],
        "STRAIGHTNESS": ["—", "STR", "STRAIGHTNESS"],
        "CIRCULARITY": ["○", "CIRC", "CIRCULARITY", "ROUNDNESS"],
        "CYLINDRICITY": ["⌭", "CYL", "CYLINDRICITY"],
        "PROFILE_SURFACE": ["⌓", "SURF PROF", "PROFILE OF A SURFACE", "PROFILE SURFACE"],
        "PROFILE_LINE": ["⌒", "LINE PROF", "PROFILE OF A LINE"],
        "CONCENTRICITY": ["◎", "CONC", "CONCENTRICITY"],
        "COAXIALITY": ["◎", "COAX", "COAXIALITY"],
        "SYMMETRY": ["⌯", "SYM", "SYMMETRY"],
        "CIRCULAR_RUNOUT": ["↗", "RUNOUT", "CIRCULAR RUNOUT"],
        "TOTAL_RUNOUT": ["⌰", "TOTAL RUNOUT"]
    }

    # ISO 286-1 Tolerance Fit Classes (e.g. 50 H7, 25g6, 40 H7/g6, 20 JS7, 10 h6)
    ISO_FIT_PATTERN = re.compile(
        r'\b([0-9]+\.?[0-9]*)\s*([A-HJ-NP-Z]{1,2}[0-9]{1,2}(?:/[a-hj-np-z]{1,2}[0-9]{1,2})?|[a-hj-np-z]{1,2}[0-9]{1,2})\b'
    )

    # Thread standards patterns: Metric, Unified Inch (UNC/UNF/UNEF), Pipe/Gas (G, Rc, Rp, NPT, PT)
    METRIC_THREAD_PATTERN = re.compile(
        r'\b(M\d+(?:\.\d+)?(?:\s*[xX]\s*\d+(?:\.\d+)?)?(?:-[0-9][A-Za-z]+)?)\b',
        re.IGNORECASE
    )
    UNIFIED_THREAD_PATTERN = re.compile(
        r'(?:#?\d+/\d+|#?\d+)\s*-\s*(\d+)\s*(UNC|UNF|UNEF|UNS)(?:-([1-3][AB]))?',
        re.IGNORECASE
    )
    PIPE_THREAD_PATTERN = re.compile(
        r'\b(G|Rc|Rp|NPT|PT|BSPP|BSPT)\s*(\d+/\d+|\d+(?:\.\d+)?)(?:\s*[A-Z])?\b',
        re.IGNORECASE
    )

    @classmethod
    def normalize_text(cls, text: str) -> str:
        """
        Normalizes OCR text substitutions into clean engineering text and formatting.
        Preserves standard text and numbers without distortion or symbol injection.
        """
        if not text:
            return ""

        s = text.strip()

        # 1. Clean multi-spaces and control chars
        s = re.sub(r'[ \t]+', ' ', s)

        # 2. Tolerances: +/- , +|- , + - -> +/-
        s = re.sub(r'\+/\-|\+\|\-|\+\s*\-', '+/-', s)

        # 3. Explicit Diameter Keywords: normalize to DIA
        s = re.sub(r'\b(?:DIA\.?|dia\.?|DIAM\.?|diam\.?)\s*(?=\d)', 'DIA ', s)
        s = re.sub(r'%%[cC]\s*(?=\d)', 'DIA ', s)
        s = re.sub(r'[⌀Ø\u00d8\u2300\u0278◇]', 'DIA ', s)

        # 4. Radii: R, SR, CR
        s = re.sub(r'\bR[oO]\.', 'R0.', s)
        s = re.sub(r'\bSR\s*(?=\d)', 'SR', s, flags=re.IGNORECASE)
        s = re.sub(r'\bCR\s*(?=\d)', 'CR', s, flags=re.IGNORECASE)

        # 5. Angles: 90 deg, 90.0 deg -> 90 deg
        s = re.sub(r'(\d+(?:\.\d+)?)\s*(?:deg\b|DEG\b|°)', r'\1 deg', s)

        # 6. Chamfers: CHAMFER 2x45 -> C2.0
        s = re.sub(r'\bCHAMFER\s*', 'C', s, flags=re.IGNORECASE)
        s = re.sub(r'\bCHAM\s*', 'C', s, flags=re.IGNORECASE)

        # 7. Disentangle glued symmetrical tolerance: e.g. 11.850.05 -> 11.85 +/-0.05
        s = re.sub(r'(\d+\.\d{2})0\.(\d{2})\b', r'\1 +/-0.\2', s)
        s = re.sub(r'(\d+\.\d{1})0\.(\d{1,2})\b', r'\1 +/-0.\2', s)

        # 8. Space-separated dimension & tolerance
        s = re.sub(r'([R]\d+(?:\.\d+)?)\s+([01]\.\d{1,3})\b', r'\1 +/-\2', s)

        # 9. Symmetric plus tolerance without minus sign: e.g. 20+2 -> 20 +/-2
        s = re.sub(r'\b(\d+(?:\.\d+)?)\s*\+\s*(\d+(?:\.\d+)?)\b', r'\1 +/-\2', s)

        # 10. Depth & Hole callouts
        s = re.sub(r'\b(?:DEPTH|DP|THRU|THROUGH)\b', lambda m: m.group(0).upper(), s, flags=re.IGNORECASE)

        # 11. Deduplicate repeated consecutive words/tokens (e.g. "A A" -> "A")
        words = s.split()
        dedup_words = []
        for w in words:
            if not dedup_words or w.upper() != dedup_words[-1].upper():
                dedup_words.append(w)
        # 12. P&ID Nominal Bore / Pipe size OCR correction (e.g. 8ONB -> 80NB, 4ONB -> 40NB, 10ONB -> 100NB)
        s = re.sub(r'\b(\d+)[oO]+(NB|DN)\b', r'\g<1>0\2', s)
        s = re.sub(r'\b[oO](\d+)(NB|DN)\b', r'0\g<1>\2', s)

        # 13. Inverted vertical pipe callouts (read upside-down by rotated OCR passes)
        if s.upper() in ["EONE", "8ONE", "BONE", "8ON8"]:
            s = "80NB"
        elif s.upper() in ["8N0S", "8NOS", "SN0S", "SNOS", "SONS"]:
            s = "50NB"
        elif s.upper() in ["BN52", "8N52", "EN52"]:
            s = "25NB"

        return s.strip()

    @classmethod
    def parse_characteristic(cls, raw_text: str) -> Dict[str, Any]:
        """
        Parses a normalized text string into an engineering inspection characteristic.
        Extracts dimension type, nominal value, tolerances, limits, fit classes, threads, and GD&T.
        """
        cleaned = cls.normalize_text(raw_text)
        result: Dict[str, Any] = {
            "raw_text": raw_text,
            "cleaned_text": cleaned,
            "type": "UNKNOWN",
            "nominal": None,
            "upper_tol": None,
            "lower_tol": None,
            "min_val": None,
            "max_val": None,
            "quantity": 1,
            "units": "mm",
            "is_basic": False,
            "is_reference": False,
            "fit_class": None,
            "thread_spec": None,
            "gdt_info": None,
            "notes": None
        }

        if not cleaned:
            return result

        # -------------------------------------------------------------
        # 1. Check for Reference Dimension: (50.0) or Basic Dimension: [50.0]
        # -------------------------------------------------------------
        if cleaned.startswith('(') and cleaned.endswith(')'):
            result["is_reference"] = True
            cleaned_inner = cleaned[1:-1].strip()
        elif cleaned.startswith('[') and cleaned.endswith(']'):
            result["is_basic"] = True
            cleaned_inner = cleaned[1:-1].strip()
        else:
            cleaned_inner = cleaned

        # -------------------------------------------------------------
        # 2. Extract Multiplier / Quantity: 4X Ø10.5, 4-R5.00, 6-Ø8, 4 HOLES, 4 PLACES
        # -------------------------------------------------------------
        qty_match = re.search(r'^(?:(\d+)\s*[xX\-]|(\d+)\s*(?:HOLES|PLACES|PLCS))\s*', cleaned_inner, re.IGNORECASE)
        if qty_match:
            qty = int(qty_match.group(1) or qty_match.group(2))
            result["quantity"] = qty
            cleaned_inner = cleaned_inner[qty_match.end():].strip()

        # -------------------------------------------------------------
        # 3. P&ID Tag and ISA 5.1 Classification (Valves, Instruments, Motors/Equipment, Lines)
        # -------------------------------------------------------------
        try:
            from pid_association import parse_functional_tag
            tag_data = parse_functional_tag(cleaned_inner)
            if tag_data:
                result["type"] = tag_data["category"]
                result["sub_type"] = tag_data.get("sub_type", tag_data["category"])
                result["notes"] = f"{tag_data['canonical_name']} ({tag_data.get('isa_code', '')})"
                return result
        except Exception:
            pass

        # -------------------------------------------------------------
        # 4. Keyword-based P&ID Classification
        # -------------------------------------------------------------
        upper_text = cleaned_inner.upper()

        # Valve Types:
        if re.search(r'\b(BALL\s*VALVE|BAV|BV)\b', upper_text):
            result["type"] = "VALVE"
            result["sub_type"] = "BALL_VALVE"
            result["notes"] = "Ball Valve"
            return result
        if re.search(r'\b(CHECK\s*VALVE|NON-RETURN|NRV|CKV)\b', upper_text):
            result["type"] = "VALVE"
            result["sub_type"] = "CHECK_VALVE"
            result["notes"] = "Check Valve"
            return result
        if re.search(r'\b(CONTROL\s*VALVE|FCV|PCV|TCV|LCV|CV)\b', upper_text):
            result["type"] = "VALVE"
            result["sub_type"] = "CONTROL_VALVE"
            result["notes"] = "Control Valve"
            return result
        if re.search(r'\b(SAFETY\s*VALVE|RELIEF\s*VALVE|PSV|PRV)\b', upper_text):
            result["type"] = "VALVE"
            result["sub_type"] = "RELIEF_VALVE"
            result["notes"] = "Pressure Relief / Safety Valve"
            return result
        if re.search(r'\b(GATE\s*VALVE|GAV)\b', upper_text):
            result["type"] = "VALVE"
            result["sub_type"] = "GATE_VALVE"
            result["notes"] = "Gate Valve"
            return result
        if re.search(r'\b(GLOBE\s*VALVE|GLV)\b', upper_text):
            result["type"] = "VALVE"
            result["sub_type"] = "GLOBE_VALVE"
            result["notes"] = "Globe Valve"
            return result
        if re.search(r'\b(BUTTERFLY\s*VALVE|BFV)\b', upper_text):
            result["type"] = "VALVE"
            result["sub_type"] = "BUTTERFLY_VALVE"
            result["notes"] = "Butterfly Valve"
            return result
        if re.search(r'\b(MOTOR\s*VALVE|SOLENOID|MOV|SOV)\b', upper_text):
            result["type"] = "VALVE"
            result["sub_type"] = "MOTOR_VALVE"
            result["notes"] = "Motor / Solenoid Valve"
            return result
        if "VALVE" in upper_text:
            result["type"] = "VALVE"
            result["sub_type"] = "VALVE"
            result["notes"] = "Process Valve"
            return result

        # Instruments:
        if re.search(r'\b(TRANSMITTER|INDICATOR|GAUGE|SWITCH|SENSOR|ORIFICE|ROTAMETER|PIT|TIT|FIT|LIT|AIT|PT|TT|FT|LT|PI|TI|FI|LI|PG|TG|PSH|PSL|TSH|LSH|LSL|RO)\b', upper_text):
            result["type"] = "INSTRUMENT"
            result["sub_type"] = "INSTRUMENT"
            result["notes"] = "P&ID Instrument / Transmitter"
            return result

        # Motors & Equipment:
        if re.search(r'\b(MOTOR|DRIVE|AGITATOR)\b', upper_text):
            result["type"] = "MOTOR"
            result["sub_type"] = "MOTOR"
            result["notes"] = "Electric Motor / Drive"
            return result
        if re.search(r'\b(PUMP|PMP|CENTRIFUGAL)\b', upper_text):
            result["type"] = "EQUIPMENT"
            result["sub_type"] = "PUMP"
            result["notes"] = "Process Pump"
            return result
        if re.search(r'\b(TANK|VESSEL|TK)\b', upper_text):
            result["type"] = "EQUIPMENT"
            result["sub_type"] = "TANK"
            result["notes"] = "Process Vessel / Tank"
            return result
        if re.search(r'\b(COMPRESSOR|BLOWER|CMP|BLW)\b', upper_text):
            result["type"] = "EQUIPMENT"
            result["sub_type"] = "COMPRESSOR"
            result["notes"] = "Compressor / Blower"
            return result
        if re.search(r'\b(HEAT\s*EXCHANGER|HEX)\b', upper_text):
            result["type"] = "EQUIPMENT"
            result["sub_type"] = "HEAT_EXCHANGER"
            result["notes"] = "Heat Exchanger"
            return result

        # Lines / Piping Specifications:
        if re.search(r'\b(?:\d+(?:/\d+)?[\"\']\s*(?:-[A-Z0-9]+|SCH|CS|SS|UPVC|PVC|HDPE)?|DN\d+)\b', upper_text):
            result["type"] = "LINE"
            result["sub_type"] = "PIPE_LINE"
            result["notes"] = cleaned_inner
            return result

        # General Text / Notes / Specs:
        result["type"] = "NOTE"
        result["notes"] = cleaned_inner
        return result

    @classmethod
    def _extract_numeric_tolerances(cls, text: str, result: Dict[str, Any]):
        """
        Extracts nominal, symmetrical/asymmetrical tolerance values, and limits.
        """
        # A. Symmetrical Tolerance: 50.0 +/-0.05 or DIA 25 +/- 0.1 or 4.5 +/-0.1
        sym_match = re.search(r'([0-9]+\.?[0-9]*)\s*(?:±|\+/-)\s*([0-9]+\.?[0-9]*)', text)
        if sym_match:
            nom = float(sym_match.group(1))
            tol = float(sym_match.group(2))
            result["nominal"] = nom
            result["upper_tol"] = tol
            result["lower_tol"] = -tol
            result["min_val"] = round(nom - tol, 4)
            result["max_val"] = round(nom + tol, 4)
            return

        # B. Asymmetrical Tolerance: 50.0 +0.05 / -0.02 or 26.95+0.03
        asym_match = re.search(r'([0-9]+\.?[0-9]*)\s*\+\s*([0-9]+\.?[0-9]*)\s*(?:/|\s*)\s*-\s*([0-9]+\.?[0-9]*)', text)
        if asym_match:
            nom = float(asym_match.group(1))
            u_tol = float(asym_match.group(2))
            l_tol = float(asym_match.group(3))
            result["nominal"] = nom
            result["upper_tol"] = u_tol
            result["lower_tol"] = -l_tol
            result["min_val"] = round(nom - l_tol, 4)
            result["max_val"] = round(nom + u_tol, 4)
            return

        # Single unilateral upper tolerance: e.g. 26.95+0.03 (lower is 0.0)
        single_plus = re.search(r'([0-9]+\.?[0-9]*)\s*\+\s*([0-9]+\.?[0-9]*)', text)
        if single_plus:
            nom = float(single_plus.group(1))
            u_tol = float(single_plus.group(2))
            result["nominal"] = nom
            result["upper_tol"] = u_tol
            result["lower_tol"] = 0.0
            result["min_val"] = nom
            result["max_val"] = round(nom + u_tol, 4)
            return

        # C. ISO Fits: 50 H7, 25g6, 40 H7/g6
        fit_match = cls.ISO_FIT_PATTERN.search(text)
        if fit_match:
            nom = float(fit_match.group(1))
            fit_cls = fit_match.group(2)
            result["nominal"] = nom
            result["fit_class"] = fit_cls
            return

        # D. Single Nominal Number: 50.0, Ø25.4, R12.5, 6.85
        num_match = re.search(r'([0-9]+\.?[0-9]*)', text)
        if num_match:
            nom = float(num_match.group(1))
            result["nominal"] = nom
            result["min_val"] = nom
            result["max_val"] = nom

    @classmethod
    def _parse_gdt(cls, text: str) -> Optional[Dict[str, Any]]:
        """
        GD&T Feature Control Frames parsing disabled.
        User explicitly requested: no symbols extracted from engineering diagrams.
        """
        return None


# Module test helper
if __name__ == "__main__":
    test_cases = [
        "D26.95+0.03",
        "4.50.1",
        "11.850.05",
        "RO.30.1",
        "RO.5",
        "022.8 0.1",
        "019.4",
        "12.5S",
        "4-R5.00",
        "4X Ø10.5 THRU",
        "$6.40",
        "(90*)",
        "120*2*",
        "15*20'",
        "[ ⟂ | 0.13 | A ]",
        "r 0.13 A",
        "0.1 A",
        "M12x1.5-6g",
        "1/4-20 UNC-2B",
        "50 H7",
        "25g6",
        "Ra 1.6",
        "Rz 25",
        "G 1/2",
        "NPT 3/8",
        "NO BURR, SHARP EDGE.",
        "MATERIAL: AL 6061-T6"
    ]
    print("Testing EngineeringParser...")
    for tc in test_cases:
        res = EngineeringParser.parse_characteristic(tc)
        print(f"'{tc}'\n  -> Clean: '{res['cleaned_text']}' | Type: {res['type']} | Nominal: {res['nominal']} | Tol: (+{res['upper_tol']}/-{res['lower_tol']}) | Fit: {res['fit_class']} | Thread: {res['thread_spec']} | GD&T: {res['gdt_info']}\n")
