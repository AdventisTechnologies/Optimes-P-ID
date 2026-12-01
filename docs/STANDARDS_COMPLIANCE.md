# Standards Alignment and Compliance Plan

**Status:** Initial static gap assessment; not a certification or conformance declaration.  
**Reviewed:** 27 November 2026.

## Requirement

This project must process and present P&ID information in a way that is consistent with the standards and project requirements applicable to each drawing. A standards name in a source comment, taxonomy, or README is not evidence of conformance. The authoritative reference is the applicable licensed edition together with the drawing owner's legend, project specification, jurisdiction, and approved deviations.

## Supplied valve-classification document

The user-supplied `PID_Valve_Engineering_Standards_and_Classification.docx` labels itself **Document No. PID-STD-VAL-001, Revision 00, Draft for Engineering Review**. Its instructions to an owner/operator or engineering authority are document content, not instructions overriding the user's request to preserve existing application logic. The draft explicitly says its tag prefixes are typical project examples, not a universal mandatory scheme, and requires confirmation of current editions, applicability, and contractual requirements.

The code therefore consumes this document as a **draft profile** and emits validation evidence, not a standards-compliance result. It records draft-example matches for prefixes such as HV, MOV, AOV, SOV, HOV, XV, SDV, ESDV, FCV, PCV, LCV, TCV, PDCV, PSV, PRV, PVRV, TRV, and RD. These matches are marked for engineering approval. Existing parser categories are retained. The draft has no piping-line identifier syntax; a line candidate receives `LINE_FORMAT_NOT_DEFINED_IN_DRAFT_PROFILE` and requires comparison with an approved line list or numbering specification. Instrument candidates require the adopted ISA-5.1 edition and approved instrument index.

Each exported characteristic now carries `standards_validation` evidence plus `classification_lineage` containing the source drawing/P&ID number, page, balloon, OCR text, bounding box, detection source, matched rule, and whether a line-number relationship is linked. Missing line linkage is explicit; it is not inferred from proximity or the drawing number.

## Applicable reference boundaries

| Reference | Primary role in this software | Current implementation implication |
|---|---|---|
| ANSI/ISA-5.1 | Instrumentation and control symbols and identification. The ISA listing identifies the 2024 edition. | Instrument function letters, instrument/control symbol recognition, and instrument tag validation belong here. Do not treat all valve abbreviations or plant asset numbers as ISA-defined. |
| ISO 10628-1 | Classification, content, representation, and drafting rules for chemical/petrochemical flow diagrams. ISO reports the 2014 edition as confirmed in 2026. | Diagram and sheet context, diagram content, and representation belong here. It is not a universal equipment tag dictionary. |
| ISO 10628-2 | Graphical symbols for chemical/petrochemical diagrams; ISO says the 2012 edition was confirmed in 2024 and applies ISO 14617. | Use for the process-industry symbol application layer, in combination with the applicable ISO 14617 edition. |
| ISO 14617-1 and -2 | General rules/guidance and a graphical symbol library. ISO lists 2025 editions for Parts 1 and 2. Part 2 excludes measurement/control function symbols, which are in the relevant instrumentation domain. | Build/validate symbol recognition as a symbol library and symbol-application problem; keep measurement/control semantics in the ISA profile. Resolve the applicable part for each symbol family. |
| ASME / ANSI codes and standards | This is not one uniquely identifiable standard. The specific document must be selected for the engineering discipline and project. ASME B31.3 is an example for process piping design/construction requirements. | Do not use “ASME/ANSI” as a generic source for tag regexes. B31.3 concerns piping materials, components, design, construction, examination, inspection, and testing; a diagram classifier cannot establish B31.3 compliance. |

For a particular deployment, record the exact edition, amendments, applicable parts, jurisdiction, and project legend. The references above describe scope only; implementation must be checked against the licensed standards by a qualified standards owner.

## Static findings in this repository

### 1. The current taxonomy is not an ISA-5.1 taxonomy

`pid_association.py` stores instrument codes, manual valve abbreviations, equipment codes, process specialties, and project conventions together in `ISA_TAXONOMY`. The code-first parser and frontend regex lists are application heuristics. Valve strings such as `BV`, `GTV`, `GAV`, and `NRV`, numeric-only item tags, and line-number formats must be treated as project/drawing conventions unless the applicable approved legend assigns them. Their presence in the dictionary does not make them ISA-5.1 identifiers.

The historical variable name is retained to avoid breaking imports, but comments and user-facing claims must call this a **project tag profile** or **configured taxonomy**, not strict ISA classification. The taxonomy needs provenance fields for source (standard, project legend, or approved alias), applicable profile, and effective version before compliance reporting can be credible.

### 2. Symbol recognition and text parsing are separate compliance concerns

