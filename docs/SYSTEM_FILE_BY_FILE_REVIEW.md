# OptiMES P&ID System Review

**Review date:** 27 November 2026  
**Review type:** Static source and repository review. Tests and live integrations were not run.

## Scope and reading guide

This document traces the implemented flows and reviews the maintained source, configuration, and documentation files present in the repository. “Line by line” is treated as reviewing each logical block and its control flow, with line references to the relevant definitions; it does not mean listing every statement of generated minified bundles, model weights, sample drawings, generated exports, or vendored `node_modules`. Those artifacts are identified where relevant, and build/consumption paths are reviewed through their source files. The repository has extensive pre-existing modified and untracked files, so observations describe the current workspace and do not imply that every change is intentional or committed.

Status labels:

- **Looks correct:** behavior is internally consistent from static inspection.
- **Needs note:** conditional, incomplete, risky, or dependent on data/configuration not verified here.
- **Likely defect:** code path appears inconsistent with its stated purpose or has a concrete false-positive/failure mode.

## Executive summary

The product has two related flows: a CLI image/PDF inspection pipeline and a FastAPI web application that serves reports and starts the same processing pipeline. The pipeline separates image layers, runs OCR and optional YOLO, merges detections, parses engineering text, draws overlays/balloons, writes JSON/CSV/images, and optionally synchronizes data to SQLite/MongoDB. The web UI consumes report JSON and image layers, categorizes OCR items for BOM views, and supports association, validation, revision comparison, and workflow actions.

**Key correctness notes found by static review:**

1. **Likely defect — default role credentials:** `README.md` documents fixed role credentials. If those credentials are active in `mongo_client.py` or frontend auth fallbacks, they must not be used outside a local demo. Verify deployment configuration and remove defaults before production.
2. **Likely defect — title-page OCR classification:** `frontend/assets/optimes-app.js` and the served bundle contain heuristic classification. Standalone numeric text was treated as a valve tag, and dates could satisfy a loose process-line regex. This workspace includes a correction in the two frontend files, but the generated report still contains `TAG` rows such as `0000` and `543210`; the UI must load the corrected asset and page reload/reprocessing may be required. Verify the served JS filename in `frontend/index.html` and server static route.
3. **Needs note — duplicated frontend implementations:** `frontend/app.js`, `frontend/assets/optimes-app.js`, `frontend/assets/index-*.js`, and legacy backup code can drift. Only the asset actually referenced by `frontend/index.html` is used in the production page. Confirm source/build ownership before editing further.
4. **Needs note — workflow and persistence:** SQLite, MongoDB, and filesystem report JSON coexist. Static inspection cannot establish transaction consistency, Mongo availability, access control, or whether every update is synchronized.
5. **Needs note — accuracy claims in documentation:** docs describe “zero duplicates,” “strict” classification, and model behavior. These are goals, not guarantees; overlap thresholds, heuristics, and model quality all allow errors.

## End-to-end data flows

### A. CLI inspection flow

```mermaid
flowchart LR
  A[PDF or image] --> B[main.py: page selection and rasterization]
  B --> C[branch_binary_tailed.py: image layers]
  C --> D[ocr_engine.py: OCR passes]
  B --> E[yolo_detector.py / models: object detections]
  D --> F[deduplication.py: fusion and collision handling]
  E --> F
  F --> G[engineering_parser.py: dimensions and callouts]
  G --> H[pid_association.py: P&ID tags and associations]
  G --> I[ballooning_engine.py: rendered overlays]
  H --> J[JSON, CSV, image and PDF artifacts]
  I --> J
```

