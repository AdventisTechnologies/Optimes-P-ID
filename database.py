"""
P&ID Database Persistence & ORM Layer
Implements the 3-Tier Hierarchy: Document -> Sheet -> Detected Object
Supports both PostgreSQL (Production) and SQLite (Local Embedded) with identical schemas and UUID primary keys.
"""

import os
import sys
import json
import uuid
import glob
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple, Union

# Database Configuration
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SQLITE_PATH = os.path.join(BASE_DIR, "exports", "database_ready", "optimes_database.sqlite")
DATABASE_URL = os.environ.get("DATABASE_URL")  # e.g., postgresql://user:password@localhost:5432/optimes_pid

_USE_POSTGRES = bool(DATABASE_URL and DATABASE_URL.startswith("postgres"))


def get_connection():
    """Return database connection object depending on environment configuration."""
    if _USE_POSTGRES:
        import psycopg2
        import psycopg2.extras
        conn = psycopg2.connect(DATABASE_URL)
        return conn
    else:
        import sqlite3
        os.makedirs(os.path.dirname(DEFAULT_SQLITE_PATH), exist_ok=True)
        conn = sqlite3.connect(DEFAULT_SQLITE_PATH, timeout=30.0)
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA cache_size = -64000;")  # 64 MB fast cache
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        return conn


def init_db():
    """Initialize all 5 tables and performance indexes matching the user specification."""
    conn = get_connection()
    cur = conn.cursor()

    if _USE_POSTGRES:
        # Load and execute PostgreSQL schema
        schema_path = os.path.join(BASE_DIR, "schema.sql")
        if os.path.exists(schema_path):
            with open(schema_path, "r", encoding="utf-8") as f:
                cur.execute(f.read())
        conn.commit()
    else:
        # Migrate legacy SQLite table if it was created without the UUID 'id' column
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='pid_documents'")
        if cur.fetchone():
            cur.execute("PRAGMA table_info(pid_documents)")
            cols = [row[1] for row in cur.fetchall()]
            if "id" not in cols:
                print("Migrating legacy database schema: dropping old non-UUID tables...")
                cur.execute("PRAGMA foreign_keys = OFF;")
                cur.execute("DROP TABLE IF EXISTS pid_detections")
                cur.execute("DROP TABLE IF EXISTS object_detections")
                cur.execute("DROP TABLE IF EXISTS detection_runs")
                cur.execute("DROP TABLE IF EXISTS pid_objects")
                cur.execute("DROP TABLE IF EXISTS pid_sheets")
                cur.execute("DROP TABLE IF EXISTS pid_documents")
                cur.execute("PRAGMA foreign_keys = ON;")
                conn.commit()

        # SQLite dialect with matching UUID primary keys & constraints
        cur.executescript("""
        CREATE TABLE IF NOT EXISTS pid_documents (
            id TEXT PRIMARY KEY,
            document_id TEXT NOT NULL UNIQUE,
            drawing_file TEXT NOT NULL,
            revision TEXT,
            project_name TEXT,
            file_path TEXT,
            total_sheets INTEGER DEFAULT 0,
            processing_status TEXT NOT NULL DEFAULT 'completed'
                CHECK (processing_status IN ('pending', 'processing', 'completed', 'failed')),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS pid_sheets (
            id TEXT PRIMARY KEY,
            document_id TEXT NOT NULL REFERENCES pid_documents(id) ON DELETE CASCADE,
            sheet_number INTEGER NOT NULL,
            width_px INTEGER,
            height_px INTEGER,
            image_path TEXT,
            created_at TEXT NOT NULL,
            UNIQUE (document_id, sheet_number)
        );

        CREATE TABLE IF NOT EXISTS pid_objects (
            id TEXT PRIMARY KEY,
            document_id TEXT NOT NULL REFERENCES pid_documents(id) ON DELETE CASCADE,
            sheet_id TEXT NOT NULL REFERENCES pid_sheets(id) ON DELETE CASCADE,
            balloon_number INTEGER,
            detection_source TEXT,
            characteristic_type TEXT,
            cleaned_text TEXT,
            raw_ocr_text TEXT,
            assigned_tag TEXT,
            confidence_percent REAL
                CHECK (confidence_percent IS NULL OR (confidence_percent >= 0 AND confidence_percent <= 100)),
            bbox_x INTEGER,
            bbox_y INTEGER,
            bbox_width INTEGER,
            bbox_height INTEGER,
            balloon_center_x INTEGER,
            balloon_center_y INTEGER,
            nominal_value TEXT,
            units TEXT,
            notes TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE (document_id, sheet_id, balloon_number)
        );

        CREATE TABLE IF NOT EXISTS detection_runs (
            id TEXT PRIMARY KEY,
            document_id TEXT NOT NULL REFERENCES pid_documents(id) ON DELETE CASCADE,
            run_number INTEGER NOT NULL,
            model_version TEXT,
            ocr_engine_version TEXT,
            total_detections INTEGER DEFAULT 0,
            status TEXT DEFAULT 'completed',
            started_at TEXT,
            completed_at TEXT,
            UNIQUE (document_id, run_number)
        );

        CREATE TABLE IF NOT EXISTS object_detections (
            id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL REFERENCES detection_runs(id) ON DELETE CASCADE,
            object_id TEXT REFERENCES pid_objects(id) ON DELETE SET NULL,
            document_id TEXT NOT NULL,
            sheet_number INTEGER,
            balloon_number INTEGER,
            raw_text TEXT,
            confidence_percent REAL,
            bbox_x INTEGER,
            bbox_y INTEGER,
            bbox_width INTEGER,
            bbox_height INTEGER,
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_pid_sheets_document ON pid_sheets(document_id, sheet_number);
        CREATE INDEX IF NOT EXISTS idx_pid_objects_document ON pid_objects(document_id);
        CREATE INDEX IF NOT EXISTS idx_pid_objects_sheet ON pid_objects(sheet_id);
        CREATE INDEX IF NOT EXISTS idx_pid_objects_type ON pid_objects(document_id, characteristic_type);
        CREATE INDEX IF NOT EXISTS idx_pid_objects_tag ON pid_objects(document_id, assigned_tag);
        CREATE INDEX IF NOT EXISTS idx_detection_runs_document ON detection_runs(document_id);
        CREATE INDEX IF NOT EXISTS idx_object_detections_run ON object_detections(run_id);
        """)
        conn.commit()

    cur.close()
    conn.close()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ==============================================================================
