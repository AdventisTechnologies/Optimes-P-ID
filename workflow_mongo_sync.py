"""workflow_mongo_sync.py

Centralized workflow state and audit trail synchronization service.
Reads connection URI and database strictly from the MONGODB variable in .env.
Stores and queries data exclusively in Optimes_p&id (never writes to or reads from OptiMES40).

Collections:
  - documents: Current document status (upsert / update on every action)
  - audit_logs: Full immutable append-only timeline (insert only)

Schema matches the Document Workflow Audit specification and Screenshot 1.
"""

import time
import datetime
import hashlib
import json
import re
import threading
from typing import Optional, Dict, Any, List
from mongo_client import get_primary_database, get_collection_name, get_mongo_config


_DOCUMENT_UNIQUE_INDEX_READY = False
_WORKFLOW_INDEX_LOCK = threading.Lock()


def _ensure_workflow_indexes(db, docs_col_name: str) -> None:
    """Enforce one current-state document per business doc_id."""
    global _DOCUMENT_UNIQUE_INDEX_READY
    if _DOCUMENT_UNIQUE_INDEX_READY:
        return
    with _WORKFLOW_INDEX_LOCK:
        if _DOCUMENT_UNIQUE_INDEX_READY:
            return
        if not _DOCUMENT_UNIQUE_INDEX_READY:
            try:
                db[docs_col_name].create_index(
                    [("doc_id", 1)], unique=True, name="uq_workflow_document_doc_id"
                )
                _DOCUMENT_UNIQUE_INDEX_READY = True
            except Exception as exc:
                # Existing conflicting rows need an explicit migration; do not delete
                # or merge user records automatically.
                print(f"[WorkflowMongoSync] Could not enforce unique documents.doc_id index: {exc}", flush=True)