1. `main.py:88-139` parses requested pages; `main.py:432-685` handles multipage processing and output aggregation. **Looks correct:** page selection is explicit and outputs are page-aware. **Needs note:** inspect error handling and temporary image cleanup in the full function before relying on interrupted multi-page jobs.
2. `branch_binary_tailed.py:35-...` reads TIFF pages and provides image decomposition helpers; the actual branch extraction is called by the pipeline. **Needs note:** verify supported image modes/DPI and whether the selected branch consistently retains small text on scans.
3. `ocr_engine.py` runs text recognition and normalizes coordinates. **Needs note:** OCR model confidence is not the same as tag correctness; downstream code must retain original text and provenance.
4. `yolo_detector.py` and `models/yolo_detector.py` provide object detection/annotation paths. `models/*.pt` are opaque trained weights. **Needs note:** weights, class index mapping, image size, and confidence thresholds must match the model training metadata (`models/data.yaml`).
5. `deduplication.py:8 onward`, especially `fuse_pid_tags` and `deduplicate`, fuses fragments and resolves spatial collisions. **Needs note:** heuristic proximity and collision thresholds can merge unrelated adjacent text or discard valid duplicates; “zero duplicate” is not provable from these rules.
6. `engineering_parser.py:13-357` turns strings into structured measurement types and handles tag parsing through `pid_association`. **Needs note:** broad regex parsing can assign plausible but incorrect numeric values; a parse should be validated against original geometry/context.
7. `pid_association.py:268-...` cleans and parses tags; `PIDAssociationEngine` matches OCR tags to detected symbols. **Looks correct:** exact taxonomy membership is used for functional tag codes and assignment is constrained by category and distance. **Needs note:** missed/incorrect YOLO boxes or OCR boxes directly affect association quality.
8. `ballooning_engine.py` draws inspection balloons and OCR annotations. **Needs note:** visual collision avoidance cannot establish semantic correctness; title blocks and revision tables still contain OCR candidates unless filtered upstream.
9. `main.py:370-431` writes outputs. **Needs note:** file naming and overwrite behavior should be checked when multiple source files share a base name.

### B. Web upload and processing flow

```mermaid
flowchart TD
  U[Browser frontend] -->|POST /api/upload| S[server.py]
  S --> C{report/page cache valid?}
  C -->|yes| R[return existing report]
  C -->|no or force| P[CLI pipeline functions]
  P --> F[downloads: report JSON, CSV, layers]
  F --> DB[SQLite sync / optional Mongo workflow]
  U -->|GET report and layers| S
  S --> U
```

- `server.py:105-114` adds no-cache headers. **Looks correct:** useful for frequently replaced report/layer assets.
- `server.py:202-310` scans available documents; `:390-...` caches parsed JSON using mtime/size in the current workspace. **Looks correct:** mtime nanoseconds plus size catches same-second file changes with size changes or high-resolution timestamps. **Needs note:** same-size content rewritten while preserving nanosecond mtime is theoretically not detected; cache mutation paths should update the same fingerprint format consistently.
- `server.py:1712-1757` decides whether requested pages already have report/layer artifacts. **Needs note:** it validates processed page metadata and existence of images, not file integrity or matching source-PDF identity. Ensure force/revision handling prevents stale report reuse.
- `server.py:1913 onward` processes existing files; `:2873 onward` handles upload-and-process. **Needs note:** these paths should be compared for parity (page parsing, force, metadata, exceptions, DB sync); maintaining two processing paths can create inconsistent results.
- `server.py:3522-3554` serves index/static assets. **Critical verification:** identify the exact script URL in `frontend/index.html`; hashed bundles can be stale even when `optimes-app.js` was edited.

### C. OCR-to-BOM display flow

1. Report `characteristics[]` are loaded by backend report endpoints.
2. Frontend `isProcessLineItem`, `isDrawingNoteItem`, `isValveTagItem`, `isInstrumentTagItem`, and `classifyBomSubCategory` classify each OCR row.
3. BOM modal filters and exports use the calculated categories.

**Likely defect addressed in workspace:** previous frontend rules promoted any 4–6 digit number to a valve tag and accepted date-like strings as piping. The targeted fix removes the unconditional numeric valve fallback and requires a more specific line callout shape in `frontend/assets/optimes-app.js` and `frontend/assets/index-BjpYy6M3.js`. Actual report rows remain tagged as generic `TAG`/`NOTE`; the BOM category is a separate frontend decision. The fix does not delete or rewrite report JSON. Reprocessing is only needed if the backend report itself must change; a browser reload is needed for the frontend rule to take effect.

**Needs note:** current backend tag parsing permits pure numeric item tags (`pid_association.py` parser comment and implementation). That can be valid in some project conventions, so globally rejecting numeric tags at extraction time would remove legitimate identifiers. Page-aware title-page filtering is preferable if the business rule is “no tags on cover page.”

### D. Association, workflow, and persistence flow

- `pid_association.py` creates tag/symbol associations; `server.py:772-...` exposes them and custom mappings.
- `database.py` stores report characteristics and supports document/object/hierarchy queries and exports. `schema.sql` defines relational schema.
- `mongo_client.py` handles Mongo connection, employee auth, revision lookup, and BOM collections; `workflow_mongo_sync.py` records workflow events and builds dashboards.
- `server.py:2152-2219` auth endpoints; `:2264-2869` submit/review/return/approve transitions; `:2585-2708` role dashboards.