# INGESTION & SYNCHRONIZATION
# ==============================================================================

def sync_report_to_db(
    report_data: Dict[str, Any],
    doc_id: Optional[str] = None,
    drawing_file: Optional[str] = None,
    file_path: Optional[str] = None,
    revision: Optional[str] = None,
    project_name: Optional[str] = None,
    status: str = "completed"
) -> str:
    """
    Syncs an inspection report JSON dict into pid_documents -> pid_sheets -> pid_objects.
    Returns the internal document UUID.
    """
    init_db()
    conn = get_connection()
    cur = conn.cursor()

    doc_identifier = doc_id or report_data.get("document_id") or report_data.get("drawing_name", "UNKNOWN_DOC")
    pdf_filename = drawing_file or report_data.get("drawing_file", f"{doc_identifier}.pdf")
    
    # 1. Upsert pid_documents
    cur.execute("SELECT id FROM pid_documents WHERE document_id = %s" if _USE_POSTGRES else "SELECT id FROM pid_documents WHERE document_id = ?", (doc_identifier,))
    row = cur.fetchone()
    
    current_time = now_iso()
    if row:
        doc_uuid = row[0] if not hasattr(row, "__getitem__") or isinstance(row, tuple) else row["id"]
        update_query = """
            UPDATE pid_documents 
            SET drawing_file = %s, file_path = COALESCE(%s, file_path), revision = COALESCE(%s, revision),
                project_name = COALESCE(%s, project_name), processing_status = %s, updated_at = %s
            WHERE id = %s
        """ if _USE_POSTGRES else """
            UPDATE pid_documents 
            SET drawing_file = ?, file_path = COALESCE(?, file_path), revision = COALESCE(?, revision),
                project_name = COALESCE(?, project_name), processing_status = ?, updated_at = ?
            WHERE id = ?
        """
        cur.execute(update_query, (pdf_filename, file_path, revision, project_name, status, current_time, doc_uuid))
    else:
        doc_uuid = str(uuid.uuid4())
        insert_query = """
            INSERT INTO pid_documents (id, document_id, drawing_file, revision, project_name, file_path, total_sheets, processing_status, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """ if _USE_POSTGRES else """
            INSERT INTO pid_documents (id, document_id, drawing_file, revision, project_name, file_path, total_sheets, processing_status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        cur.execute(insert_query, (doc_uuid, doc_identifier, pdf_filename, revision, project_name, file_path, 0, status, current_time, current_time))

    # 2. Extract and group characteristics by sheet
    characteristics = report_data.get("characteristics", [])
    sheet_numbers = set()
    for c in characteristics:
        s_num = int(c.get("page_number") or c.get("sheet") or 1)
        sheet_numbers.add(s_num)
    if not sheet_numbers:
        sheet_numbers.add(1)

    dims = report_data.get("image_dimensions", {"width": 3300, "height": 2550})
    sheet_id_map: Dict[int, str] = {}

    for s_num in sorted(sheet_numbers):
        check_q = "SELECT id FROM pid_sheets WHERE document_id = %s AND sheet_number = %s" if _USE_POSTGRES else "SELECT id FROM pid_sheets WHERE document_id = ? AND sheet_number = ?"
        cur.execute(check_q, (doc_uuid, s_num))
        s_row = cur.fetchone()
        if s_row:
            s_uuid = s_row[0] if isinstance(s_row, tuple) else s_row["id"]
        else:
            s_uuid = str(uuid.uuid4())
            ins_sheet_q = """
                INSERT INTO pid_sheets (id, document_id, sheet_number, width_px, height_px, created_at)
                VALUES (%s, %s, %s, %s, %s, %s)
            """ if _USE_POSTGRES else """
                INSERT INTO pid_sheets (id, document_id, sheet_number, width_px, height_px, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """
            cur.execute(ins_sheet_q, (s_uuid, doc_uuid, s_num, dims.get("width"), dims.get("height"), current_time))
        sheet_id_map[s_num] = s_uuid

    # Update total_sheets in document
    upd_sheets_q = "UPDATE pid_documents SET total_sheets = %s WHERE id = %s" if _USE_POSTGRES else "UPDATE pid_documents SET total_sheets = ? WHERE id = ?"
    cur.execute(upd_sheets_q, (len(sheet_id_map), doc_uuid))

    # 3. Clean and insert pid_objects
    # Delete existing objects for this document to ensure idempotency and zero duplicates
    del_obj_q = "DELETE FROM pid_objects WHERE document_id = %s" if _USE_POSTGRES else "DELETE FROM pid_objects WHERE document_id = ?"
    cur.execute(del_obj_q, (doc_uuid,))

    seen_balloon_numbers: set = set()
    batch_rows = []
    for idx, c in enumerate(characteristics):
        s_num = int(c.get("page_number") or c.get("sheet") or 1)
        sheet_uuid = sheet_id_map.get(s_num, list(sheet_id_map.values())[0])

        b_num = c.get("balloon_number") or c.get("id") or (idx + 1)
        try:
            b_num_int = int(b_num)
        except Exception:
            b_num_int = idx + 1

        # Prevent duplicate balloon numbers on same sheet
        b_key = (s_num, b_num_int)
        if b_key in seen_balloon_numbers:
            b_num_int = max([k[1] for k in seen_balloon_numbers if k[0] == s_num], default=0) + 1
        seen_balloon_numbers.add((s_num, b_num_int))

        bbox = c.get("bounding_box") or c.get("bbox") or [0, 0, 0, 0]
        center = c.get("balloon_center") or {}
        
        conf = float(c.get("confidence") or 1.0)
        conf_pct = round(conf * 100 if conf <= 1.0 else conf, 2)
        conf_pct = min(100.0, max(0.0, conf_pct))

        obj_uuid = str(uuid.uuid4())
        c_type = (c.get("characteristic_type") or "OTHER").upper()
        clean_txt = str(c.get("cleaned_text") or c.get("assigned_tag") or c.get("raw_ocr_text") or "").strip()
        raw_txt = str(c.get("raw_ocr_text") or clean_txt).strip()
        assigned_tag = str(c.get("assigned_tag") or c.get("linked_tag") or c.get("associated_tag") or "").strip() or None
        det_source = str(c.get("detection_source") or ("YOLO" if c.get("is_object") else "OCR"))

        batch_rows.append((
            obj_uuid, doc_uuid, sheet_uuid, b_num_int, det_source, c_type,
            clean_txt, raw_txt, assigned_tag, conf_pct,
            int(bbox[0]) if len(bbox) > 0 else 0,
            int(bbox[1]) if len(bbox) > 1 else 0,
            int(bbox[2]) if len(bbox) > 2 else 0,
            int(bbox[3]) if len(bbox) > 3 else 0,
            int(center.get("x", 0)) if center else None,
            int(center.get("y", 0)) if center else None,
            str(c.get("diameter") or c.get("nominal_value") or ""),
            str(c.get("units") or "mm"),
            str(c.get("notes") or ""),
            current_time, current_time
        ))

    ins_obj_q = """
        INSERT INTO pid_objects (
            id, document_id, sheet_id, balloon_number, detection_source, characteristic_type,
            cleaned_text, raw_ocr_text, assigned_tag, confidence_percent,
            bbox_x, bbox_y, bbox_width, bbox_height,
            balloon_center_x, balloon_center_y,
            nominal_value, units, notes, created_at, updated_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """ if _USE_POSTGRES else """
        INSERT INTO pid_objects (
            id, document_id, sheet_id, balloon_number, detection_source, characteristic_type,
            cleaned_text, raw_ocr_text, assigned_tag, confidence_percent,
            bbox_x, bbox_y, bbox_width, bbox_height,
            balloon_center_x, balloon_center_y,
            nominal_value, units, notes, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    if batch_rows:
        cur.executemany(ins_obj_q, batch_rows)

    conn.commit()
    cur.close()
    conn.close()
    return doc_uuid


def sync_all_existing_data() -> Dict[str, int]:
    """Scans downloads/ and exports/database_ready to populate the database with all existing reports."""
    init_db()
    synced_docs = 0
    total_objects = 0

    # 1. From exports/database_ready/ individual json files
    exports_dir = os.path.join(BASE_DIR, "exports", "database_ready")
    if os.path.exists(exports_dir):
        for fpath in glob.glob(os.path.join(exports_dir, "*_ocr_yolo.json")):
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                doc_id = data.get("document_id") or os.path.basename(fpath).replace("_ocr_yolo.json", "")
                detections = data.get("detections", [])
                
                # Transform detections into characteristics format
                report_data = {
                    "document_id": doc_id,
                    "drawing_file": f"{doc_id}.pdf",
                    "characteristics": []
                }
                for d in detections:
                    report_data["characteristics"].append({
                        "balloon_number": d.get("balloon_number"),
                        "characteristic_type": d.get("characteristic_type"),
                        "detection_source": d.get("detection_source"),
                        "cleaned_text": d.get("cleaned_text"),
                        "raw_ocr_text": d.get("raw_ocr_text"),
                        "assigned_tag": d.get("assigned_tag"),
                        "confidence": (d.get("confidence_percent") or 100.0) / 100.0,
                        "bounding_box": [d.get("bbox_x", 0), d.get("bbox_y", 0), d.get("bbox_width", 0), d.get("bbox_height", 0)],
                        "balloon_center": {"x": d.get("balloon_center_x", 0), "y": d.get("balloon_center_y", 0)},
                        "nominal_value": d.get("nominal_value", ""),
                        "units": d.get("units", "mm"),
                        "notes": d.get("notes", ""),
                        "page_number": d.get("sheet_number", 1)
                    })
                sync_report_to_db(report_data, doc_id=doc_id)
                synced_docs += 1
                total_objects += len(report_data["characteristics"])
            except Exception as e:
                print(f"Warning: Failed to sync {fpath}: {e}")

    # 2. From downloads/*_inspection_report.json
    downloads_dir = os.path.join(BASE_DIR, "downloads")
    if os.path.exists(downloads_dir):
        for fpath in glob.glob(os.path.join(downloads_dir, "*_inspection_report.json")):
            try:
                base_id = os.path.basename(fpath).replace("_inspection_report.json", "")
                with open(fpath, "r", encoding="utf-8") as f:
                    report_data = json.load(f)
                sync_report_to_db(report_data, doc_id=base_id)
                synced_docs += 1
                total_objects += len(report_data.get("characteristics", []))
            except Exception as e:
                print(f"Warning: Failed to sync {fpath}: {e}")

    return {"synced_documents": synced_docs, "total_objects": total_objects}


# ==============================================================================
# SPECIFICATION QUERIES (A, B, C)
# ==============================================================================

def get_documents_with_counts() -> List[Dict[str, Any]]:
    """
    Query A: Display all processed documents with their metadata and object counts.
    Matches user specification:
    SELECT d.id, d.document_id, d.drawing_file, d.revision, d.processing_status, COUNT(o.id) AS total_objects
    FROM pid_documents d LEFT JOIN pid_objects o ON o.document_id = d.id GROUP BY d.id ORDER BY d.created_at DESC;
    """
    init_db()
    conn = get_connection()
    cur = conn.cursor()

    sql = """
        SELECT
            d.id,
            d.document_id,
            d.drawing_file,
            d.revision,
            d.project_name,
            d.file_path,
            d.total_sheets,
            d.processing_status,
            d.created_at,
            COUNT(o.id) AS total_objects
        FROM pid_documents d
        LEFT JOIN pid_objects o ON o.document_id = d.id
        GROUP BY d.id
        ORDER BY d.created_at DESC;
    """
    cur.execute(sql)
    rows = cur.fetchall()

    results = []
    for r in rows:
        results.append({
            "id": r[0] if isinstance(r, tuple) else r["id"],
            "document_id": r[1] if isinstance(r, tuple) else r["document_id"],
            "drawing_file": r[2] if isinstance(r, tuple) else r["drawing_file"],
            "revision": r[3] if isinstance(r, tuple) else r["revision"],
            "project_name": r[4] if isinstance(r, tuple) else r["project_name"],
            "file_path": r[5] if isinstance(r, tuple) else r["file_path"],
            "total_sheets": r[6] if isinstance(r, tuple) else r["total_sheets"],
            "processing_status": r[7] if isinstance(r, tuple) else r["processing_status"],
            "created_at": r[8] if isinstance(r, tuple) else r["created_at"],
            "total_objects": r[9] if isinstance(r, tuple) else r["total_objects"],
        })

    cur.close()
    conn.close()
    return results


def get_document_objects(document_id_or_uuid: str, sheet_number: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Query B: Retrieve objects detected ONLY in the selected document.
    Ensures objects from other P&ID documents are never mixed into the result.
    Matches user specification:
    SELECT o.id AS object_id, o.balloon_number, s.sheet_number, o.characteristic_type, o.cleaned_text,
           o.assigned_tag, o.confidence_percent FROM pid_objects o JOIN pid_sheets s ON s.id = o.sheet_id
    WHERE o.document_id = $1 ORDER BY s.sheet_number, o.balloon_number;
    """
    init_db()
    conn = get_connection()
    cur = conn.cursor()

    # Resolve document_id to internal UUID if needed
    cur.execute(
        "SELECT id, document_id FROM pid_documents WHERE id = %s OR document_id = %s" if _USE_POSTGRES else
        "SELECT id, document_id FROM pid_documents WHERE id = ? OR document_id = ?",
        (document_id_or_uuid, document_id_or_uuid)
    )
    doc_row = cur.fetchone()
    if not doc_row:
        cur.close()
        conn.close()
        return []

    doc_uuid = doc_row[0] if isinstance(doc_row, tuple) else doc_row["id"]

    if sheet_number is not None:
        sql = """
            SELECT
                o.id AS object_id,
                o.balloon_number,
                s.sheet_number,
                o.characteristic_type,
                o.detection_source,
                o.cleaned_text,
                o.raw_ocr_text,
                o.assigned_tag,
                o.confidence_percent,
                o.bbox_x,
                o.bbox_y,
                o.bbox_width,
                o.bbox_height,
                o.balloon_center_x,
                o.balloon_center_y,
                o.nominal_value,
                o.units,
                o.notes
            FROM pid_objects o
            JOIN pid_sheets s ON s.id = o.sheet_id
            WHERE o.document_id = %s AND s.sheet_number = %s
            ORDER BY s.sheet_number, o.balloon_number;
        """ if _USE_POSTGRES else """
            SELECT
                o.id AS object_id,
                o.balloon_number,
                s.sheet_number,
                o.characteristic_type,
                o.detection_source,
                o.cleaned_text,
                o.raw_ocr_text,
                o.assigned_tag,
                o.confidence_percent,
                o.bbox_x,
                o.bbox_y,
                o.bbox_width,
                o.bbox_height,
                o.balloon_center_x,
                o.balloon_center_y,
                o.nominal_value,
                o.units,
                o.notes
            FROM pid_objects o
            JOIN pid_sheets s ON s.id = o.sheet_id
            WHERE o.document_id = ? AND s.sheet_number = ?
            ORDER BY s.sheet_number, o.balloon_number;
        """
        cur.execute(sql, (doc_uuid, sheet_number))
    else:
        sql = """
            SELECT
                o.id AS object_id,
                o.balloon_number,
                s.sheet_number,
                o.characteristic_type,
                o.detection_source,
                o.cleaned_text,
                o.raw_ocr_text,
                o.assigned_tag,
                o.confidence_percent,
                o.bbox_x,
                o.bbox_y,
                o.bbox_width,
                o.bbox_height,
                o.balloon_center_x,
                o.balloon_center_y,
                o.nominal_value,
                o.units,
                o.notes
            FROM pid_objects o
            JOIN pid_sheets s ON s.id = o.sheet_id
            WHERE o.document_id = %s
            ORDER BY s.sheet_number, o.balloon_number;
        """ if _USE_POSTGRES else """
            SELECT
                o.id AS object_id,
                o.balloon_number,
                s.sheet_number,
                o.characteristic_type,
                o.detection_source,
                o.cleaned_text,
                o.raw_ocr_text,
                o.assigned_tag,
                o.confidence_percent,
                o.bbox_x,
                o.bbox_y,
                o.bbox_width,
                o.bbox_height,
                o.balloon_center_x,
                o.balloon_center_y,
                o.nominal_value,
                o.units,
                o.notes
            FROM pid_objects o
            JOIN pid_sheets s ON s.id = o.sheet_id
            WHERE o.document_id = ?
            ORDER BY s.sheet_number, o.balloon_number;
        """
        cur.execute(sql, (doc_uuid,))

    rows = cur.fetchall()
    results = []
    for r in rows:
        results.append({
            "object_id": r[0] if isinstance(r, tuple) else r["object_id"],
            "balloon_number": r[1] if isinstance(r, tuple) else r["balloon_number"],
            "sheet_number": r[2] if isinstance(r, tuple) else r["sheet_number"],
            "characteristic_type": r[3] if isinstance(r, tuple) else r["characteristic_type"],
            "detection_source": r[4] if isinstance(r, tuple) else r["detection_source"],
            "cleaned_text": r[5] if isinstance(r, tuple) else r["cleaned_text"],
            "raw_ocr_text": r[6] if isinstance(r, tuple) else r["raw_ocr_text"],
            "assigned_tag": r[7] if isinstance(r, tuple) else r["assigned_tag"],
            "confidence_percent": float(r[8]) if (r[8] is not None) else None,
            "bbox": {
                "x": r[9] if isinstance(r, tuple) else r["bbox_x"],
                "y": r[10] if isinstance(r, tuple) else r["bbox_y"],
                "width": r[11] if isinstance(r, tuple) else r["bbox_width"],
                "height": r[12] if isinstance(r, tuple) else r["bbox_height"],
            },
            "balloon_center": {
                "x": r[13] if isinstance(r, tuple) else r["balloon_center_x"],
                "y": r[14] if isinstance(r, tuple) else r["balloon_center_y"],
            },
            "nominal_value": r[15] if isinstance(r, tuple) else r["nominal_value"],
            "units": r[16] if isinstance(r, tuple) else r["units"],
            "notes": r[17] if isinstance(r, tuple) else r["notes"]
        })

    cur.close()
    conn.close()
    return results


def get_object_details(object_id: str) -> Optional[Dict[str, Any]]:
    """
    Query C: Retrieve the complete details of a clicked object.
    Matches user specification:
    SELECT d.document_id, d.drawing_file, s.sheet_number, o.*
    FROM pid_objects o JOIN pid_documents d ON d.id = o.document_id JOIN pid_sheets s ON s.id = o.sheet_id
    WHERE o.id = $1;
    """
    init_db()
    conn = get_connection()
    cur = conn.cursor()

    sql = """
        SELECT
            d.document_id,
            d.drawing_file,
            d.revision,
            s.sheet_number,
            o.id AS object_id,
            o.balloon_number,
            o.detection_source,
            o.characteristic_type,
            o.cleaned_text,
            o.raw_ocr_text,
            o.assigned_tag,
            o.confidence_percent,
            o.bbox_x,
            o.bbox_y,
            o.bbox_width,
            o.bbox_height,
            o.balloon_center_x,
            o.balloon_center_y,
            o.nominal_value,
            o.units,
            o.notes,
            o.created_at,
            o.updated_at
        FROM pid_objects o
        JOIN pid_documents d ON d.id = o.document_id
        JOIN pid_sheets s ON s.id = o.sheet_id
        WHERE o.id = %s;
    """ if _USE_POSTGRES else """
        SELECT
            d.document_id,
            d.drawing_file,
            d.revision,
            s.sheet_number,
            o.id AS object_id,
            o.balloon_number,
            o.detection_source,
            o.characteristic_type,
            o.cleaned_text,
            o.raw_ocr_text,
            o.assigned_tag,
            o.confidence_percent,
            o.bbox_x,
            o.bbox_y,
            o.bbox_width,
            o.bbox_height,
            o.balloon_center_x,
            o.balloon_center_y,
            o.nominal_value,
            o.units,
            o.notes,
            o.created_at,
            o.updated_at
        FROM pid_objects o
        JOIN pid_documents d ON d.id = o.document_id
        JOIN pid_sheets s ON s.id = o.sheet_id
        WHERE o.id = ?;
    """
    cur.execute(sql, (object_id,))
    r = cur.fetchone()
    if not r:
        cur.close()
        conn.close()
        return None

    res = {
        "document_id": r[0] if isinstance(r, tuple) else r["document_id"],
        "drawing_file": r[1] if isinstance(r, tuple) else r["drawing_file"],
        "revision": r[2] if isinstance(r, tuple) else r["revision"],
        "sheet_number": r[3] if isinstance(r, tuple) else r["sheet_number"],
        "object_id": r[4] if isinstance(r, tuple) else r["object_id"],
        "balloon_number": r[5] if isinstance(r, tuple) else r["balloon_number"],
        "detection_source": r[6] if isinstance(r, tuple) else r["detection_source"],
        "characteristic_type": r[7] if isinstance(r, tuple) else r["characteristic_type"],
        "cleaned_text": r[8] if isinstance(r, tuple) else r["cleaned_text"],
        "raw_ocr_text": r[9] if isinstance(r, tuple) else r["raw_ocr_text"],
        "assigned_tag": r[10] if isinstance(r, tuple) else r["assigned_tag"],
        "confidence_percent": float(r[11]) if (r[11] is not None) else None,
        "bbox": {
            "x": r[12] if isinstance(r, tuple) else r["bbox_x"],
            "y": r[13] if isinstance(r, tuple) else r["bbox_y"],
            "width": r[14] if isinstance(r, tuple) else r["bbox_width"],
            "height": r[15] if isinstance(r, tuple) else r["bbox_height"]
        },
        "balloon_center": {
            "x": r[16] if isinstance(r, tuple) else r["balloon_center_x"],
            "y": r[17] if isinstance(r, tuple) else r["balloon_center_y"]
        },
        "nominal_value": r[18] if isinstance(r, tuple) else r["nominal_value"],
        "units": r[19] if isinstance(r, tuple) else r["units"],
        "notes": r[20] if isinstance(r, tuple) else r["notes"],
        "created_at": r[21] if isinstance(r, tuple) else r["created_at"],
        "updated_at": r[22] if isinstance(r, tuple) else r["updated_at"]
    }

    cur.close()
    conn.close()
    return res


# ==============================================================================
# HIERARCHICAL DOCUMENT-FIRST JSON STRUCTURE (Section 5)
# ==============================================================================

def export_hierarchical_json(output_path: Optional[str] = None, doc_id: Optional[str] = None, page: Optional[int] = None) -> Dict[str, Any]:
    """
    Builds the nested document-first hierarchy:
    P&ID Document -> Sheets -> Objects -> Details
    Optionally filters by doc_id and sheet/page.
    Optionally saves the formatted JSON to output_path.
    """
    init_db()
    docs = get_documents_with_counts()
    
    if doc_id and doc_id != "all":
        import urllib.parse, re
        raw_doc_id = urllib.parse.unquote(str(doc_id)).strip()
        norm_key = re.sub(r'[\s_\-\'"]+', '', raw_doc_id.lower().replace(".pdf", ""))
        filtered_docs = [
            d for d in docs
            if re.sub(r'[\s_\-\'"]+', '', d["document_id"].lower().replace(".pdf", "")) == norm_key or
               re.sub(r'[\s_\-\'"]+', '', d["drawing_file"].lower().replace(".pdf", "")) == norm_key or
               raw_doc_id.lower() in d["document_id"].lower()
        ]
        if filtered_docs:
            docs = [filtered_docs[0]]
        else:
            # Fallback to files in downloads/ or exports/database_ready/
            report_candidates = [
                os.path.join(BASE_DIR, "downloads", f"{raw_doc_id}_inspection_report.json"),
                os.path.join(BASE_DIR, "exports", "database_ready", f"{raw_doc_id}_ocr_yolo.json"),
                os.path.join(BASE_DIR, "downloads", f"{raw_doc_id}.json")
            ]
            all_reports = glob.glob(os.path.join(BASE_DIR, "downloads", "*_inspection_report.json")) + \
                          glob.glob(os.path.join(BASE_DIR, "exports", "database_ready", "*_ocr_yolo.json"))
            for f in all_reports:
                bname = os.path.basename(f).replace("_inspection_report.json", "").replace("_ocr_yolo.json", "")
                if re.sub(r'[\s_\-\'"]+', '', bname.lower()) == norm_key:
                    report_candidates.append(f)
                    break

            for rpath in report_candidates:
                if os.path.exists(rpath):
                    with open(rpath, "r", encoding="utf-8") as rf:
                        data = json.load(rf)
                    chars = data.get("characteristics") or data.get("detections") or []
                    if page is not None:
                        chars = [c for c in chars if int(c.get("page_number") or c.get("sheet") or 1) == int(page)]

                    sheet_map = {}
                    for idx, c in enumerate(chars):
                        s_num = int(c.get("page_number") or c.get("sheet") or 1)
                        if s_num not in sheet_map:
                            sheet_map[s_num] = []

                        bbox = c.get("bounding_box") or c.get("bbox") or [0, 0, 0, 0]
                        conf = float(c.get("confidence") or 1.0)
                        conf_pct = round(conf * 100 if conf <= 1.0 else conf, 1)
                        b_num = c.get("balloon_number") or c.get("id") or (idx + 1)
                        bc = c.get("balloon_center") or {}
                        bc_x = bc.get("x") if isinstance(bc, dict) else (int(bbox[0] + bbox[2] / 2) if len(bbox) > 2 else 0)
                        bc_y = bc.get("y") if isinstance(bc, dict) else (int(bbox[1] + bbox[3] / 2) if len(bbox) > 3 else 0)

                        sheet_map[s_num].append({
                            "object_id": str(c.get("id") or c.get("object_id") or uuid.uuid4()),
                            "balloon_number": b_num,
                            "detection_source": c.get("detection_source", "OCR"),
                            "characteristic_type": (c.get("characteristic_type") or "OTHER").upper(),
                            "cleaned_text": c.get("cleaned_text") or "",
                            "raw_ocr_text": c.get("raw_ocr_text") or "",
                            "assigned_tag": c.get("assigned_tag") or "",
                            "confidence_percent": conf_pct,
                            "bbox": {
                                "x": int(bbox[0]) if len(bbox) > 0 else 0,
                                "y": int(bbox[1]) if len(bbox) > 1 else 0,
                                "width": int(bbox[2]) if len(bbox) > 2 else 0,
                                "height": int(bbox[3]) if len(bbox) > 3 else 0
                            },
                            "balloon_center": {
                                "x": bc_x,
                                "y": bc_y
                            },
                            "nominal_value": c.get("nominal_value") or "",
                            "units": c.get("units") or "mm",
                            "notes": c.get("notes") or c.get("cleaned_text") or ""
                        })

                    actual_doc_id = os.path.basename(rpath).replace("_inspection_report.json", "").replace("_ocr_yolo.json", "")
                    fallback_doc = {
                        "document_id": actual_doc_id,
                        "drawing_file": f"{actual_doc_id}.pdf" if not actual_doc_id.endswith(".pdf") else actual_doc_id,
                        "revision": None,
                        "processing_status": "completed",
                        "sheets": []
                    }
                    for s_num in sorted(sheet_map.keys()):
                        s_dict = {
                            "sheet_number": s_num,
                            "sheet_name": f"Sheet {s_num}",
                            "total_objects": len(sheet_map[s_num]),
                            "objects": sheet_map[s_num]
                        }
                        fallback_doc["sheets"].append(s_dict)
                        fallback_doc[f"sheet {s_num}"] = s_dict

                    fallback_result = {"documents": [fallback_doc]}
                    if output_path:
                        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
                        with open(output_path, "w", encoding="utf-8") as f:
                            json.dump(fallback_result, f, indent=2)
                    return fallback_result

    hierarchical_docs = []
    conn = get_connection()
    cur = conn.cursor()

    for d in docs:
        doc_uuid = d["id"]
        doc_record = {
            "document_id": d["document_id"],
            "drawing_file": d["drawing_file"],
            "revision": d["revision"],
            "processing_status": d["processing_status"],
            "sheets": []
        }

        # Query sheets for this document
        cur.execute(
            "SELECT id, sheet_number, width_px, height_px FROM pid_sheets WHERE document_id = %s ORDER BY sheet_number" if _USE_POSTGRES else
            "SELECT id, sheet_number, width_px, height_px FROM pid_sheets WHERE document_id = ? ORDER BY sheet_number",
            (doc_uuid,)
        )
        sheet_rows = cur.fetchall()
        if page is not None:
            sheet_rows = [s for s in sheet_rows if (s[1] if isinstance(s, tuple) else s["sheet_number"]) == int(page)]

        for s_row in sheet_rows:
            sheet_uuid = s_row[0] if isinstance(s_row, tuple) else s_row["id"]
            sheet_num = s_row[1] if isinstance(s_row, tuple) else s_row["sheet_number"]
            
            # Query objects for this sheet
            cur.execute(
                """
                SELECT id, balloon_number, detection_source, characteristic_type,
                       cleaned_text, raw_ocr_text, assigned_tag, confidence_percent,
                       bbox_x, bbox_y, bbox_width, bbox_height,
                       balloon_center_x, balloon_center_y, nominal_value, units, notes
                FROM pid_objects
                WHERE document_id = %s AND sheet_id = %s
                ORDER BY balloon_number
                """ if _USE_POSTGRES else """
                SELECT id, balloon_number, detection_source, characteristic_type,
                       cleaned_text, raw_ocr_text, assigned_tag, confidence_percent,
                       bbox_x, bbox_y, bbox_width, bbox_height,
                       balloon_center_x, balloon_center_y, nominal_value, units, notes
                FROM pid_objects
                WHERE document_id = ? AND sheet_id = ?
                ORDER BY balloon_number
                """,
                (doc_uuid, sheet_uuid)
            )
            obj_rows = cur.fetchall()

            sheet_objects = []
            for o in obj_rows:
                bbox_x = o[8] if isinstance(o, tuple) else o["bbox_x"]
                bbox_y = o[9] if isinstance(o, tuple) else o["bbox_y"]
                bbox_w = o[10] if isinstance(o, tuple) else o["bbox_width"]
                bbox_h = o[11] if isinstance(o, tuple) else o["bbox_height"]
                bc_x = o[12] if isinstance(o, tuple) else o["balloon_center_x"]
                bc_y = o[13] if isinstance(o, tuple) else o["balloon_center_y"]

                sheet_objects.append({
                    "object_id": o[0] if isinstance(o, tuple) else o["id"],
                    "balloon_number": o[1] if isinstance(o, tuple) else o["balloon_number"],
                    "detection_source": o[2] if isinstance(o, tuple) else o["detection_source"],
                    "characteristic_type": o[3] if isinstance(o, tuple) else o["characteristic_type"],
                    "cleaned_text": o[4] if isinstance(o, tuple) else o["cleaned_text"],
                    "raw_ocr_text": o[5] if isinstance(o, tuple) else o["raw_ocr_text"],
                    "assigned_tag": o[6] if isinstance(o, tuple) else o["assigned_tag"] or "",
                    "confidence_percent": float(o[7]) if (o[7] is not None) else 100.0,
                    "bbox": {
                        "x": bbox_x,
                        "y": bbox_y,
                        "width": bbox_w,
                        "height": bbox_h
                    },
                    "balloon_center": {
                        "x": bc_x,
                        "y": bc_y
                    },
                    "nominal_value": o[14] if isinstance(o, tuple) else o["nominal_value"] or "",
                    "units": o[15] if isinstance(o, tuple) else o["units"] or "mm",
                    "notes": o[16] if isinstance(o, tuple) else o["notes"] or ""
                })

            sheet_dict = {
                "sheet_number": sheet_num,
                "sheet_name": f"Sheet {sheet_num}",
                "total_objects": len(sheet_objects),
                "objects": sheet_objects
            }
            doc_record["sheets"].append(sheet_dict)
            doc_record[f"sheet {sheet_num}"] = sheet_dict

        hierarchical_docs.append(doc_record)

    cur.close()
    conn.close()

    result = {"documents": hierarchical_docs}

    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

    return result


def export_instrumentation_csv(output_path: Optional[str] = None, doc_id: Optional[str] = None, page: Optional[int] = None) -> str:
    """
    Exports the Instrumentation characteristics CSV formatted matching ocr_yolo_detections_all.csv.
    """
    data = export_hierarchical_json(doc_id=doc_id, page=page)
    headers = [
        "document_id", "drawing_file", "sheet_number", "balloon_number",
        "detection_source", "characteristic_type", "cleaned_text",
        "raw_ocr_text", "assigned_tag", "confidence_percent",
        "bbox_x", "bbox_y", "bbox_width", "bbox_height",
        "balloon_center_x", "balloon_center_y", "nominal_value", "units", "notes"
    ]
    lines = [",".join(headers)]
    
    for doc in data.get("documents", []):
        d_id = doc.get("document_id", "")
        d_file = doc.get("drawing_file", "")
        for sheet in doc.get("sheets", []):
            s_num = sheet.get("sheet_number", 1)
            for obj in sheet.get("objects", []):
                bbox = obj.get("bbox", {})
                b_center = obj.get("balloon_center", {})
                
                def esc(val):
                    s = str(val if val is not None else "")
                    if "," in s or '"' in s or "\n" in s:
                        return f'"{s.replace(chr(34), chr(34)+chr(34))}"'
                    return s

                row = [
                    esc(d_id),
                    esc(d_file),
                    str(s_num),
                    str(obj.get("balloon_number", "")),
                    esc(obj.get("detection_source", "OCR")),
                    esc(obj.get("characteristic_type", "")),
                    esc(obj.get("cleaned_text", "")),
                    esc(obj.get("raw_ocr_text", "")),
                    esc(obj.get("assigned_tag", "")),
                    f"{float(obj.get('confidence_percent', 100.0)):.1f}",
                    str(bbox.get("x", 0)),
                    str(bbox.get("y", 0)),
                    str(bbox.get("width", 0)),
                    str(bbox.get("height", 0)),
                    str(b_center.get("x", 0)),
                    str(b_center.get("y", 0)),
                    esc(obj.get("nominal_value", "")),
                    esc(obj.get("units", "mm")),
                    esc(obj.get("notes", ""))
                ]
                lines.append(",".join(row))

    csv_text = "\n".join(lines) + "\n"
    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(csv_text)
            
    return csv_text



if __name__ == "__main__":
    print("Initializing P&ID Database...")
    init_db()
    print("Syncing existing detection files...")
    stats = sync_all_existing_data()
    print(f"Sync complete: {stats}")
    
    docs = get_documents_with_counts()
    print(f"Total documents in database: {len(docs)}")
    for d in docs[:3]:
        print(f" - {d['document_id']} ({d['drawing_file']}): {d['total_objects']} objects, {d['total_sheets']} sheets")

    # Export hierarchical JSON
    target_json = os.path.join(BASE_DIR, "exports", "database_ready", "hierarchical_documents_all.json")
    export_hierarchical_json(target_json)
    print(f"Exported hierarchical document-first JSON to: {target_json}")