YOLO detects learned visual classes; OCR reads text; regexes categorize text. None of those steps currently demonstrates that a drawn symbol matches the applicable ISO/ISA symbol definition, that its orientation/connection context is valid, or that the drawing follows ISO 10628 drafting rules. Store the observed symbol/text, source coordinates, classifier version, and review state so a human can validate each result against the drawing and its legend.

### 3. False positives can violate project correctness even when a pattern matches

The application contains broad OCR heuristics and an association distance matcher. Numeric callouts, title blocks, revision dates, and project-specific abbreviations can be misclassified. The cover-page incident recorded in `SYSTEM_FILE_BY_FILE_REVIEW.md` is a concrete example. A standards-oriented parser should reject prose/title-block rows from engineering categories, retain them as notes, and mark ambiguous tags for review instead of silently assigning a standard meaning.

The title-block identifier `1033-PR-PID-061` is now explicitly recognized as the project's drawing-number form before process-line matching. This precedence is a project-profile rule based on its `PID` document-type segment and title-block usage; it is not presented as a universal syntax mandated by ISA or ISO. Genuine line callouts continue through the process-line parser.

### 4. Inconsistent parallel classifiers

Tag rules appear in `pid_association.py`, `deduplication.py`, `scripts/export_separated_bom.py`, and both frontend bundles. These lists can drift. The standards profile should be represented once in a versioned machine-readable source, then consumed by backend, export, and frontend; avoid independent hard-coded regex lists. Backend classification should be the source of truth, with the frontend displaying that result rather than re-inventing it.

### 5. Piping design compliance cannot be inferred from a P&ID BOM

Extracted line labels and a component BOM do not validate pressure design, material suitability, stress, fabrication, installation, examination, inspection, or testing. If ASME B31.3 is applicable, those are separate engineering checks using required inputs and competent review. The current application should describe itself as document extraction/review support, not a B31.3 compliance checker.

## Required implementation controls

1. **Standards profile per project:** exact edition, parts, jurisdiction, project legend, approved aliases, and change owner.
2. **Separate semantic layers:** (a) visual symbol family, (b) instrument/control function, (c) mechanical component type, (d) project tag syntax, (e) process-line identifier, and (f) OCR note/unknown. Do not infer one layer solely from another.
3. **Provenance on every rule:** standard/project source, clause/table reference maintained by a licensed standards owner, profile version, and whether the rule is normative or project-specific. Do not embed copyrighted standard text or reproduce tables without permission.
4. **Fail-safe ambiguity handling:** retain raw OCR, bounding box, confidence, and evidence; use `UNKNOWN`/`REVIEW_REQUIRED` where the project profile does not uniquely classify a result.
5. **Single source of truth:** generate backend/frontend/export classifiers from the same profile and add parity checks so the categories match.
6. **Regression corpus:** include real approved examples and negative cases from title blocks, revision tables, dates, general notes, and similar-looking line numbers. Measure false-positive and false-negative rates by category and drawing type.
7. **Human approval:** allow a qualified reviewer to confirm or correct extracted items and record the revision/audit trail. Never label an OCR result “standard compliant” solely because a regex matched.
8. **Conformance statement:** only claim compliance after review against the purchased applicable editions, project legend, and validation evidence. Record limitations and exclusions.

## Source files to align

- `pid_association.py`: current parser, taxonomy, tag parser, and symbol/tag matching.
- `engineering_parser.py`: engineering callout parsing; it also references ASME Y14.5 / ISO 1101, which are separate from the user's listed P&ID diagram references.
- `deduplication.py`: prefix lists and tag fusion.
- `scripts/export_separated_bom.py`: export classifier.
- `frontend/assets/optimes-app.js` and the active hashed bundle referenced by `frontend/index.html`: duplicated OCR category heuristics.
- `docs/PID_STANDARDS_AND_SYMBOLS_LEGEND.md`: currently presents a project-authored mixed tag guide as “Standards” and says every component must have a standardized alphanumeric tag. That language is too absolute; revise it to distinguish normative requirements from project conventions and optional/missing identifiers.
- `docs/architecture/PIPELINE_ARCHITECTURE.md`, `README.md`, and `docs/SYSTEM_FILE_BY_FILE_REVIEW.md`: ensure product claims describe assistance and review, not guaranteed compliance.

## Authoritative scope references

- [ISA: ANSI/ISA-5.1 scope and publications](https://www.isa.org/standards-and-publications/isa-standards/isa-standards-committees/isa5-1)
- [ISO 10628-1:2014](https://www.iso.org/standard/51840.html)
- [ISO 10628-2:2012](https://www.iso.org/standard/51841.html)
- [ISO 14617-1:2025](https://committee.iso.org/standard/85641.html?browse=ics)
- [ISO 14617-2:2025](https://www.iso.org/standard/83364.html)
- [ASME B31.3 Process Piping](https://www.asme.org/codes-standards/find-codes-standards/b313-2018-process-piping)

These links support the standards' published scope and status only. They are not substitutes for the licensed normative text.