**Needs note:** verify authentication on every mutating endpoint and ensure role checks are enforced server-side. UI hiding is not authorization. Confirm secrets are read from environment, passwords are hashed, session tokens expire, and workflow state updates are atomic across Mongo and SQLite. This is a static-review risk, not a confirmed vulnerability without executing and tracing every endpoint.

## File-by-file review

### Core pipeline and recognition

| File | Role / flow | Assessment |
|---|---|---|
| `main.py` | CLI entrypoint; page selection, image processing orchestration, artifact writing. Key blocks: `parse_page_selection`, lazy engine loaders, `run_ocr_and_ballooning_pipeline`, `download_outputs`, `process_multipage_pdf`, CLI block. | **Needs note:** central orchestration is coherent, but it is a large integration boundary. Check per-page failures, partial outputs, memory release, and whether all output paths use a sanitized stable document ID. |
| `branch_binary_tailed.py` | PDF/TIFF page handling and image/branch processing helpers. | **Needs note:** validate branch quality on vector PDFs, scans, rotation, and low-resolution documents; branch separation can remove faint text or retain grid lines. |
| `ocr_engine.py` | OCR initialization, recognition passes, coordinate handling, output normalization. | **Needs note:** model availability and OCR result schema are runtime-dependent. Confidence thresholds should be calibrated on project drawings. |
| `yolo_detector.py` | YOLO loading, inference, detection mapping, annotation. | **Needs note:** check mapping between model class IDs and application categories; model file compatibility and GPU fallback are runtime checks. |
| `models/yolo_detector.py` | Alternate/packaged YOLO detector implementation. | **Needs note:** duplicate detector implementations risk divergence; confirm which import path `main.py` uses. |
| `models/data.yaml` | Training class names/configuration. | **Needs note:** must correspond to deployed `.pt` weights; static repository presence does not prove this. |
| `models/best.pt`, `models/last.pt`, `models/yolo11n.pt` | Binary model artifacts. | Not line-reviewable. Record provenance, checksum, class mapping, and training/evaluation results separately. |
| `deduplication.py` | Fuses adjacent OCR fragments, parses candidates, suppresses duplicate spatial detections. | **Needs note:** each merge/collision heuristic trades recall for precision. Verify with labeled drawings; do not assume universal zero duplicates. |
| `engineering_parser.py` | Parses dimensions, tolerances, fits, threads, notes, and P&ID-related text. | **Needs note:** regex order matters and ambiguous callouts may parse incorrectly. Keep original text/box for review and avoid treating parse success as validation. |
| `pid_association.py` | Taxonomy, OCR text cleaning, exact tag parsing, OCR organization, symbol/tag matching, BOM export. | **Needs note:** taxonomy is project-specific; “exact” means matching configured patterns, not guaranteed engineering correctness. Review geometry thresholds and manual override handling. GTV support exists in the current workspace. |
| `ballooning_engine.py` | Balloon number placement, leader drawing, OCR/characteristic overlays. | **Needs note:** placement quality and semantic selection are separate concerns. Confirm the candidate set excludes notes/title block if the intended deliverable is P&ID-only. |

### Web/API and persistence

| File | Role / flow | Assessment |
|---|---|---|
| `server.py` | FastAPI app, document/report/layer APIs, processing endpoints, auth/workflow, export, validation, static serving. | **Needs note:** very high responsibility concentration and duplicate aliases/flows. Review per-route auth, input validation, exception paths, file path handling, and cache invalidation. Static review only. |
| `database.py` | SQLite schema initialization, report sync, document/object queries, hierarchical and CSV exports. | **Needs note:** inspect transaction boundaries and idempotence of sync; filesystem report is also a source of truth. |
| `schema.sql` | SQL schema definition. | **Needs note:** compare with `database.py:init_db`; schema drift can break existing DBs or omit constraints. |
| `mongo_client.py` | Mongo connection, BOM storage, employee registration/auth, revisions, indexes. | **Needs note:** production correctness depends on env values, indexes, Mongo availability, and password/session configuration. |
| `workflow_mongo_sync.py` | Workflow transition and audit event persistence/query/dashboard helpers. | **Needs note:** check event ordering, timezone normalization, duplicate event behavior, and fallback if Mongo is offline. |
| `scripts/models/Document.js` | Mongoose document model. | **Needs note:** compare field names/types and indexes to `mongo_client.py` and `workflowService.js`. |
| `scripts/models/AuditLog.js` | Mongoose audit model. | **Needs note:** ensure event schema and retention align with workflow events. |
| `scripts/services/workflowService.js` | Node/Mongoose workflow service. | **Needs note:** overlaps Python workflow implementation and can drift; establish one canonical transition implementation. |
| `scripts/envConfig.js` | Node environment/config loading. | **Needs note:** confirm secrets have no unsafe defaults and configuration names match `.env.example`. |
| `scripts/store_bom_mongodb.py` | Utility to store BOM data in Mongo. | **Needs note:** verify idempotence and document/revision key consistency with API storage. |