def _audit_semantic_key(record: Dict[str, Any]) -> str:
    """Stable identity for the meaning of an action, excluding generated timestamps."""
    def user_id(user):
        return str((user or {}).get("user_id") or (user or {}).get("name") or "").strip().lower()

    semantic = {
        "doc_id": str(record.get("doc_id") or "").strip(),
        "revision": str(record.get("revision") or "00").strip().upper(),
        "action": str(record.get("action") or "").strip().upper(),
        "stage": str(record.get("stage") or "").strip().upper(),
        "action_by": user_id(record.get("action_by")),
        "from_user": user_id(record.get("from_user")),
        "to_user": user_id(record.get("to_user")),
        "previous_status": str(record.get("previous_status") or "").strip().upper(),
        "new_status": str(record.get("new_status") or "").strip().upper(),
        "reason": str(record.get("reason") or "").strip(),
        "comments": str(record.get("comments") or "").strip(),
    }
    packed = json.dumps(semantic, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(packed.encode("utf-8")).hexdigest()


def _same_document_id(left: str, right: str) -> bool:
    """Match legacy filename-based IDs to the stable business document ID."""
    def normalize(value: str) -> str:
        value = str(value or "").strip()
        # Older code stored the upload filename (including revision) as doc_id.
        value = re.sub(r"_Rev(?:ision)?[._-]?\d+(?:\.\d+)?$", "", value, flags=re.IGNORECASE)
        return value.casefold()
    return normalize(left) == normalize(right)


def _current_document_revision(document: Dict[str, Any]) -> str:
    """Resolve revision, recovering the last real revision if an old fallback wrote '00'."""
    current = str(document.get("revision") or "").strip()
    if current and current != "00":
        return current
    for item in reversed(document.get("revision_history") or []):
        candidate = str(item.get("revision") or "").strip()
        if candidate and candidate != "00":
            return candidate
    return current


def format_day_suffix(day: int) -> str:
    """Format day with ordinal suffix, e.g. 1st, 2nd, 3rd, 24th, 26th."""
    if 11 <= day <= 13:
        return f"{day}th"
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    return f"{day}{suffix}"


IST_TZ = datetime.timezone(datetime.timedelta(hours=5, minutes=30), name="IST")


def to_ist_datetime(dt: Optional[datetime.datetime]) -> datetime.datetime:
    """Convert a UTC (naive or aware) datetime into Indian Standard Time (IST, UTC+05:30)."""
    if isinstance(dt, str):
        try:
            dt = datetime.datetime.fromisoformat(dt.replace("Z", "+00:00"))
        except Exception:
            dt = None
    if not dt or not isinstance(dt, datetime.datetime):
        dt = datetime.datetime.now(datetime.timezone.utc)
    elif dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(IST_TZ)


def format_datetime_displays(dt: Optional[datetime.datetime]):
    """Convert UTC timestamp from MongoDB to IST (UTC+05:30) matching Audit Log UI: '26th November 2026' and '12 : 54 : 39'."""
    ist_dt = to_ist_datetime(dt)
    day_str = format_day_suffix(ist_dt.day)
    date_display = ist_dt.strftime(f"{day_str} %B %Y")
    time_display = ist_dt.strftime("%H : %M : %S")
    iso_display = ist_dt.isoformat()
    return date_display, time_display, iso_display


def get_user_email(name: str, role: str) -> str:
    """Derive user email address, checking registered MongoDB employees first."""
    clean_name = (name or "User").strip()
    if clean_name:
        try:
            from mongo_client import find_employee_record
            emp = find_employee_record(clean_name, {"email_id": 1, "EmailID": 1})
            if emp:
                found_email = (emp.get("email_id") or emp.get("EmailID") or "").strip()
                if found_email:
                    return found_email
        except Exception:
            pass
    norm = clean_name.replace(" ", ".")
    if norm.lower() in ["dhanush", "dhanush.r"]:
        return "Dhanush@company.com"
    elif norm.lower() in ["vishal", "vishal.r"]:
        return "Vishal@company.com"
    elif norm.lower() in ["suganya", "suganya.m"]:
        return "Suganya@company.com"
    return f"{norm.lower()}@company.com"


def normalize_priority(priority: Optional[str]) -> Optional[str]:
    """Normalize document priority level to 'Low', 'Medium', or 'High' when provided."""
    if not priority or not isinstance(priority, str):
        return None
    p = priority.strip().lower()
    if p == "low":
        return "Low"
    if p == "medium":
        return "Medium"
    if p == "high":
        return "High"
    return priority.strip().capitalize() if priority.strip() else None


def record_workflow_event(
    doc_id: str,
    revision: str,
    action: str,
    stage: str,
    action_by: Dict[str, Any],
    from_user: Optional[Dict[str, Any]],
    to_user: Optional[Dict[str, Any]],
    previous_status: Optional[str],
    new_status: str,
    reason: Optional[str] = None,
    comments: Optional[str] = None,
    priority: Optional[str] = None,
    meta: Optional[Dict[str, Any]] = None,
    doc_updates: Optional[Dict[str, Any]] = None,
    doc_metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Insert an immutable record in audit_logs and upsert/update documents collection in Optimes_p&id (via MONGODB in .env)."""
    doc_id = re.sub(r"_Rev(?:ision)?[._-]?\d+(?:\.\d+)?$", "", str(doc_id or "").strip(), flags=re.IGNORECASE)
    db = get_primary_database()
    if db is None:
        print("[WorkflowMongoSync] Warning: MongoDB (MONGODB in .env) not available, skipping DB sync.")
        return {"status": "skipped", "message": "MongoDB not connected"}

    _, db_name = get_mongo_config()
    docs_col_name = get_collection_name("MONGO_DOCUMENTS_COLLECTION", "documents")
    audit_col_name = get_collection_name("MONGO_AUDIT_COLLECTION", "audit_logs")
    _ensure_workflow_indexes(db, docs_col_name)

    revision = revision or "00"
    revision_was_recovered = False
    if str(revision).strip().upper() == "00":
        try:
            current_doc = db[docs_col_name].find_one({"doc_id": doc_id}, {"revision": 1, "revision_history": 1}) or {}
            current_revision = _current_document_revision(current_doc)
            if current_revision and current_revision != "00":
                revision = current_revision
                revision_was_recovered = True
        except Exception as e:
            print(f"[WorkflowMongoSync] Could not resolve current revision for '{doc_id}': {e}", flush=True)

    now_dt = datetime.datetime.utcnow()
    assignment_id = f"ASN-{int(now_dt.timestamp() * 1000) % 1000000:06d}"
    norm_priority = normalize_priority(priority)
    effective_audit_priority = norm_priority
    if effective_audit_priority is None:
        try:
            existing_doc_for_prio = db[docs_col_name].find_one({"doc_id": doc_id}, {"priority": 1})
            if existing_doc_for_prio:
                effective_audit_priority = normalize_priority(existing_doc_for_prio.get("priority"))
        except Exception:
            effective_audit_priority = None

    # Construct the Audit Log record matching Screenshot 1 & Priority/Comments requirement
    audit_record = {
        "doc_id": doc_id,
        "revision": revision or "00",
        "assignment_id": assignment_id,
        "action": action,
        "stage": stage,
        "action_by": action_by,
        "from_user": from_user,
        "to_user": to_user,
        "previous_status": previous_status,
        "new_status": new_status,
        "reason": reason,
        "comments": comments,
        "priority": effective_audit_priority,
        "meta": meta or {"ip_address": "127.0.0.1", "user_agent": "OptiMES Workflow Engine"},
        "action_at": now_dt
    }

    semantic_key = _audit_semantic_key(audit_record)
    action_upper = str(action or "").strip().upper()
    try:
        if action_upper in {"IMPORTED", "UPLOADED"}:
            # Import retries for the same business document revision represent
            # one upload event even when the pipeline calls the logger twice.
            existing_event = db[audit_col_name].find_one({
                "doc_id": doc_id,
                "revision": revision or "00",
                "action": action_upper,
            })
            if not existing_event:
                # Older releases used the filename as doc_id (for example
                # PID-1001_Rev.5) while newer workflow actions use the business ID.
                existing_event = next((event for event in db[audit_col_name].find({
                    "revision": revision or "00", "action": action_upper
                }) if _same_document_id(event.get("doc_id"), doc_id)), None)
        latest_event = db[audit_col_name].find_one(
            {"doc_id": doc_id}, sort=[("action_at", -1), ("_id", -1)]
        )
        if latest_event and _audit_semantic_key(latest_event) == semantic_key:
            print(f"[WorkflowMongoSync] Skipped duplicate consecutive '{action_upper}' event for '{doc_id}'.", flush=True)
            latest_at = latest_event.get("action_at") or now_dt
            return {
                "status": "success", "duplicate": True,
                "assignment_id": latest_event.get("assignment_id"),
                "action": action_upper,
                "action_at": latest_at.isoformat() if hasattr(latest_at, "isoformat") else str(latest_at)
            }

    except Exception as e:
        print(f"[WorkflowMongoSync] Could not check for a duplicate event for '{doc_id}': {e}", flush=True)

    # Prepare document current state update
    base_doc_updates = {
        "current_stage": stage,
        "current_status": new_status,
        "last_action": action,
        "last_action_at": now_dt,
        "updatedAt": now_dt
    }
    if norm_priority:
        base_doc_updates["priority"] = norm_priority
    if comments:
        base_doc_updates["last_comments"] = comments
    if to_user:
        base_doc_updates["current_assignee"] = to_user
    elif action in ["WITHDRAWN", "APPROVED"]:
        base_doc_updates["current_assignee"] = None

    if doc_updates:
        base_doc_updates.update(doc_updates)
    if revision_was_recovered:
        base_doc_updates["revision"] = revision

    unset_updates = {}
    if action_upper in {"IMPORTED", "UPLOADED", "SUBMITTED", "RESUBMITTED"}:
        # A newly active revision/submission must not retain an old approval date.
        unset_updates["approved_at"] = ""

    try:
        # 1. Append to audit_logs (INSERT only). Repeated imports of the same
        # revision are idempotent and must not create duplicate upload rows.
        if action_upper in {"IMPORTED", "UPLOADED"}:
            # Match legacy filename-based IDs too, while leaving old audit rows
            # immutable as required by the workflow design.
            existing_event = db[audit_col_name].find_one({
                "doc_id": doc_id,
                "revision": revision or "00",
                "action": action_upper,
            })
            if not existing_event:
                existing_event = next((event for event in db[audit_col_name].find({
                    "revision": revision or "00", "action": action_upper
                }) if _same_document_id(event.get("doc_id"), doc_id)), None)
            if not existing_event:
                db[audit_col_name].insert_one(dict(audit_record))
        else:
            db[audit_col_name].insert_one(dict(audit_record))

        # 2. Upsert/Update documents collection
        update_query = {"$set": base_doc_updates}
        if unset_updates:
            update_query["$unset"] = unset_updates
        set_on_insert = {"createdAt": now_dt}
        if doc_metadata:
            # Stable document identity with revision/file history in arrays.
            base_doc_updates.setdefault("document_name", doc_metadata.get("document_name", doc_id))
            base_doc_updates.setdefault("originator", doc_metadata.get("originator", action_by))
            base_doc_updates.setdefault("reviewer", doc_metadata.get("reviewer"))
            base_doc_updates.setdefault("manager", doc_metadata.get("manager"))
            revision_entry = {
                "revision": revision or "00",
                "file": doc_metadata.get("file", {
                    "original_name": f"{doc_id}.pdf",
                    "storage_path": f"samples/{doc_id}.pdf",
                    "mime_type": "application/pdf"
                }),
                "uploaded_at": now_dt,
            }
            # Initialize the history on insert; the following updates replace
            # an existing revision entry or append it once on retries.
            set_on_insert["revision_history"] = []
        if set_on_insert:
            update_query["$setOnInsert"] = set_on_insert

        if doc_metadata and action_upper in {"IMPORTED", "UPLOADED"}:
            db[docs_col_name].update_one(
                {"doc_id": doc_id},
                {"$set": base_doc_updates, "$setOnInsert": set_on_insert},
                upsert=True,
            )
            db[docs_col_name].update_one(
                {"doc_id": doc_id, "revision_history.revision": revision_entry["revision"]},
                {"$set": {"revision_history.$": revision_entry}},
            )
            db[docs_col_name].update_one(
                {"doc_id": doc_id, "revision_history": {"$not": {"$elemMatch": {"revision": revision_entry["revision"]}}}},
                {"$push": {"revision_history": revision_entry}},
            )
            db[docs_col_name].update_one(
                {"doc_id": doc_id},
                {"$set": {"revision": revision_entry["revision"], "file": revision_entry["file"]}},
            )
        else:
            db[docs_col_name].update_one(
                {"doc_id": doc_id},
                update_query,
                upsert=True
            )
        print(f"[WorkflowMongoSync] Logged '{action}' event for '{doc_id}' in '{db_name}'.", flush=True)
    except Exception as e:
        print(f"[WorkflowMongoSync Error] Failed sync to '{db_name}': {e}", flush=True)
        return {"status": "error", "message": str(e), "action": action, "doc_id": doc_id}

    return {"status": "success", "assignment_id": assignment_id, "action": action, "action_at": now_dt.isoformat()}


def record_import_event(
    doc_id: str,
    revision: Optional[str] = None,
    originator_name: Optional[str] = None,
    reviewer_name: Optional[str] = None,
    manager_name: Optional[str] = None,
    document_name: Optional[str] = None,
    comments: Optional[str] = None,
    pages: int = 1
) -> Dict[str, Any]:
    """Upsert one stable document and keep uploaded revisions in its history."""
    # Imported drawing filenames often include revision text (e.g. PID-1001_Rev.5).
    # Workflow identity is the business document ID, not the versioned filename.
    doc_id = re.sub(r"_Rev(?:ision)?[._-]?\d+(?:\.\d+)?$", "", str(doc_id or "").strip(), flags=re.IGNORECASE)
    orig_name = (originator_name or "Dhanush").strip()
    rev_name = (reviewer_name or "").strip()
    mgr_name = (manager_name or "").strip()
    rev_str = revision or "00"
    db = get_primary_database()
    if db is not None and rev_str.strip().upper() in {"", "00"}:
        try:
            docs_col_name = get_collection_name("MONGO_DOCUMENTS_COLLECTION", "documents")
            current_doc = db[docs_col_name].find_one({"doc_id": doc_id}, {"revision": 1, "revision_history": 1}) or {}
            current_revision = _current_document_revision(current_doc)
            if current_revision and current_revision != "00":
                # "00" is used by old callers as a missing-value default. Keep
                # the real current revision instead of creating another upload.
                rev_str = current_revision
        except Exception as e:
            print(f"[WorkflowMongoSync] Could not resolve current revision for '{doc_id}': {e}", flush=True)
    doc_title = document_name or doc_id

    action_by = {
        "user_id": "USR001",
        "name": orig_name,
        "role": "ORIGINATOR",
        "email": get_user_email(orig_name, "Originator")
    }

    from_user = {
        "user_id": "USR001",
        "name": orig_name,
        "role": "ORIGINATOR"
    }

    # In screenshot 1, UPLOADED action shows to_user as null or originator
    to_user = {
        "user_id": "USR001",
        "name": orig_name,
        "role": "ORIGINATOR"
    }

    doc_metadata = {
        "document_name": doc_title,
        "file": {
            "original_name": f"{doc_title}.pdf",
            "storage_path": f"samples/{doc_title}.pdf",
            "mime_type": "application/pdf",
            "pages": pages
        },
        "originator": action_by,
        "reviewer": {
            "user_id": "USR002",
            "name": rev_name,
            "role": "REVIEWER"
        } if rev_name else None,
        "manager": {
            "user_id": "USR003",
            "name": mgr_name,
            "role": "MANAGER"
        } if mgr_name else None,
    }

    return record_workflow_event(
        doc_id=doc_id,
        revision=rev_str,
        action="IMPORTED",
        stage="ORIGINATOR",
        action_by=action_by,
        from_user=from_user,
        to_user=to_user,
        previous_status=None,
        new_status="IN_PROGRESS",
        reason=None,
        comments=comments or "I have uploaded this document",
        meta={"ip_address": "127.0.0.1", "user_agent": "OptiMES Originator Import Modal"},
        doc_updates={
            "document_name": doc_title,
            "originator": action_by,
            "reviewer": doc_metadata["reviewer"],
            "manager": doc_metadata["manager"]
        },
        doc_metadata=doc_metadata
    )


def record_submission_to_reviewer(
    doc_id: str,
    originator_name: Optional[str] = None,
    reviewer_name: Optional[str] = None,
    revision: Optional[str] = None,
    comments: Optional[str] = None,
    priority: Optional[str] = None
) -> Dict[str, Any]:
    """Push document submission to Reviewer into MongoDB."""
    orig_name = (originator_name or "Dhanush").strip()
    rev_name = (reviewer_name or "Jane Dylan").strip()
    rev_str = revision or "00"
    now_dt = datetime.datetime.utcnow()

    # A reviewer submission must have an originator import/upload entry first.
    # Some legacy upload paths ran while MongoDB was unavailable; backfill that
    # first event when the submission is later recorded successfully.
    try:
        db = get_primary_database()
        if db is not None:
            docs_col_name = get_collection_name("MONGO_DOCUMENTS_COLLECTION", "documents")
            existing_doc = db[docs_col_name].find_one({"doc_id": doc_id}) or {}
            stored_revision = _current_document_revision(existing_doc)
            if rev_str.strip().upper() in {"", "00"} and stored_revision and stored_revision != "00":
                rev_str = stored_revision
            audit_col_name = get_collection_name("MONGO_AUDIT_COLLECTION", "audit_logs")
            prior_upload = db[audit_col_name].find_one({
                "doc_id": doc_id,
                "revision": rev_str,
                "action": {"$in": ["IMPORTED", "UPLOADED"]},
            })
            if not prior_upload:
                prior_upload = next((event for event in db[audit_col_name].find({
                    "revision": rev_str,
                    "action": {"$in": ["IMPORTED", "UPLOADED"]},
                }) if _same_document_id(event.get("doc_id"), doc_id)), None)
            if not prior_upload:
                file_meta = existing_doc.get("file") or {}
                record_import_event(
                    doc_id=doc_id,
                    revision=rev_str,
                    originator_name=orig_name,
                    reviewer_name=reviewer_name,
                    manager_name=(existing_doc.get("manager") or {}).get("name"),
                    document_name=existing_doc.get("document_name") or doc_id,
                    comments="Document imported before submission to reviewer",
                    pages=int(file_meta.get("pages") or 1),
                )
    except Exception as e:
        print(f"[WorkflowMongoSync] Could not ensure initial import event for '{doc_id}': {e}", flush=True)

    action_by = {
        "user_id": "USR001",
        "name": orig_name,
        "role": "ORIGINATOR",
        "email": get_user_email(orig_name, "Originator")
    }
    from_user = {
        "user_id": "USR001",
        "name": orig_name,
        "role": "ORIGINATOR"
    }
    to_user = {
        "user_id": "USR002",
        "name": rev_name,
        "role": "REVIEWER"
    }

    return record_workflow_event(
        doc_id=doc_id,
        revision=rev_str,
        action="SUBMITTED",
        stage="REVIEWER",
        action_by=action_by,
        from_user=from_user,
        to_user=to_user,
        previous_status="IN_PROGRESS",
        new_status="SUBMITTED",
        comments=comments or "Please Go through The Doc",
        priority=priority,
        meta={"ip_address": "127.0.0.1", "user_agent": "OptiMES Originator Submit"},
        doc_updates={
            "current_stage": "REVIEWER",
            "current_status": "SUBMITTED",
            "current_assignee": to_user,
            "submitted_at": now_dt,
            "revision": rev_str
        }
    )


def record_withdrawal_from_reviewer(
    doc_id: str,
    originator_name: Optional[str] = None,
    reviewer_name: Optional[str] = None,
    revision: Optional[str] = None,
    reason: Optional[str] = None,
    comments: Optional[str] = None
) -> Dict[str, Any]:
    """Push document withdrawal by Originator into MongoDB."""
    orig_name = (originator_name or "Dhanush").strip()
    rev_name = (reviewer_name or "Jane Dylan").strip()
    rev_str = revision or "00"

    action_by = {
        "user_id": "USR001",
        "name": orig_name,
        "role": "ORIGINATOR",
        "email": get_user_email(orig_name, "Originator")
    }
    # from_user indicates who had the document prior to withdrawal (Reviewer)
    from_user = {
        "user_id": "USR002",
        "name": rev_name,
        "role": "REVIEWER"
    }
    to_user = None

    return record_workflow_event(
        doc_id=doc_id,
        revision=rev_str,
        action="WITHDRAWN",
        stage="ORIGINATOR",
        action_by=action_by,
        from_user=from_user,
        to_user=to_user,
        previous_status="SUBMITTED",
        new_status="WITHDRAWN",
        reason=reason or "Sorry sent to the wrong ID",
        comments=comments or (reason or "Sorry sent to the wrong ID"),
        meta={"ip_address": "127.0.0.1", "user_agent": "OptiMES Originator Dashboard"},
        doc_updates={
            "current_stage": "ORIGINATOR",
            "current_status": "WITHDRAWN",
            "current_assignee": None
        }
    )


def record_review_started(
    doc_id: str,
    reviewer_name: Optional[str] = None,
    originator_name: Optional[str] = None,
    revision: Optional[str] = None,
    comments: Optional[str] = None
) -> Dict[str, Any]:
    """Mark a document as opened/under review by Reviewer (Unopened -> Reviewed but Not Submitted).
    Idempotent: only records REVIEW_STARTED if the document is currently in REVIEWER / SUBMITTED state.
    """
    db = get_primary_database()
    if db is None:
        return {"status": "skipped", "message": "MongoDB not connected"}

    docs_col_name = get_collection_name("MONGO_DOCUMENTS_COLLECTION", "documents")
    existing = db[docs_col_name].find_one({"doc_id": doc_id})
    if existing:
        cur_stage = (existing.get("current_stage") or "").upper()
        cur_status = (existing.get("current_status") or "").upper()
        if cur_stage != "REVIEWER" or cur_status != "SUBMITTED":
            return {"status": "skipped", "message": f"Already in {cur_stage}/{cur_status}"}
        rev_str = revision or existing.get("revision") or "00"
        existing_revw = (existing.get("reviewer") or {}).get("name")
        rev_name = (reviewer_name or existing_revw or "Vishal").strip()
    else:
        rev_str = revision or "00"
        rev_name = (reviewer_name or "Vishal").strip()

    action_by = {
        "user_id": "USR002",
        "name": rev_name,
        "role": "REVIEWER",
        "email": get_user_email(rev_name, "Reviewer")
    }
    from_user = {
        "user_id": "USR002",
        "name": rev_name,
        "role": "REVIEWER"
    }

    return record_workflow_event(
        doc_id=doc_id,
        revision=rev_str,
        action="REVIEW_STARTED",
        stage="REVIEWER",
        action_by=action_by,
        from_user=from_user,
        to_user=None,
        previous_status="SUBMITTED",
        new_status="IN_PROGRESS",
        comments=comments or "Opened in P&ID Analyser for engineering review",
        meta={"ip_address": "127.0.0.1", "user_agent": "OptiMES Reviewer Dashboard"},
        doc_updates={
            "current_stage": "REVIEWER",
            "current_status": "IN_PROGRESS",
            "current_assignee": from_user
        }
    )


def record_send_back_to_originator(
    doc_id: str,
    reviewer_name: Optional[str] = None,
    originator_name: Optional[str] = None,
    revision: Optional[str] = None,
    reason: Optional[str] = None,
    comments: Optional[str] = None,
    reviewer_email: Optional[str] = None,
    priority: Optional[str] = None
) -> Dict[str, Any]:
    """Push Reviewer send-back action to Originator into MongoDB."""
    db = get_primary_database()
    prev_status = "SUBMITTED"
    rev_str = revision or "00"
    orig_fallback = originator_name
    revw_fallback = reviewer_name
    if db is not None:
        docs_col_name = get_collection_name("MONGO_DOCUMENTS_COLLECTION", "documents")
        existing = db[docs_col_name].find_one({"doc_id": doc_id})
        if existing:
            prev_status = existing.get("current_status") or "SUBMITTED"
            rev_str = revision or existing.get("revision") or "00"
            if not orig_fallback:
                orig_fallback = (existing.get("originator") or {}).get("name")
            if not revw_fallback:
                revw_fallback = (existing.get("reviewer") or {}).get("name")

    rev_name = (revw_fallback or "Vishal").strip()
    orig_name = (orig_fallback or "Dhanush").strip()

    action_by = {
        "user_id": "USR002",
        "name": rev_name,
        "role": "REVIEWER",
        "email": (reviewer_email or "").strip() or get_user_email(rev_name, "Reviewer")
    }
    from_user = {
        "user_id": "USR002",
        "name": rev_name,
        "role": "REVIEWER"
    }
    to_user = {
        "user_id": "USR001",
        "name": orig_name,
        "role": "ORIGINATOR"
    }

    return record_workflow_event(
        doc_id=doc_id,
        revision=rev_str,
        action="SENT_BACK",
        stage="ORIGINATOR",
        action_by=action_by,
        from_user=from_user,
        to_user=to_user,
        previous_status=prev_status,
        new_status="SENT_BACK",
        reason=reason or "Sent back to Originator for revisions",
        comments=comments or reason or "Sent back to Originator by Reviewer.",
        priority=priority,
        meta={"ip_address": "127.0.0.1", "user_agent": "OptiMES Reviewer Dashboard"},
        doc_updates={
            "current_stage": "ORIGINATOR",
            "current_status": "SENT_BACK",
            "current_assignee": to_user
        }
    )


def record_send_back_to_reviewer(
    doc_id: str,
    manager_name: Optional[str] = None,
    reviewer_name: Optional[str] = None,
    revision: Optional[str] = None,
    reason: Optional[str] = None,
    comments: Optional[str] = None,
    manager_email: Optional[str] = None,
    priority: Optional[str] = None
) -> Dict[str, Any]:
    """Push Manager send-back action to Reviewer into MongoDB."""
    db = get_primary_database()
    prev_status = "SUBMITTED"
    rev_str = revision or "00"
    mgr_fallback = manager_name
    revw_fallback = reviewer_name
    if db is not None:
        docs_col_name = get_collection_name("MONGO_DOCUMENTS_COLLECTION", "documents")
        existing = db[docs_col_name].find_one({"doc_id": doc_id})
        if existing:
            prev_status = existing.get("current_status") or "SUBMITTED"
            rev_str = revision or existing.get("revision") or "00"
            if not mgr_fallback:
                mgr_fallback = (existing.get("manager") or {}).get("name")
            if not revw_fallback:
                revw_fallback = (existing.get("reviewer") or {}).get("name")

    mgr_name = (mgr_fallback or "Suganya").strip()
    rev_name = (revw_fallback or "Vishal").strip()

    action_by = {
        "user_id": "USR003",
        "name": mgr_name,
        "role": "MANAGER",
        "email": (manager_email or "").strip() or get_user_email(mgr_name, "Manager")
    }
    from_user = {
        "user_id": "USR003",
        "name": mgr_name,
        "role": "MANAGER"
    }
    to_user = {
        "user_id": "USR002",
        "name": rev_name,
        "role": "REVIEWER"
    }

    return record_workflow_event(
        doc_id=doc_id,
        revision=rev_str,
        action="SENT_BACK",
        stage="REVIEWER",
        action_by=action_by,
        from_user=from_user,
        to_user=to_user,
        previous_status=prev_status,
        new_status="SENT_BACK",
        reason=reason or "Sent back to Reviewer for further review",
        comments=comments or reason or "Sent back to Reviewer by Manager.",
        priority=priority,
        meta={"ip_address": "127.0.0.1", "user_agent": "OptiMES Manager Dashboard"},
        doc_updates={
            "current_stage": "REVIEWER",
            "current_status": "SENT_BACK",
            "current_assignee": to_user
        }
    )


def record_submission_to_manager(
    doc_id: str,
    reviewer_name: Optional[str] = None,
    manager_name: Optional[str] = None,
    revision: Optional[str] = None,
    comments: Optional[str] = None,
    priority: Optional[str] = None
) -> Dict[str, Any]:
    """Push Reviewer submission to Manager into MongoDB."""
    rev_name = (reviewer_name or "Jane Dylan").strip()
    mgr_name = (manager_name or "Jessica Dorothy").strip()
    rev_str = revision or "00"

    action_by = {
        "user_id": "USR002",
        "name": rev_name,
        "role": "REVIEWER",
        "email": get_user_email(rev_name, "Reviewer")
    }
    from_user = {
        "user_id": "USR002",
        "name": rev_name,
        "role": "REVIEWER"
    }
    to_user = {
        "user_id": "USR003",
        "name": mgr_name,
        "role": "MANAGER"
    }

    return record_workflow_event(
        doc_id=doc_id,
        revision=rev_str,
        action="SUBMITTED",
        stage="MANAGER",
        action_by=action_by,
        from_user=from_user,
        to_user=to_user,
        previous_status="SUBMITTED",
        new_status="SUBMITTED",
        comments=comments or "Reviewed and forwarded to Manager for final approval.",
        priority=priority,
        meta={"ip_address": "127.0.0.1", "user_agent": "OptiMES Reviewer App"},
        doc_updates={
            "current_stage": "MANAGER",
            "current_status": "SUBMITTED",
            "current_assignee": to_user
        }
    )


def record_manager_approval(
    doc_id: str,
    manager_name: Optional[str] = None,
    revision: Optional[str] = None,
    comments: Optional[str] = None,
    priority: Optional[str] = None
) -> Dict[str, Any]:
    """Push Manager approval into MongoDB."""
    db = get_primary_database()
    rev_str = revision
    mgr_fallback = manager_name
    if db is not None:
        docs_col_name = get_collection_name("MONGO_DOCUMENTS_COLLECTION", "documents")
        existing = db[docs_col_name].find_one({"doc_id": doc_id})
        if existing:
            if not rev_str:
                rev_str = existing.get("revision")
            if not mgr_fallback:
                mgr_fallback = (existing.get("manager") or {}).get("name")

    mgr_name = (mgr_fallback or "Suganya").strip()
    rev_str = rev_str or "00"
    now_dt = datetime.datetime.utcnow()

    action_by = {
        "user_id": "USR003",
        "name": mgr_name,
        "role": "MANAGER",
        "email": get_user_email(mgr_name, "Manager")
    }
    from_user = {
        "user_id": "USR003",
        "name": mgr_name,
        "role": "MANAGER"
    }
    to_user = None

    return record_workflow_event(
        doc_id=doc_id,
        revision=rev_str,
        action="APPROVED",
        stage="COMPLETED",
        action_by=action_by,
        from_user=from_user,
        to_user=to_user,
        previous_status="SUBMITTED",
        new_status="APPROVED",
        comments=comments or "Approved for construction and issue.",
        priority=priority,
        meta={"ip_address": "127.0.0.1", "user_agent": "OptiMES Manager App"},
        doc_updates={
            "current_stage": "COMPLETED",
            "current_status": "APPROVED",
            "current_assignee": None,
            "approved_at": now_dt
        }
    )


def fetch_audit_logs_from_mongo(
    role: Optional[str] = None,
    user_id: Optional[str] = None,
    priority: Optional[str] = None,
    pdf: Optional[str] = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """Retrieve audit timeline logs strictly from MongoDB audit_logs.
    Formats logs into the exact UI structure displayed in the Originator Dashboard.
    """
    db = get_primary_database()
    if db is None:
        return []

    logs: List[Dict[str, Any]] = []
    audit_col_name = get_collection_name("MONGO_AUDIT_COLLECTION", "audit_logs")
    docs_col_name = get_collection_name("MONGO_DOCUMENTS_COLLECTION", "documents")
    raw_records = []
    doc_name_map: Dict[str, str] = {}

    try:
        cursor = db[audit_col_name].find().sort("action_at", -1).limit(limit)
        raw_records = list(cursor)
        doc_ids = list({row.get("doc_id") for row in raw_records if row.get("doc_id")})
        if doc_ids:
            for d_row in db[docs_col_name].find({"doc_id": {"$in": doc_ids}}, {"doc_id": 1, "document_name": 1}):
                d_id = d_row.get("doc_id")
                d_name = d_row.get("document_name")
                if d_id and d_name:
                    doc_name_map[d_id] = str(d_name).strip()
    except Exception as e:
        print(f"[WorkflowMongoSync] Notice fetching from '{db.name}.{audit_col_name}': {e}", flush=True)

    for row in raw_records:
        doc_id = row.get("doc_id", "P&ID")
        fallback_name = doc_id.split("_")[0].strip() if "_" in doc_id else doc_id
        resolved_doc_name = doc_name_map.get(doc_id) or fallback_name or doc_id
        act = row.get("action", "ACTION")
        stage = row.get("stage", "ORIGINATOR")
        act_by = row.get("action_by") or {}
        from_u = row.get("from_user") or {}
        to_u = row.get("to_user") or {}
        act_time = row.get("action_at") or datetime.datetime.utcnow()

        date_disp, time_disp, iso_disp = format_datetime_displays(act_time)

        # Action text formatting matching Screenshot 1 & 4 UI
        act_upper = str(act).upper()
        if act_upper == "WITHDRAWN":
            action_text = "was Withdrawn by"
        elif act_upper == "SUBMITTED":
            action_text = "was SUBMITTED by"
        elif act_upper in ["IMPORTED", "UPLOADED"]:
            action_text = "was IMPORTED by"
        elif act_upper == "APPROVED":
            action_text = "was Approved by"
        elif act_upper == "SENT_BACK":
            action_text = "was Sent Back by"
        elif act_upper == "REVIEW_STARTED":
            action_text = "was Opened by"
        elif act_upper == "RESUBMITTED":
            action_text = "was Resubmitted by"
        else:
            action_text = f"was {act.capitalize()} by"

        # Direction text formatting matching Screenshot 1 & 4 UI
        if act_upper == "WITHDRAWN":
            direction_text = "From Reviewer"
        elif act_upper == "SENT_BACK":
            if str(stage).upper() == "REVIEWER" or str(to_u.get("role") or "").upper() == "REVIEWER":
                direction_text = "To Reviewer"
            else:
                direction_text = "To Originator"
        elif act_upper == "REVIEW_STARTED":
            direction_text = "In Review"
        elif act_upper in ["IMPORTED", "UPLOADED"]:
            direction_text = "To Originator"
        elif act_upper == "APPROVED":
            direction_text = "To Manager"
        elif stage == "MANAGER" or to_u.get("role") == "MANAGER":
            direction_text = "To Manager"
        elif stage == "REVIEWER" or to_u.get("role") == "REVIEWER":
            direction_text = "To Reviewer"
        else:
            direction_text = "To Originator"

        comments_raw = row.get("comments") or row.get("reason") or "Action logged"
        user_name = act_by.get("name") or "Dhanush"
        user_role = act_by.get("role") or "Originator"
        user_email = act_by.get("email") or get_user_email(user_name, user_role)

        revision_val = row.get("revision", "2")
        # Format revision string nicely
        rev_disp = f"Revision Number - {revision_val}"

        logs.append({
            "id": str(row.get("_id", f"log-{time.time()}")),
            "doc_id": doc_id,
            "doc_name": resolved_doc_name,
            "pages": row.get("pages", 7),
            "doc_id_code": f"Document ID - {doc_id}",
            "revision": rev_disp,
            "raw_rev": revision_val,
            "action": act_upper,
            "action_text": action_text,
            "stage": stage,
            "action_by": {
                "user_id": act_by.get("user_id", "USR001"),
                "name": user_name,
                "role": user_role,
                "email": user_email
            },
            "from_user": from_u,
            "to_user": to_u,
            "direction": direction_text,
            "comments": f'Comments : "{comments_raw}"',
            "raw_comments": comments_raw,
            "priority": normalize_priority(row.get("priority")),
            "date_display": date_disp,
            "time_display": time_disp,
            "timestamp": iso_disp
        })

    # Apply filters
    if role and role.strip() and role.strip().lower() != "all":
        r_target = role.strip().lower()
        logs = [l for l in logs if l.get("action_by", {}).get("role", "").lower() == r_target]

    if user_id and user_id.strip() and user_id.strip().lower() != "all":
        u_target = user_id.strip().lower()
        logs = [
            l for l in logs
            if u_target in l.get("action_by", {}).get("email", "").lower()
            or u_target in l.get("action_by", {}).get("name", "").lower()
            or u_target in l.get("action_by", {}).get("user_id", "").lower()
        ]

    if priority and priority.strip() and priority.strip().lower() != "all":
        p_target = priority.strip().lower()
        if p_target in ["none", "not set", "unset"]:
            logs = [l for l in logs if not l.get("priority")]
        else:
            norm_p = normalize_priority(priority)
            logs = [l for l in logs if (l.get("priority") or "").lower() == (norm_p or p_target).lower()]

    if pdf and pdf.strip():
        pdf_q = pdf.strip().lower()
        logs = [
            l for l in logs
            if pdf_q in str(l.get("doc_name") or "").lower()
            or pdf_q in str(l.get("doc_id") or "").lower()
            or pdf_q in str(l.get("doc_id_code") or "").lower()
        ]

    return logs


def fetch_dashboard_documents_from_mongo(role: Optional[str] = "Originator") -> List[Dict[str, Any]]:
    """Retrieve real documents stored in MongoDB documents collection.
    When role='Reviewer', filters strictly to documents in REVIEWER / MANAGER / COMPLETED stages
    and tags each document with its Reviewer status bucket:
      - 'unopened': REVIEWER + SUBMITTED
      - 'reviewed_not_submitted': REVIEWER + IN_PROGRESS / SENT_BACK
      - 'reviewed_and_submitted': MANAGER / COMPLETED
    When role='Manager', filters strictly to documents in MANAGER / COMPLETED stages (or APPROVED)
    and tags each document with its Manager approval bucket:
      - 'pending_approval': MANAGER + not APPROVED
      - 'approved': COMPLETED or APPROVED
    """
    db = get_primary_database()
    if db is None:
        return []

    role_norm = (role or "").strip().lower()
    is_reviewer = role_norm == "reviewer"
    is_manager = role_norm == "manager"
    docs = []
    docs_col_name = get_collection_name("MONGO_DOCUMENTS_COLLECTION", "documents")
    try:
        cursor = db[docs_col_name].find().sort("updatedAt", -1)
        for d in cursor:
            doc_id = d.get("doc_id", "")
            if not doc_id:
                continue
            stage = (d.get("current_stage") or "ORIGINATOR").lower()
            status = (d.get("current_status") or "IN_PROGRESS").upper()

            if is_reviewer and stage not in ("reviewer", "manager", "completed"):
                continue
            if is_manager and stage not in ("manager", "completed") and status != "APPROVED":
                continue

            # Determine Originator, Reviewer, and Manager statuses and buckets
            is_submitted = status in ["SUBMITTED", "APPROVED"] or stage in ["reviewer", "manager", "completed"]
            status_str = "Submitted" if is_submitted else "Not Submitted"

            reviewer_bucket = "unopened"
            if stage in ("manager", "completed") or status == "APPROVED":
                reviewer_bucket = "reviewed_and_submitted"
            elif stage == "reviewer" and status in ("IN_PROGRESS", "SENT_BACK"):
                reviewer_bucket = "reviewed_not_submitted"

            manager_bucket = "approved" if (stage == "completed" or status == "APPROVED") else "pending_approval"

            if is_manager:
                if manager_bucket == "approved":
                    status_label = "Status - Approved by Manager"
                else:
                    status_label = "Status - Pending Approval"
            elif is_reviewer:
                if status == "APPROVED" or stage == "completed":
                    status_label = "Status - Approved by Manager"
                elif stage == "manager":
                    status_label = "Status - Submitted to Manager"
                elif stage == "reviewer" and status == "SENT_BACK":
                    status_label = "Status - Sent Back by Manager"
                elif reviewer_bucket == "reviewed_not_submitted":
                    status_label = "Status - Reviewed (Not Submitted)"
                else:
                    status_label = "Status - Unopened"
            else:
                if status == "WITHDRAWN":
                    status_label = "Status - Withdrawn from Reviewer"
                elif status == "SENT_BACK" and stage == "reviewer":
                    status_label = "Status - Returned to Reviewer by Manager"
                elif status == "SENT_BACK":
                    status_label = "Status - Sent Back by Reviewer"
                elif status == "APPROVED":
                    status_label = "Status - Approved by Manager"
                elif is_submitted:
                    status_label = f"Status - Submitted to {stage.capitalize()}"
                else:
                    status_label = "Status - Not Viewed Yet"

            # Date badge (IST)
            dt_badge = "Today"
            act_time = d.get("updatedAt") or d.get("createdAt") or d.get("last_action_at")
            if isinstance(act_time, datetime.datetime):
                dt_badge = to_ist_datetime(act_time).strftime("%d %b")

            orig = d.get("originator") or {}
            revw = d.get("reviewer") or {}
            mgr = d.get("manager") or {}
            file_info = d.get("file") or {}

            doc_title = d.get("document_name") or doc_id
            rev_num = d.get("revision") or "00"

            docs.append({
                "id": doc_id,
                "title": doc_title,
                "doc_id_code": f"Document ID - {doc_id}",
                "revision": f"Revision Number - {rev_num}",
                "raw_rev": rev_num,
                "pages": file_info.get("pages", 1),
                "originator_name": orig.get("name", "Originator"),
                "reviewer_name": revw.get("name", "Reviewer"),
                "manager_name": mgr.get("name", "Manager"),
                "date_badge": dt_badge,
                "stage": stage,
                "raw_status": status,
                "status": status_str,
                "reviewer_bucket": reviewer_bucket,
                "manager_bucket": manager_bucket,
                "priority": normalize_priority(d.get("priority")),
                "status_label": status_label
            })
    except Exception as e:
        print(f"[WorkflowMongoSync] Notice reading documents from '{db.name}.{docs_col_name}': {e}", flush=True)

    return docs

