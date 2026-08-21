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
        Normalizes OCR text substitutions into proper engineering symbols and formatting.
        Preserves standard text and numbers without distortion.
        """
        if not text:
            return ""

        s = text.strip()

        # 1. Clean multi-spaces and control chars
        s = re.sub(r'[ \t]+', ' ', s)

        # 2. Tolerances: +/- , +|- , + - -> ±
        s = re.sub(r'\+/\-|\+\|\-|\+\s*\-', '±', s)

        # 3. Currency $ misread for Diameter Ø: $6.40, $2.00, $6.50, $25.4 -> Ø6.40, Ø2.00
        s = re.sub(r'^\$\s*(?=[1-9]\d*(?:\.\d+)?|\d+\.\d+)', 'Ø', s)
        s = re.sub(r'(?<=\s)\$\s*(?=[1-9]\d*(?:\.\d+)?|\d+\.\d+)', 'Ø', s)

        # 4. Explicit Diameter Keywords & Codes: DIA, DIA., DIAM, DIAM., %%c, %%C -> Ø
        s = re.sub(r'\b(?:DIA\.?|dia\.?|DIAM\.?|diam\.?)\s*(?=\d)', 'Ø', s)
        s = re.sub(r'%%[cC]\s*(?=\d)', 'Ø', s)
        s = re.sub(r'[⌀Ø\u00d8\u2300\u0278]', 'Ø', s)

        # 5. Letter e, E, o, O, Q, @ misread as Ø in diameter callouts: e20, E20, e10.5, (e20), @25.4 -> Ø20
        s = re.sub(r'^[eEoOQ@]\s*(?=[1-9]\d*(?:\.\d+)?\b)', 'Ø', s)
        s = re.sub(r'\(e(?=[1-9])', '(Ø', s, flags=re.IGNORECASE)
        s = re.sub(r'\(o(?=[1-9])', '(Ø', s, flags=re.IGNORECASE)

        # 6. Leading Zero '0' misread as Diameter symbol Ø in dimension callouts (e.g. 022.8, 020, 010.5, 09.72, 03.66, 06.5)
        # Never triggers on decimals starting with '0.' (like 0.1, 0.05) or dates (2016-03-07, 03/11/2022) or alphanumeric part numbers (KC18BB065)
        if not re.search(r'[-/]\d{2}', s) and not re.search(r'[A-Za-z]\d{2,}', s):
            s = re.sub(r'^(?:(\d+[xX\-]\s*))?0(?=[1-9]\d*(?:\.\d+)?|[1-9]\.\d+)', r'\g<1>Ø', s)

        # 4. Critical / Diamond Inspection Dimension: D26.95, D>26.95, <>26.95 -> ◇ 26.95
        s = re.sub(r'^(?:D>|D|<[>-]?)\s*(?=\d{2}\.)', '◇ ', s)

        # 5. GD&T Feature Control Frame: r 00.13 A, r 0.13 A, r 0.1 A -> [ ⟂ | 0.13 | A ]
        s = re.sub(r'^(?:r\s*0?0?\.|r\s*0\.)(\d{1,3})\s*([A-Z])\b', r'[ ⟂ | 0.\1 | \2 ]', s)
        s = re.sub(r'^(?:r\s*0?0?\.|r\s*0\.)(\d{1,3})\b', r'[ ⟂ | 0.\1 ]', s)

        # 6. Radii: P15.0, p15.0, r a15.0, R. 15.0, RO.3 -> R0.3
        s = re.sub(r'\bR[oO]\.', 'R0.', s)
        s = re.sub(r'\bSR\s*(?=\d)', 'SR', s, flags=re.IGNORECASE)  # Spherical Radius
        s = re.sub(r'\bCR\s*(?=\d)', 'CR', s, flags=re.IGNORECASE)  # Controlled Radius
        s = re.sub(r'^P(?=\d+\.?\d*)', 'R', s)
        s = re.sub(r'\bP(?=\d+\.?\d*)', 'R', s)
        s = re.sub(r'\br\s*a?\s*(?=\d|\.)', 'R', s)
        s = re.sub(r'\bR\.\s*(?=\d)', 'R', s)

        # 7. Angles: 90*, 90 deg, 90.0*, (90*) -> 90°
        s = re.sub(r'(\d+(?:\.\d+)?)\s*(?:\*|deg\b|DEG\b)', r'\1°', s)
        s = re.sub(r'°+', '°', s)

        # 8. Chamfers: C 2.0, CHAMFER 2x45 -> C2.0
        s = re.sub(r'\bCHAMFER\s*', 'C', s, flags=re.IGNORECASE)
        s = re.sub(r'\bCHAM\s*', 'C', s, flags=re.IGNORECASE)

        # 9. GD&T Parallelism / Slashes
        s = re.sub(r'/{2,6}', '⫽', s)

        # 10. Disentangle glued symmetrical tolerance: e.g. 11.850.05 -> 11.85 ±0.05, 4.50.1 -> 4.5 ±0.1
        s = re.sub(r'(\d+\.\d{2})0\.(\d{2})\b', r'\1 ±0.\2', s)
        s = re.sub(r'(\d+\.\d{1})0\.(\d{1,2})\b', r'\1 ±0.\2', s)

        # 11. Space-separated dimension & tolerance: e.g. Ø22.8 0.1 -> Ø22.8 ±0.1, Ø10.5 0.1 -> Ø10.5 ±0.1, Ø9.72 0.02 -> Ø9.72 ±0.02
        s = re.sub(r'([Ø◇R]\d+(?:\.\d+)?)\s+([01]\.\d{1,3})\b', r'\1 ±\2', s)

        # 12. Symmetric plus tolerance without minus sign: e.g. 20+2 -> 20 ±2
        s = re.sub(r'\b(\d+(?:\.\d+)?)\s*\+\s*(\d+(?:\.\d+)?)\b', r'\1 ±\2', s)

        # 13. GD&T Standalone abbreviations: SYM -> [ ⌯ ]
        if s.strip().upper() == "SYM":
            s = "[ ⌯ ]"

        # 14. Depth & Hole callouts
        s = re.sub(r'\b(?:DEPTH|DP|THRU|THROUGH)\b', lambda m: m.group(0).upper(), s, flags=re.IGNORECASE)

        # 15. Deduplicate repeated consecutive words/tokens (e.g. "A A" -> "A", "4 4" -> "4")
        words = s.split()
        dedup_words = []
        for w in words:
            if not dedup_words or w.upper() != dedup_words[-1].upper():
                dedup_words.append(w)
        s = " ".join(dedup_words)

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
        # 3. Check for Notes / Drawing Metadata First
        # -------------------------------------------------------------
        if any(word in cleaned_inner.upper() for word in [
            "NOTE", "MATERIAL", "FINISH", "HEAT", "TOLERANCE", "TITLE", "SCALE", "BURR", "APPROVED", "DRAWING", "CUSTOMER", "SPEC", "ISO", "DIN", "ANSI", "QTY", "REV"
        ]) or any('\uac00' <= char <= '\ud7a3' for char in cleaned_inner):
            result["type"] = "NOTE"
            result["notes"] = cleaned_inner
            return result

        # -------------------------------------------------------------
        # 4. Check for Surface Roughness / Finish: 12.5S, Ra 3.2, Ra 1.6, Rz 25, Rq 0.8
        # -------------------------------------------------------------
        surf_match = re.search(r'\b(\d+\.?\d*)\s*S\b', cleaned_inner)
        if surf_match:
            result["type"] = "SURFACE_FINISH"
            result["nominal"] = float(surf_match.group(1))
            result["notes"] = f"Surface Roughness {surf_match.group(1)}S"
            return result

        ra_match = re.search(r'\b(Ra|Rz|Rq|Ry)\s*([0-9]+\.?[0-9]*)\b', cleaned_inner, re.IGNORECASE)
        if ra_match:
            result["type"] = "SURFACE_FINISH"
            result["nominal"] = float(ra_match.group(2))
            result["notes"] = f"{ra_match.group(1).upper()} {ra_match.group(2)} µm"
            return result

        # -------------------------------------------------------------
        # 5. Check for Threads: M10x1.5, 1/4-20 UNC, G 1/2, NPT 3/8
        # -------------------------------------------------------------
        m_thread = cls.METRIC_THREAD_PATTERN.search(cleaned_inner)
        if m_thread:
            result["type"] = "THREAD"
            result["thread_spec"] = m_thread.group(1).upper()
            return result

        u_thread = cls.UNIFIED_THREAD_PATTERN.search(cleaned_inner)
        if u_thread:
            result["type"] = "THREAD"
            result["thread_spec"] = u_thread.group(0).upper()
            result["units"] = "inch"
            return result

        p_thread = cls.PIPE_THREAD_PATTERN.search(cleaned_inner)
        if p_thread:
            result["type"] = "THREAD"
            result["thread_spec"] = p_thread.group(0).upper()
            return result

        # -------------------------------------------------------------
        # 6. Check for Diameters (Ø, ◇), Radii (R/SR/CR), Chamfers (C), Angles (°)
        # -------------------------------------------------------------
        is_diamond = '◇' in cleaned_inner
        is_diameter = 'Ø' in cleaned_inner
        is_radius = bool(re.search(r'\b(?:SR|CR|R)\s*\d', cleaned_inner, re.IGNORECASE))
        is_angle = '°' in cleaned_inner or 'deg' in cleaned_inner.lower() or 'vr angle' in cleaned_inner.lower()
        is_chamfer = bool(re.search(r'\bC\s*\d', cleaned_inner)) or bool(re.search(r'\b\d+(?:\.\d+)?\s*[xX]\s*45°?', cleaned_inner))

        if is_diamond or is_diameter:
            result["type"] = "DIAMETER"
        elif is_radius:
            result["type"] = "RADIUS"
        elif is_angle:
            result["type"] = "ANGLE"
        elif is_chamfer:
            result["type"] = "CHAMFER"

        # -------------------------------------------------------------
        # 7. Check for GD&T Feature Control Frame: [ ⟂ | 0.13 | A ], [ ⌖ | Ø0.05 | A | B ]
        # -------------------------------------------------------------
        gdt_info = cls._parse_gdt(cleaned_inner)
        if gdt_info:
            result["type"] = "GDT"
            result["gdt_info"] = gdt_info
            result["cleaned_text"] = gdt_info["formatted_frame"]
            return result

        # -------------------------------------------------------------
        # 8. Extract Numeric Dimension & Tolerances
        # -------------------------------------------------------------
        cls._extract_numeric_tolerances(cleaned_inner, result)

        if result["type"] == "UNKNOWN":
            if result["nominal"] is not None:
                result["type"] = "LINEAR"
            elif len(cleaned_inner) > 15:
                result["type"] = "NOTE"

        return result

    @classmethod
    def _extract_numeric_tolerances(cls, text: str, result: Dict[str, Any]):
        """
        Extracts nominal, symmetrical/asymmetrical tolerance values, and limits.
        """
        # A. Symmetrical Tolerance: 50.0 ±0.05 or Ø25 ± 0.1 or 4.5 ±0.1
        sym_match = re.search(r'([0-9]+\.?[0-9]*)\s*±\s*([0-9]+\.?[0-9]*)', text)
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
        Parses Geometric Dimensioning & Tolerancing (GD&T) Feature Control Frames according to ASME Y14.5 / ISO 1101.
        """
        # Match standard GD&T patterns or OCR lookalike frames
        is_gdt = False
        matched_char = None
        matched_sym = None

        for char_name, symbols in cls.GDT_SYMBOLS.items():
            for sym in symbols:
                if sym in text:
                    is_gdt = True
                    matched_char = char_name
                    matched_sym = symbols[0]
                    break
            if is_gdt:
                break

        # Check for datum-anchored frames enclosed in brackets: e.g. "[ 0.13 A ]", "[ 0.05 A B ]"
        datum_frame_match = re.search(r'\[\s*(?:[⟂⌖⫽∠⏥—○⌭⌓⌒◎⌯↗⌰]\s*\|?\s*)?([0-9]+\.?[0-9]*)\s*\|?\s*([A-Z])(?:\s*\|?\s*([A-Z]))?\s*\]', text)
        if not is_gdt and datum_frame_match:
            is_gdt = True
            matched_char = "PERPENDICULARITY"
            matched_sym = "⟂"

        if is_gdt:
            # Extract tolerance value e.g. 0.13, 0.05, Ø0.02
            tol_match = re.search(r'(?:Ø|⌀)?\s*([0-9]+\.?[0-9]*)', text)
            tol_val = float(tol_match.group(1)) if tol_match else None

            # Extract material condition modifier: MMC (M), LMC (L), RFS (S), Tangent (T), Projected (P)
            mat_cond = None
            if "Ⓜ" in text or "(M)" in text or "[M]" in text:
                mat_cond = "MMC"
            elif "Ⓛ" in text or "(L)" in text or "[L]" in text:
                mat_cond = "LMC"
            elif "Ⓡ" in text or "(S)" in text or "[S]" in text:
                mat_cond = "RFS"

            # Extract datums: A, B, C, D, E, F
            datums = re.findall(r'\b([A-Z])\b', text)
            # Remove characteristic letters if mistakenly matched
            datums = [d for d in datums if d not in ["R", "C", "M", "L", "S", "D", "N", "P"]]

            # Format standard ASME Y14.5 control frame string
            frame_parts = [f"{matched_sym}"]
            if tol_val is not None:
                mod_str = f" Ⓜ" if mat_cond == "MMC" else (f" Ⓛ" if mat_cond == "LMC" else "")
                frame_parts.append(f"{tol_val}{mod_str}")
            for d in datums:
                frame_parts.append(f"{d}")

            formatted = f"[ {' | '.join(frame_parts)} ]"

            return {
                "characteristic": matched_char,
                "symbol": matched_sym,
                "tolerance_value": tol_val,
                "material_condition": mat_cond,
                "datums": datums,
                "formatted_frame": formatted
            }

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
