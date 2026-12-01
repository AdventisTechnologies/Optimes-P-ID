"""Non-destructive P&ID identifier validation against the supplied draft profile.

The attached PID-STD-VAL-001 document is explicitly a draft template. These
checks record profile evidence and review requirements; they do not certify
conformance to ISA, ISO, API, ASME, IEC, or other normative standards.
"""

import re
from typing import Any, Dict


PROFILE_ID = "PID-STD-VAL-001"
PROFILE_REVISION = "00"
PROFILE_STATUS = "DRAFT_FOR_ENGINEERING_REVIEW"

# Typical examples listed in the supplied draft document. Project approval is
# still required before treating any of these as an authoritative tag list.
DRAFT_VALVE_TAGS = {
    "HV": "manual valve (draft section 3.1)",
    "MOV": "motor-operated valve (draft section 3.2)",
    "AOV": "air-operated valve (draft section 3.2)",
    "SOV": "solenoid valve (draft section 3.2)",
    "HOV": "hydraulic-operated valve (draft section 3.2)",
    "XV": "automatic on/off valve (draft section 3.2)",
    "SDV": "shutdown valve (draft section 3.2)",
    "ESDV": "emergency shutdown valve (draft section 3.2)",
    "FCV": "flow control valve (draft section 3.3)",
    "PCV": "pressure control valve (draft section 3.3)",
    "LCV": "level control valve (draft section 3.3)",
    "TCV": "temperature control valve (draft section 3.3)",
    "PDCV": "differential-pressure control valve (draft section 3.3)",
    "PSV": "pressure safety valve (draft section 3.5)",
    "PRV": "pressure relief valve (draft section 3.5)",
    "PVRV": "pressure/vacuum relief valve (draft section 3.5)",
    "TRV": "thermal relief valve (draft section 3.5)",
    "RD": "rupture disc (draft section 3.5)",
}

# Project-specific drawing-number form observed in this repository. This is
# not a format defined by the supplied draft or a universal ISA/ISO rule.
PROJECT_DRAWING_NUMBER_RE = re.compile(
    r"^\d{3,}-[A-Z]{1,6}-PID-\d{2,}(?:-[A-Z0-9]+)*$", re.IGNORECASE
)

TAG_PREFIX_RE = re.compile(
    r"^(?:[A-Z0-9]+-)*([A-Z][A-Z0-9]{0,5})[-\s]+"
    r"\d{1,8}[A-Z]?(?:/[A-Z])?(?:-[A-Z0-9]+)*$",
    re.IGNORECASE,
)


def validate_pid_classification(text: str, parsed: Dict[str, Any]) -> Dict[str, Any]:
    """Return traceable draft-profile evidence without changing parser output."""
    raw = str(text or "").strip()
    normalized = re.sub(r"\s+", "", raw).upper()
    category = str(parsed.get("type") or "UNKNOWN").upper()
    result: Dict[str, Any] = {
        "profile_id": PROFILE_ID,
        "profile_revision": PROFILE_REVISION,
        "profile_status": PROFILE_STATUS,
        "observed_category": category,
        "suggested_category": category,
        "validation_status": "REVIEW_REQUIRED",
        "rule_id": "NO_APPROVED_PROFILE_RULE",
        "rule_source": "Supplied draft profile; not an approved normative rule",
        "evidence": raw,
        "review_required": True,
        "limitations": [],
    }

    if category in {"VALVE", "EQUIPMENT", "PUMP", "TANK", "MOTOR", "INSTRUMENT", "COMPONENT", "OBJECT"} and normalized == category:
        result.update({
            "validation_status": "SYMBOL_CLASSIFICATION_NOT_TAG_ID",
            "rule_id": "YOLO_SYMBOL_CLASSIFICATION",
            "review_required": False,
        })
        return result

    if PROJECT_DRAWING_NUMBER_RE.fullmatch(normalized):
        result.update({
            "suggested_category": "NOTE",
            "validation_status": "PROJECT_DRAWING_REFERENCE_MATCH",
            "rule_id": "PROJECT_PID_DRAWING_NUMBER_FORMAT",
            "rule_source": "Repository project convention; not defined by attached draft",
            "review_required": False,
            "limitations": ["Classification uses the project's document-number form; confirm title-block context."],
        })
        return result

    tag_match = TAG_PREFIX_RE.fullmatch(raw.upper())
    if tag_match:
        prefix = tag_match.group(1).upper()
        if prefix in DRAFT_VALVE_TAGS:
            result.update({
                "suggested_category": "VALVE_TAG",
                "validation_status": "DRAFT_PROFILE_EXAMPLE_MATCH_REQUIRES_APPROVAL",
                "rule_id": "DRAFT_VALVE_PREFIX_AND_SEQUENCE",
                "rule_source": DRAFT_VALVE_TAGS[prefix],
                "matched_prefix": prefix,
                "review_required": True,
                "limitations": [
                    "The supplied profile is draft and identifies these prefixes as typical examples, not universal rules.",
                    "Confirm the approved project tag philosophy and instrument/valve index.",
                ],
            })
            return result

    if category in {"LINE", "PROCESS_LINE"}:
        result.update({
            "validation_status": "LINE_FORMAT_NOT_DEFINED_IN_DRAFT_PROFILE",
            "rule_id": "LINE_NUMBER_REQUIRES_PROJECT_LINE_LIST",
            "rule_source": "Draft section 11 treats line_number as a register field but gives no syntax",
            "limitations": ["Validate the line identifier against the approved project line list or numbering specification."],
        })
    elif category in {"INSTRUMENT", "INSTRUMENT_TAG"}:
        result.update({
            "validation_status": "ISA_AND_INSTRUMENT_INDEX_CHECK_REQUIRED",
            "rule_id": "INSTRUMENT_IDENTIFICATION_REQUIRES_APPROVED_REFERENCE",
            "rule_source": "Draft sections 2 and 3.3 refer to the adopted ISA-5.1 edition and approved instrument index",
            "limitations": ["The draft examples do not constitute the instrument index or a complete ISA-5.1 validator."],
        })
    elif category in {"NOTE", "DRAWING_NOTE"}:
        result.update({
            "validation_status": "NOT_AN_IDENTIFIER_CANDIDATE",
            "rule_id": "OCR_NOTE_CLASSIFICATION",
            "review_required": False,
        })
    elif category in {"VALVE", "VALVE_TAG"}:
        result.update({
            "validation_status": "NOT_LISTED_IN_DRAFT_EXAMPLES_REQUIRES_PROJECT_REVIEW",
            "rule_id": "PROJECT_VALVE_TAG_APPROVAL_REQUIRED",
            "limitations": ["Do not reject or relabel an existing project tag solely because it is absent from the draft examples."],
        })

    return result