### Frontend

| File | Role / flow | Assessment |
|---|---|---|
| `frontend/index.html` | Page shell and script/style references. | **Critical source of truth:** verify served script asset names; stale hashed bundles can make source edits appear ineffective. |
| `frontend/app.js` | Older/alternate frontend source. | **Needs note:** determine whether built page references this or generated assets. |
| `frontend/assets/optimes-app.js` | Main readable application bundle/source copy; report UI, BOM categorization, interactions. | **Needs note:** classification is heuristic and must agree with backend categories. Recent numeric/date false-positive fix is present here. |
| `frontend/assets/index-BjpYy6M3.js` | Hashed bundled application copy. | **Needs note:** it is generated-looking but tracked/edited directly. Rebuild process and the active hash must be confirmed. Recent classifier fix is present here. |
| Other `frontend/assets/index-*.js` | Older or alternate hashed bundles. | Not reviewed statement-by-statement. **Needs note:** identify active bundle; stale copies can expose old logic. |
| `frontend/index.css`, `frontend/styles.css` | Main and alternate styling. | **Needs note:** duplicate stylesheets can diverge; determine import usage from the active HTML. |
| `frontend/legacy_backup/*` | Archived frontend implementation. | Treat as non-runtime unless referenced. **Needs note:** avoid copying old logic without checking current schema. |
| `frontend/assets/role-auth.js`, `originator-dashboard.js` | Role/login and originator-specific UI. | **Needs note:** browser role gating is UX only; backend must enforce permissions. |
| SVG/PNG/JPG/WebP files under `frontend/assets/` | UI icons, screenshots, illustrations. | Binary/static assets; not line-reviewable. Verify referenced paths and licensing as needed. |

### Scripts, validation, and operations

| File/group | Role / flow | Assessment |
|---|---|---|
| `scripts/revision_checker_engine.py` | Extracts and compares components across document revisions. | **Needs note:** similarity matching can miss renumbered components or match nearby lookalikes. Validate against known revision pairs and expose match confidence. |
| `scripts/bom_validator_engine.py` | Compares extracted BOM to user-supplied reference data. | **Needs note:** normalization and fuzzy matching can mask meaningful differences; preserve source row and match rationale. |
| `scripts/generate_bom_categorized.py`, `scripts/export_separated_bom.py` | Generate/export BOM reports from inspection data. | **Needs note:** classification rules should remain aligned with `pid_association.py` and frontend. GTV is included in the separated export valve code list. |
| `scripts/batch_import_samples.py`, `scripts/calculate_*`, `scripts/compile_stats.py`, `scripts/generate_*` | Batch ingestion/statistics/report generation. | Utility scripts; **Needs note:** review input/output path assumptions and whether reruns overwrite curated outputs. |
| `scripts/build_index_html.py`, `scripts/update_index_html.py`, `scripts/update_optimes_app.py`, `scripts/apply_fe_updates.py`, `scripts/update_role_auth_*` | Scripted frontend modifications/build updates. | **Likely maintenance risk:** text-replacement scripts can silently miss or modify the wrong bundle. Prefer a reproducible build step and tests for expected output. |
| `scripts/setup_pid_workflows.js`, `scripts/setup_pid_workflows_mongoose.js`, `scripts/setup_two_collection_workflow.js` | Mongo collection/index/workflow setup. | **Needs note:** multiple setup paths may create differing schemas/indexes. Run only against intended environment and compare resulting schema. |
| `scripts/seed_employee_details.py` | Seeds employee/user data. | **Needs note:** verify it never seeds default production passwords or overwrites existing users. |
| `scripts/clean_audit_logs.py` | Audit log maintenance. | **Needs note:** retention/deletion policy should be explicit; destructive scope must be checked before production use. |
| `scripts/convert_svgs.py`, `scripts/find_symbols.py`, `scripts/inspect_*`, `scripts/debug_*` | Development/asset/debug utilities. | Not core runtime. Review individual inputs before running; some can write generated artifacts. |
| `scripts/package.json`, `scripts/package-lock.json` | Node tooling dependencies. | **Needs note:** dependency versions and audit status were not checked; lockfile should match package manifest. |
| `requirements.txt`, `branch-binary-tailed/requirements.txt` | Python dependency declarations. | **Needs note:** two dependency sets may differ. Reproducible install and compatibility were not verified. |
| `.env.example` | Environment variable template. | **Needs note:** confirm it contains placeholders only and covers every required Mongo/auth/API setting. Actual `.env` was not opened or reproduced in this review. |

