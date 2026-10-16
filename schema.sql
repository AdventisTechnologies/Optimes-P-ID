-- ==============================================================================
-- P&ID Documents & Object Detection Database Schema
-- Architecture: P&ID Document -> Sheets -> Detected Objects -> Details
-- Compatible with PostgreSQL 13+
-- ==============================================================================

-- Enable UUID generation extension if not already available
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ------------------------------------------------------------------------------
-- 1. Main Document Table: pid_documents
-- Stores each P&ID drawing and its high-level metadata (one record per drawing).
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pid_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    document_id VARCHAR(255) NOT NULL UNIQUE,
    drawing_file VARCHAR(500) NOT NULL,
    revision VARCHAR(50),
    project_name VARCHAR(255),
    file_path TEXT,
    total_sheets INTEGER DEFAULT 0,

    processing_status VARCHAR(30) NOT NULL DEFAULT 'pending'
        CHECK (
            processing_status IN (
                'pending', 'processing', 'completed', 'failed'
            )
        ),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- 2. Drawing Sheets Table: pid_sheets
-- Stores individual sheets/pages within a P&ID document.
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pid_sheets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    document_id UUID NOT NULL
        REFERENCES pid_documents(id) ON DELETE CASCADE,

    sheet_number INTEGER NOT NULL,
    width_px INTEGER,
    height_px INTEGER,
    image_path TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (document_id, sheet_number),
    UNIQUE (id, document_id)
);

-- ------------------------------------------------------------------------------
-- 3. Detected Objects Table: pid_objects
-- Stores all equipment, valves, instruments, notes, and tags.
-- Uses internal UUID as primary key while referencing document and sheet.
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pid_objects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    document_id UUID NOT NULL,
    sheet_id UUID NOT NULL,

    balloon_number INTEGER,
    detection_source VARCHAR(50),
    characteristic_type VARCHAR(100),

    cleaned_text TEXT,
    raw_ocr_text TEXT,
    assigned_tag VARCHAR(255),

    confidence_percent NUMERIC(5,2)
        CHECK (
            confidence_percent IS NULL
            OR confidence_percent BETWEEN 0 AND 100
        ),

    bbox_x INTEGER,
    bbox_y INTEGER,
    bbox_width INTEGER,
    bbox_height INTEGER,

    balloon_center_x INTEGER,
    balloon_center_y INTEGER,

    nominal_value TEXT,
    units VARCHAR(50),
    notes TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    FOREIGN KEY (sheet_id, document_id)
        REFERENCES pid_sheets(id, document_id)
        ON DELETE CASCADE,

    UNIQUE (document_id, sheet_id, balloon_number)
);

-- ------------------------------------------------------------------------------
-- 4. Detection Runs Table: detection_runs (Optional Production History Tracking)
-- Tracks model execution versions, timestamps, and detection batches.
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS detection_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES pid_documents(id) ON DELETE CASCADE,
    run_number INTEGER NOT NULL,
    model_version VARCHAR(100),
    ocr_engine_version VARCHAR(100),
    total_detections INTEGER DEFAULT 0,
    status VARCHAR(30) DEFAULT 'completed',
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (document_id, run_number)
);

-- ------------------------------------------------------------------------------
-- 5. Object Detections History Table: object_detections
-- Stores snapshot detections for specific processing runs.
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS object_detections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id UUID NOT NULL REFERENCES detection_runs(id) ON DELETE CASCADE,
    object_id UUID REFERENCES pid_objects(id) ON DELETE SET NULL,
    document_id UUID NOT NULL REFERENCES pid_documents(id) ON DELETE CASCADE,
    sheet_number INTEGER NOT NULL,
    balloon_number INTEGER,
    raw_text TEXT,
    confidence_percent NUMERIC(5,2),
    bbox_x INTEGER,
    bbox_y INTEGER,
    bbox_width INTEGER,
    bbox_height INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- ------------------------------------------------------------------------------
-- Performance Indexes for Ultra-Fast Queries
-- ------------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_pid_sheets_document
    ON pid_sheets(document_id, sheet_number);

CREATE INDEX IF NOT EXISTS idx_pid_objects_document
    ON pid_objects(document_id);

CREATE INDEX IF NOT EXISTS idx_pid_objects_sheet
    ON pid_objects(sheet_id);

CREATE INDEX IF NOT EXISTS idx_pid_objects_type
    ON pid_objects(document_id, characteristic_type);

CREATE INDEX IF NOT EXISTS idx_pid_objects_tag
    ON pid_objects(document_id, assigned_tag);

CREATE INDEX IF NOT EXISTS idx_detection_runs_document
    ON detection_runs(document_id);

CREATE INDEX IF NOT EXISTS idx_object_detections_run
    ON object_detections(run_id);