### Tests and sample/reference data

| File/group | Role / flow | Assessment |
|---|---|---|
| `tests/test_*.py`, `tests/verify_*.py`, root `test_*.py` | API, pipeline, integration, workflow checks. | **Needs note:** tests were not run. There are tests both under `tests/` and at root; identify canonical suite and ensure CI runs it. |
| `scripts/test_*.py`, `scripts/test_*.js` | UI/browser/API feature scripts. | **Needs note:** many are environment-specific integration tests; may require local server, browser, Mongo, credentials, or sample artifacts. |
| `frontend/samples/*`, `samples/*`, `branch-binary-tailed/samples/*` | PDFs/images and validator/BOM reference CSV/JSON. | Data, not source. **Needs note:** duplicate filenames and revisions can lead to processing the wrong sample; references are useful for accuracy evaluation but are not proof absent measured results. |
| `downloads/*`, `exports/*`, `outputs/*` | Generated reports, images, databases, caches, exports. | Generated state. **Needs note:** treat JSON/CSV as derived artifacts; changing source rules does not retroactively recategorize them unless reprocessed or frontend recalculates. |
| `scratch/*` | Experiments, reproductions, inspection helpers. | Non-production unless imported. **Needs note:** potentially stale and may include environment-specific paths; do not use as authoritative workflow docs. |
| `.gitignore` | Excludes generated/environment files. | **Needs note:** review against generated outputs and secrets; current working tree contains numerous generated and data files, so repository hygiene needs a separate pass. |

### Documentation and architecture files

| File/group | Role / flow | Assessment |
|---|---|---|
| `README.md` | Setup, run instructions, roles, commands, feature claims. | **Needs note:** useful orientation, but contains fixed demo credentials and strong claims that need deployment qualification. Encoding appears corrupted in visible text; normalize UTF-8. |
| `DOCUMENTATION.md` | Longer product/process documentation. | **Needs note:** verify it matches current route names, storage model, and frontend entrypoint. |
| `docs/architecture/PIPELINE_ARCHITECTURE.md` | Pipeline design narrative and diagram. | **Needs note:** contains machine-specific `file:///c:/Users/...` links and repeated/absolute performance claims. Update to repository-relative links and actual behavior. |
| `docs/architecture/TAG_MAPPING_INSTRUCTIONS.md`, `docs/PID_STANDARDS_AND_SYMBOLS_LEGEND.md` | Tag mapping and taxonomy guidance. | **Needs note:** treat project conventions as configured standards, not universal ISA rules; ensure code taxonomy and docs stay synchronized. |
| `docs/design_specs/*`, `docs/FEATURE_COMPLETION_CHECKLIST.*`, `docs/MONGODB_BOM_STORAGE_IMPLEMENTATION_PLAN.md` | UI references, feature status, implementation plans. | Plans/checklists do not prove implementation. Compare completed items against current code and tests. |
| `docs/BATCH_IMPORT_STATS.*` | Batch processing result records. | Generated evidence; check source dataset, date, and reproducibility before interpreting as a benchmark. |
| `docs/architecture/architecture_diagram.*`, screenshots, SVGs | Visual documentation/assets. | Static artifacts; verify diagram reflects current code and contains no stale machine paths. |
| `docs/OptiMES_PID_Process_Flow_Documentation.docx` | Existing process documentation. | Binary docx not reviewed line by line; compare against this report and source before treating it as current. |

### Secondary project directory

`branch-binary-tailed/` contains a separate package with `main.py`, `__init__.py`, `DOCUMENTATION.md`, requirements, and sample PDFs/images. **Needs note:** this looks like a separately packaged/older implementation, but static listing alone cannot establish whether it is imported or deployed. Its dependency and algorithm behavior should be reviewed independently if it is part of production.

## Specific correctness findings

### 1. Cover sheet / title block false positives

The input report `downloads/1033-PR-PID-061_Rev.5_inspection_report.csv` contains `NOTE` rows for the title, logos, approval table, and revision history, but also `TAG` rows `0000` and `543210`. Frontend code then applied broad numeric fallback rules and displayed them as `VALVE_TAG`. Separately, the process-line heuristic matched revision dates such as `28-Apr-2026` because the first rule accepted any three hyphen-separated alphanumeric groups. The frontend changes narrow those rules. The correct product behavior depends on which JS bundle is actually served; verify `frontend/index.html` script references and browser network cache. If cover pages must have no tag category at all, implement an explicit page-level cover/title-sheet classifier rather than assuming every numeric tag is a note.

### 2. Report/API cache

The JSON cache now fingerprints report files with nanosecond mtime and byte size. This is a sensible improvement over whole-second `getmtime`. Ensure every direct cache update uses a matching fingerprint; otherwise it causes unnecessary cache misses (safe but slower). A content hash is the stronger option if files can be rewritten with preserved timestamps and identical size.

### 3. GTV recognition

The current workspace adds GTV to the parser taxonomy, dedup fusion prefix set, frontend valve tag patterns, and separated BOM export. This is internally aligned across the changed locations. Confirm GTV is a project-approved tag and that it is not shadowed by another code in the active model or report schema.

## Correctness verdict by process

| Process | Verdict | Reason |
|---|---|---|
| PDF/page ingestion and output generation | **Needs note** | Main flow is clear; error recovery, filename collisions, and resource cleanup need runtime verification. |
| OCR recognition and text classification | **Needs note** | OCR output is retained, but heuristic classifications can produce false positives; cover sheet issue demonstrates this. |
| YOLO object recognition | **Needs note** | Depends on weight/class mapping and training data; no evaluation run performed. |
| Detection fusion/deduplication | **Needs note** | Heuristic spatial matching cannot guarantee zero duplicates or zero loss. |
| Engineering parsing | **Needs note** | Regex parse results require context and validation. |
| Valve tag-to-symbol association | **Needs note** | Matching algorithm is structured, but depends on upstream OCR/YOLO boxes and distance thresholds. |
| Frontend report/BOM display | **Likely defect corrected in current workspace** | Numeric and date false-positive rules were narrowed; active asset and browser refresh still need confirmation. |
| SQLite/Mongo persistence | **Needs note** | Multiple stores and code paths create consistency risks; integrations were not run. |
| Role/workflow authorization | **Needs note** | UI role gating is not sufficient; server-side enforcement and production secrets require verification. |
| Revision comparison/validator | **Needs note** | Fuzzy matching can create false matches/misses; ground-truth evaluation needed. |
| Exports and generated reports | **Needs note** | Artifacts are derived and may be stale after code changes; regenerate to reflect new rules. |

## Verification not performed

No tests, model inference, web server, MongoDB, browser, or database migration was run for this review. No files outside this report were changed during this audit. The report is based on static source inspection and the currently available sample report evidence. A runtime correctness verdict requires the active frontend bundle to be confirmed, the target PDF to be reprocessed, and representative test drawings to be compared to labeled expected outputs.

## Recommended review sequence

1. Confirm active frontend assets and remove or regenerate stale bundles through one build process.
2. Reprocess the title-page PDF and verify valve/piping counts are zero while real drawing pages retain expected tags and lines.
3. Run the canonical automated tests and add regression cases for `0000`, `543210`, `28-Apr-2026`, and `1033-PR-PID-061`.
4. Audit server-side authorization and environment defaults before deployment.
5. Reconcile SQLite/Mongo schemas and workflow transitions; choose a canonical persistence path.
6. Evaluate OCR, YOLO, deduplication, and revision matching against labeled datasets and publish precision/recall metrics.

## Standards alignment requirement

The user requires alignment with ISA-5.1, ISO 10628, ISO 14617, and applicable ASME/ANSI standards. The source currently contains heuristic, project-specific tag lists and is not evidence of compliance. See the detailed scopes, current gaps, and required controls in [STANDARDS_COMPLIANCE.md](STANDARDS_COMPLIANCE.md). Exact editions, applicable parts, project legend, and jurisdiction must be established before claiming conformance.
