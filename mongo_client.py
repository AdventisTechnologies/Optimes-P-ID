"""
MongoDB Client Manager for OptiMES P&ID Platform
Reads the connection link and target database strictly from the MONGODB variable in .env.
Stores and queries data exclusively in Optimes_p&id (never writes to or reads from OptiMES40).
"""

import os
import hmac
import hashlib
import secrets
import logging
from typing import Optional, Tuple
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.collection import Collection
from pymongo.database import Database
from pymongo.uri_parser import parse_uri

logger = logging.getLogger("optimes_pid.mongo")

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_BASE_DIR)


def load_project_env() -> None:
    """Load environment variables from .env (app directory first, then workspace root)."""
    env_candidates = (os.path.join(_BASE_DIR, ".env"), os.path.join(_ROOT_DIR, ".env"))
    try:
        from dotenv import load_dotenv
        for env_path in env_candidates:
            if os.path.exists(env_path):
                load_dotenv(env_path, override=False)
        return
    except ImportError:
        pass

    # Fallback parser if python-dotenv is not installed in the active interpreter
    for env_path in env_candidates:
        if not os.path.exists(env_path):
            continue
        try:
            with open(env_path, "r", encoding="utf-8") as ef:
                for raw_line in ef:
                    line = raw_line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip('"').strip("'")
                    if key and key not in os.environ:
                        os.environ[key] = val
        except Exception as e:
            logger.warning("[Env] Failed reading %s: %s", env_path, e)


load_project_env()


def get_mongo_config() -> Tuple[str, str]:
    """
    Resolve MongoDB connection URI and database name exclusively from the MONGODB env var in .env.
    Returns (mongo_uri, db_name).
    """
    load_project_env()
    mongo_uri = (os.getenv("MONGODB") or "").strip()
    if not mongo_uri:
        logger.error("[MongoDB] MONGODB environment variable is not set in .env.")
        return "", ""

    try:
        parsed = parse_uri(mongo_uri)
        db_name = (parsed.get("database") or "").strip()
    except Exception as e:
        logger.error("[MongoDB] Invalid MONGODB URI in .env: %s", e)
        return "", ""

    if not db_name:
        logger.error("[MongoDB] MONGODB URI in .env must include the database name (e.g. .../Optimes_p&id).")
        return "", ""

    return mongo_uri, db_name


def get_collection_name(env_key: str, default_name: str) -> str:
    """Read collection name from .env with a safe default."""
    load_project_env()
    return (os.getenv(env_key) or default_name).strip()


COLLECTION_PRIMARY = get_collection_name("MONGO_BOM_COLLECTION", "Bill_of_material")
COLLECTION_EMPLOYEE = get_collection_name("MONGO_EMPLOYEE_COLLECTION", "Employee_details")

_client: Optional[MongoClient] = None
_client_uri: Optional[str] = None


def get_mongo_client(uri: Optional[str] = None) -> Optional[MongoClient]:
    """Return a singleton MongoClient instance using MONGODB from .env, or None if unreachable."""
    global _client, _client_uri
    target_uri = (uri or "").strip()
    if not target_uri:
        target_uri, _ = get_mongo_config()
    if not target_uri:
        return None

    if _client is not None and _client_uri == target_uri:
        try:
            _client.admin.command("ping")
            return _client
        except Exception:
            _client = None
            _client_uri = None

    timeout_ms = int(os.getenv("MONGO_SERVER_SELECTION_TIMEOUT_MS", "2500"))
    try:
        _client = MongoClient(target_uri, serverSelectionTimeoutMS=timeout_ms)
        _client.admin.command("ping")
        _client_uri = target_uri
        _, db_name = get_mongo_config()
        logger.info("[MongoDB] Connected successfully via MONGODB env var (target DB: %s)", db_name)
        return _client
    except Exception as e:
        logger.warning("[MongoDB] Warning: Could not connect to MongoDB configured in MONGODB: %s", e)
        _client = None
        _client_uri = None
        return None


def get_primary_database() -> Optional[Database]:
    """Return the single target MongoDB Database specified by MONGODB in .env (Optimes_p&id)."""
    mongo_uri, db_name = get_mongo_config()
    if not mongo_uri or not db_name:
        return None
    client = get_mongo_client(mongo_uri)
    if client is None:
        return None
    return client[db_name]


def get_bom_collections() -> Tuple[Optional[Collection], Optional[Collection]]:
    """
    Return tuple (primary_collection, None).
    BOM records are stored strictly in Optimes_p&id (Bill_of_material); OptiMES40 is not used.
    """
    db = get_primary_database()
    if db is None:
        return None, None
    try:
        bom_col_name = get_collection_name("MONGO_BOM_COLLECTION", "Bill_of_material")
        primary_col = db[bom_col_name]
        return primary_col, None
    except Exception as e:
        logger.error("[MongoDB] Error obtaining BOM collection: %s", e)
        return None, None


def ensure_indexes(col: Collection):
    """Ensure fast lookup and uniqueness indexes on the target collection."""
    try:
        # Drop obsolete indexes from previous schema iterations
        obsolete_indexes = [
            "idx_doc_rev_unique",
            "idx_timestamp_desc",
            "idx_valve_tag_text",
            "idx_fused_tag_text",
            "idx_missing_balloon_id"
        ]
        existing = [idx["name"] for idx in col.list_indexes()]
        for obs in obsolete_indexes:
            if obs in existing:
                try:
                    col.drop_index(obs)
                except Exception:
                    pass

        # Index on top-level document_id and revision_no
        col.create_index(
            [("document_id", ASCENDING), ("revision_no", ASCENDING)],
            name="idx_top_doc_rev"
        )
        # Reverse chronological index on timestamp
        col.create_index(
            [("iso_timestamp", DESCENDING)],
            name="idx_top_timestamp_desc"
        )
        # Multikey index on tagged_together valve tags
        col.create_index(
            [("bill_of_material.tagged_together.items.tag_text", ASCENDING)],
            name="idx_tagged_together_tag"
        )
        # Multikey index on unmapped_elements items
        col.create_index(
            [("bill_of_material.unmapped_elements.items.balloon_id", ASCENDING)],
            name="idx_unmapped_balloon_id"
        )
    except Exception as e:
        logger.warning("[MongoDB] Index creation notice: %s", e)


def is_mongo_available() -> bool:
    """Check whether local MongoDB instance is reachable."""
    client = get_mongo_client()
    return client is not None


def _issue_session_token(emp_id: str, role: str) -> str:
    """Issue an HMAC-signed session token using AUTH_SECRET_KEY from .env."""
    import time
    secret_key = (os.getenv("AUTH_SECRET_KEY") or "").strip() or secrets.token_hex(32)
    nonce = secrets.token_hex(8)
    payload = f"{emp_id}:{role}:{int(time.time())}:{nonce}"
    sig = hmac.new(secret_key.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"optimes.{payload}.{sig}"


def get_employee_collection() -> Optional[Collection]:
    """Return employee collection inside the database from MONGODB in .env (Optimes_p&id)."""
    db = get_primary_database()
    if db is None:
        return None
    try:
        preferred = get_collection_name("MONGO_EMPLOYEE_COLLECTION", "Employee_details")
        candidates = []
        for c_name in (preferred, "Employee_details", "Employee_deteils"):
            if c_name and c_name not in candidates:
                candidates.append(c_name)

        for c_name in candidates:
            col = db[c_name]
            if col.count_documents({}) > 0:
                return col

        # Auto-seed only into Optimes_p&id if no employee documents exist in any candidate collection
        target_col = db[preferred]
        try:
            from scripts.seed_employee_details import seed_employee_details
            seed_employee_details()
        except Exception:
            pass
        return target_col
    except Exception as e:
        logger.error("[MongoDB] Error obtaining employee collection: %s", e)
        return None


def authenticate_employee(identifier: str, password: str) -> Tuple[bool, Optional[dict], str]:
    """
    Authenticate against the Optimes_p&id employee collection (via MONGODB in .env).
    Matches username (email, employee_name, employee_id, username).
    Verifies password (bcrypt hash or legacy stored text).
    Returns (success: bool, user_data: Optional[dict], message: str).
    """
    import re
    clean_id = (identifier or "").strip()
    clean_pwd = (password or "").strip()
    if not clean_id:
        return False, None, "Username or email is required."
    if not clean_pwd:
        return False, None, "Password is required."

    db = get_primary_database()
    if db is None:
        return False, None, "Database connection error. MongoDB is not reachable."

    regex = re.compile(f"^{re.escape(clean_id)}$", re.IGNORECASE)
    or_clauses = [
        {"email_id": regex},
        {"EmailID": regex},
        {"email": regex},
        {"employee_name": regex},
        {"Name": regex},
        {"username": regex},
        {"EmployeeID": regex},
        {"employee_id": regex}
    ]
    try:
        int_id = int(clean_id)
        or_clauses.append({"employee_id": int_id})
    except ValueError:
        pass

    preferred = get_collection_name("MONGO_EMPLOYEE_COLLECTION", "Employee_details")
    candidates = []
    for c_name in (preferred, "Employee_details", "Employee_deteils"):
        if c_name and c_name not in candidates:
            candidates.append(c_name)

    emp = None
    for c_name in candidates:
        try:
            found = db[c_name].find_one({"$or": or_clauses})
            if found:
                emp = found
                break
        except Exception:
            pass

    if not emp:
        # Ensure initial seed if all collections in Optimes_p&id are empty
        col = get_employee_collection()
        if col is not None:
            emp = col.find_one({"$or": or_clauses})

    if not emp:
        return False, None, f"User or email '{identifier}' not found in Employee database."

    if emp.get("is_active") is False:
        return False, None, "Employee account is inactive."

    # Verify Password
    stored_pwd = str(emp.get("password") or emp.get("Password") or "").strip()
    pwd_match = False
    if stored_pwd.startswith("$2"):
        try:
            import bcrypt
            if bcrypt.checkpw(clean_pwd.encode("utf-8"), stored_pwd.encode("utf-8")):
                pwd_match = True
        except Exception:
            pass
    elif stored_pwd.startswith("pbkdf2_sha256$"):
        pwd_match = _verify_pbkdf2_password(clean_pwd, stored_pwd)
    elif stored_pwd and hmac.compare_digest(clean_pwd.encode("utf-8"), stored_pwd.encode("utf-8")):
        pwd_match = True

    if not pwd_match:
        return False, None, "Invalid password."

    # Determine Role
    desig = str(emp.get("designation") or emp.get("Designation") or emp.get("role") or "").strip()
    desig_upper = desig.upper()
    if "MANAGER" in desig_upper:
        role = "Manager"
    elif "REVIEWER" in desig_upper or "QA" in desig_upper:
        role = "Reviewer"
    else:
        role = "Originator"

    permissions_map = {
        "Originator": ["upload", "fill_details", "import", "view", "inspect", "bom", "export"],
        "Reviewer": ["view", "inspect", "bom", "export"],
        "Manager": ["view", "inspect", "bom", "export", "approve"]
    }

    name = emp.get("employee_name") or emp.get("Name") or clean_id
    email = emp.get("email_id") or emp.get("EmailID") or emp.get("email") or ""
    emp_id = str(emp.get("employee_id") or emp.get("EmployeeID") or "1001")
    dept = emp.get("department") or emp.get("Department") or "Engineering Department"
    title = desig or role

    user_info = {
        "status": "success",
        "username": name,
        "email": email,
        "role": role,
        "name": name,
        "title": title,
        "department": dept,
        "employee_id": emp_id,
        "permissions": permissions_map.get(role, permissions_map["Originator"]),
        "token": _issue_session_token(emp_id, role)
    }
    return True, user_info, "Authentication successful."


_DESIGNATION_CANONICAL = {
    "originator": "Originator",
    "reviewer": "Reviewer",
    "manager": "Manager",
}


def _get_employee_collection_candidates() -> Tuple[Optional[Database], list, Optional[Collection]]:
    """
    Resolve target Optimes_p&id write collection from MONGO_EMPLOYEE_COLLECTION in .env,
    plus legacy candidate collections for backward-compatible reads.
    """
    db = get_primary_database()
    if db is None:
        return None, [], None
    preferred = get_collection_name("MONGO_EMPLOYEE_COLLECTION", "Employee_details")
    candidates = []
    for c_name in (preferred, "Employee_details", "Employee_deteils"):
        if c_name and c_name not in candidates:
            candidates.append(c_name)
    return db, candidates, db[preferred]


def find_employee_record(identifier: str, fields: Optional[dict] = None) -> Optional[dict]:
    """Find an employee across MONGO_EMPLOYEE_COLLECTION and legacy collections."""
    import re
    clean = (identifier or "").strip()
    if not clean:
        return None
    db, candidates, _ = _get_employee_collection_candidates()
    if db is None:
        return None
    reg = re.compile(f"^{re.escape(clean)}$", re.IGNORECASE)
    or_clauses = [
        {"email_id": reg},
        {"EmailID": reg},
        {"email": reg},
        {"employee_name": reg},
        {"Name": reg},
        {"username": reg},
        {"EmployeeID": reg},
        {"employee_id": reg},
    ]
    try:
        or_clauses.append({"employee_id": int(clean)})
    except ValueError:
        pass
    for c_name in candidates:
        try:
            doc = db[c_name].find_one({"$or": or_clauses}, fields)
            if doc:
                return doc
        except Exception:
            pass
    return None


_PASSWORD_REQUIREMENTS = (
    ("at least 8 characters", lambda p: len(p) >= 8),
    ("an uppercase letter (A-Z)", lambda p: any(ch.isupper() for ch in p)),
    ("a lowercase letter (a-z)", lambda p: any(ch.islower() for ch in p)),
    ("a number (0-9)", lambda p: any(ch.isdigit() for ch in p)),
    ("a special character", lambda p: any(not ch.isalnum() and not ch.isspace() for ch in p)),
)


def validate_password_strength(raw_password: str) -> list:
    """Return unmet password requirement descriptions for a candidate password."""
    pwd = (raw_password or "").strip()
    return [label for label, check in _PASSWORD_REQUIREMENTS if not check(pwd)]


_PBKDF2_ITERATIONS = 310000


def _hash_employee_password(raw_password: str) -> str:
    """Hash a password with Python stdlib PBKDF2-HMAC-SHA256 (works in any Python env without external binaries)."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", raw_password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def _verify_pbkdf2_password(raw_password: str, stored_hash: str) -> bool:
    """Verify a password against a 'pbkdf2_sha256$<iterations>$<salt_hex>$<digest_hex>' hash."""
    try:
        parts = stored_hash.split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
            return False
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected = bytes.fromhex(parts[3])
        actual = hashlib.pbkdf2_hmac("sha256", raw_password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def register_employee(
    employee_id: str,
    employee_name: str,
    designation: str,
    department: str,
    email_id: str,
    password: str,
    phone_no: str,
) -> Tuple[bool, Optional[dict], str, int]:
    """
    Validate and insert a new employee account into Optimes_p&id[MONGO_EMPLOYEE_COLLECTION].
    Returns (success, public_user_dict, message, http_status).
    """
    import re
    import datetime

    raw_emp_id = str(employee_id or "").strip()
    clean_name = (employee_name or "").strip()
    raw_desig = (designation or "").strip().lower()
    clean_dept = (department or "").strip()
    clean_email = (email_id or "").strip().lower()
    clean_pwd = (password or "").strip()
    clean_phone = (phone_no or "").strip()

    if not raw_emp_id:
        return False, None, "Employee ID is required.", 400
    if not clean_name:
        return False, None, "Employee name is required.", 400
    canonical_desig = _DESIGNATION_CANONICAL.get(raw_desig)
    if not canonical_desig:
        return False, None, "Designation must be one of Originator, Reviewer, or Manager.", 400
    if not clean_dept:
        return False, None, "Department is required.", 400
    if not clean_email or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", clean_email):
        return False, None, "Please enter a valid Email ID.", 400
    phone_digits = re.sub(r"\D", "", clean_phone)
    if len(phone_digits) < 7 or len(phone_digits) > 15:
        return False, None, "Please enter a valid phone number (7 to 15 digits).", 400
    missing_pwd_rules = validate_password_strength(clean_pwd)
    if missing_pwd_rules:
        return False, None, f"Password must contain {', '.join(missing_pwd_rules)}.", 400

    db, candidate_cols, target_col = _get_employee_collection_candidates()
    if db is None or target_col is None:
        return False, None, "Database connection error. MongoDB is not reachable.", 503

    try:
        stored_emp_id = int(raw_emp_id) if raw_emp_id.isdigit() else raw_emp_id
    except ValueError:
        stored_emp_id = raw_emp_id

    email_regex = re.compile(f"^{re.escape(clean_email)}$", re.IGNORECASE)
    id_clauses = [
        {"employee_id": raw_emp_id},
        {"EmployeeID": raw_emp_id},
    ]
    if isinstance(stored_emp_id, int):
        id_clauses.extend([{"employee_id": stored_emp_id}, {"EmployeeID": stored_emp_id}])

    for c_name in candidate_cols:
        try:
            col = db[c_name]
            if col.find_one({"$or": [{"email_id": email_regex}, {"EmailID": email_regex}, {"email": email_regex}]}):
                return False, None, f"An account with Email ID '{clean_email}' already exists.", 409
            if col.find_one({"$or": id_clauses}):
                return False, None, f"Employee ID '{raw_emp_id}' is already registered.", 409
        except Exception as exc:
            logger.warning("[SignUp] Duplicate check notice in '%s': %s", c_name, exc)

    doc_to_insert = {
        "employee_id": stored_emp_id,
        "employee_name": clean_name,
        "designation": canonical_desig,
        "department": clean_dept,
        "email_id": clean_email,
        "password": _hash_employee_password(clean_pwd),
        "phone_no": clean_phone,
        "created_at": datetime.datetime.utcnow(),
        "is_active": True,
    }

    try:
        target_col.insert_one(doc_to_insert)
    except Exception as exc:
        logger.error("[SignUp] Failed inserting employee into '%s': %s", target_col.full_name, exc)
        return False, None, "Could not save employee record to MongoDB.", 500

    public_user = {
        "employee_id": str(stored_emp_id),
        "employee_name": clean_name,
        "designation": canonical_desig,
        "department": clean_dept,
        "email_id": clean_email,
        "phone_no": clean_phone,
    }
    return True, public_user, f"Account created successfully for {clean_name} ({canonical_desig}).", 201


def list_registered_employees() -> list:
    """Return deduplicated non-sensitive metadata of employees stored in Optimes_p&id."""
    db, candidates, _ = _get_employee_collection_candidates()
    if db is None:
        return []
    employees = []
    seen_keys = set()
    for c_name in candidates:
        try:
            for d in db[c_name].find(
                {},
                {"_id": 0, "employee_id": 1, "employee_name": 1, "Name": 1, "designation": 1, "Designation": 1, "department": 1, "Department": 1, "email_id": 1, "EmailID": 1, "is_active": 1},
            ):
                if d.get("is_active") is False:
                    continue
                name = (d.get("employee_name") or d.get("Name") or "").strip()
                if not name:
                    continue
                desig = (d.get("designation") or d.get("Designation") or "Originator").strip()
                email = (d.get("email_id") or d.get("EmailID") or "").strip()
                emp_id = str(d.get("employee_id") or "")
                dedup_key = (email or emp_id or name).lower()
                if dedup_key in seen_keys:
                    continue
                seen_keys.add(dedup_key)
                employees.append({
                    "employee_id": emp_id,
                    "employee_name": name,
                    "designation": desig,
                    "department": (d.get("department") or d.get("Department") or "").strip(),
                    "email_id": email,
                })
        except Exception as exc:
            logger.warning("[Employees] Could not list employees from '%s': %s", c_name, exc)
    return employees


def get_existing_mongodb_documents(query_str: Optional[str] = None):
    """
    Query MongoDB (Optimes_p&id.Bill_of_material via MONGODB in .env) for existing P&ID documents.
    Returns list of distinct document suggestions.
    """
    p_col, m_col = get_bom_collections()
    if p_col is None and m_col is None:
        return []

    col = p_col if p_col is not None else m_col
    filter_dict = {}
    if query_str and query_str.strip():
        import re
        q = query_str.strip()
        reg = re.compile(re.escape(q), re.IGNORECASE)
        filter_dict = {"$or": [{"document_id": reg}, {"_id": reg}, {"drawing_filename": reg}]}

    docs = []
    seen = set()
    try:
        cursor = col.find(filter_dict, {
            "document_id": 1,
            "revision_no": 1,
            "originator_name": 1,
            "orginator_name": 1,
            "reviewer_name": 1,
            "manager_name": 1,
            "date": 1,
            "drawing_filename": 1,
            "total_pages": 1,
            "discipline": 1,
            "iso_timestamp": 1
        }).sort("iso_timestamp", -1)

        for d in cursor:
            doc_id = d.get("document_id") or d.get("_id")
            if not doc_id:
                continue
            rev = d.get("revision_no") or "REV_01"
            key = f"{doc_id}_{rev}"
            if key in seen:
                continue
            seen.add(key)
            docs.append({
                "document_id": doc_id,
                "revision_no": rev,
                "originator_name": d.get("originator_name") or d.get("orginator_name") or "",
                "reviewer_name": d.get("reviewer_name") or "",
                "manager_name": d.get("manager_name") or "",
                "date": d.get("date") or "",
                "drawing_filename": d.get("drawing_filename") or f"{doc_id}.pdf",
                "total_pages": d.get("total_pages", 1),
                "discipline": d.get("discipline") or "Piping & Instrumentation",
                "exists_in_mongo": True
            })
    except Exception as e:
        logger.error("[MongoDB] Error querying existing documents: %s", e)
    return docs


def check_document_exists_in_mongo(doc_id: str, rev: Optional[str] = None) -> dict:
    """Check whether a document_id (and optional revision) exists in MongoDB."""
    p_col, m_col = get_bom_collections()
    col = p_col if p_col is not None else m_col
    if col is None:
        return {"exists": False, "message": "MongoDB not connected"}

    clean_id = (doc_id or "").strip()
    if not clean_id:
        return {"exists": False, "message": "Empty document ID"}

    import re
    reg = re.compile(f"^{re.escape(clean_id)}$", re.IGNORECASE)
    filter_dict = {"$or": [{"document_id": reg}, {"_id": reg}]}
    if rev and rev.strip():
        filter_dict["revision_no"] = re.compile(f"^{re.escape(rev.strip())}$", re.IGNORECASE)

    doc = col.find_one(filter_dict)
    if doc:
        return {
            "exists": True,
            "document_id": doc.get("document_id") or clean_id,
            "revision_no": doc.get("revision_no") or "REV_01",
            "originator_name": doc.get("originator_name") or doc.get("orginator_name") or "",
            "reviewer_name": doc.get("reviewer_name") or "",
            "manager_name": doc.get("manager_name") or "",
            "date": doc.get("date") or "",
            "message": f"Document '{clean_id}' already exists in MongoDB"
        }
    return {
        "exists": False,
        "document_id": clean_id,
        "message": f"Document '{clean_id}' does not exist in MongoDB"
    }


def calculate_next_revision(rev_str: str) -> str:
    """Calculate the next chronological revision increment from a revision string."""
    if not rev_str:
        return "REV_01"
    import re
    # Pattern: REV_01, REV_1, REV-01, REV.01, etc.
    m = re.match(r"^(REV[_\-\.\s]*)(\d+)$", rev_str, re.IGNORECASE)
    if m:
        prefix, num = m.groups()
        width = len(num)
        next_num = int(num) + 1
        return f"{prefix}{next_num:0{width}d}"
    # Pattern: Rev.5, Rev 5
    m = re.match(r"^(Rev[\.\s]*)(\d+)$", rev_str, re.IGNORECASE)
    if m:
        prefix, num = m.groups()
        return f"{prefix}{int(num) + 1}"
    # Pattern: REV_A, REV-A, Rev A
    m = re.match(r"^(REV[_\-\.\s]*)([A-Z])$", rev_str, re.IGNORECASE)
    if m:
        prefix, letter = m.groups()
        if letter.upper() < "Z":
            return f"{prefix}{chr(ord(letter.upper()) + 1)}"
    # Generic trailing number: e.g. R01, R1, 01
    m = re.match(r"^(.*?)(\d+)$", rev_str)
    if m:
        prefix, num = m.groups()
        width = len(num)
        return f"{prefix}{int(num) + 1:0{width}d}"
    return f"{rev_str}_01"


def get_mongo_document_revisions(doc_id: Optional[str] = None, query_str: Optional[str] = None) -> dict:
    """
    Query MongoDB for all revisions associated with a specific Document ID,
    as well as project-wide distinct revisions.
    Returns:
      - existing_revisions: List of revisions already in MongoDB for this doc_id
      - next_recommended: Next suggested revision increment based on DB history
      - suggestions: List of distinct revision choices matching query_str
    """
    p_col, m_col = get_bom_collections()
    cols = [c for c in [p_col, m_col] if c is not None]
    if not cols:
        return {
            "status": "warning",
            "message": "MongoDB not connected",
            "doc_id": doc_id,
            "existing_revisions": [],
            "next_recommended": "REV_01",
            "suggestions": []
        }

    import re
    clean_id = (doc_id or "").strip()
    clean_q = (query_str or "").strip().lower()

    existing_revisions = []
    seen_revs_for_doc = set()

    # 1. Fetch document-specific revisions from both collections
    if clean_id:
        reg = re.compile(f"^{re.escape(clean_id)}$", re.IGNORECASE)
        doc_filter = {"$or": [{"document_id": reg}, {"_id": reg}, {"drawing_filename": reg}]}
        for c in cols:
            try:
                for doc in c.find(doc_filter, {
                    "document_id": 1,
                    "revision_no": 1,
                    "date": 1,
                    "originator_name": 1,
                    "orginator_name": 1,
                    "reviewer_name": 1,
                    "manager_name": 1,
                    "iso_timestamp": 1
                }):
                    r_val = (doc.get("revision_no") or "").strip()
                    if r_val and r_val not in seen_revs_for_doc:
                        seen_revs_for_doc.add(r_val)
                        existing_revisions.append({
                            "revision_no": r_val,
                            "date": doc.get("date") or "",
                            "originator_name": doc.get("originator_name") or doc.get("orginator_name") or "",
                            "reviewer_name": doc.get("reviewer_name") or "",
                            "manager_name": doc.get("manager_name") or "",
                            "exists_in_db": True
                        })
            except Exception as e:
                logger.error("[MongoDB] Error reading doc revisions: %s", e)

    # Calculate next recommended revision
    if existing_revisions:
        latest_rev = existing_revisions[-1]["revision_no"]
        next_recommended = calculate_next_revision(latest_rev)
    else:
        next_recommended = "REV_01"

    # 2. Collect distinct project-wide revisions from DB
    project_distinct_revs = set()
    for c in cols:
        try:
            for r in c.distinct("revision_no"):
                if r and isinstance(r, str) and r.strip():
                    project_distinct_revs.add(r.strip())
        except Exception:
            pass

    presets = ["REV_01", "REV_02", "REV_03", "REV_04", "REV_05", "REV_00", "REV_A", "REV_B", "REV_C", "REV_D"]
    for p in presets:
        project_distinct_revs.add(p)

    project_distinct_revs.add(next_recommended)

    filtered_suggestions = []
    # Always put next_recommended first if matching or no query
    if not clean_q or clean_q in next_recommended.lower():
        filtered_suggestions.append({
            "revision_no": next_recommended,
            "type": "recommended",
            "label": f"{next_recommended} (Recommended Next Revision ✨)",
            "is_recommended": True,
            "exists_in_doc": next_recommended in seen_revs_for_doc
        })

    # Add existing revisions for this doc next
    for er in existing_revisions:
        r_no = er["revision_no"]
        if r_no != next_recommended and (not clean_q or clean_q in r_no.lower()):
            filtered_suggestions.append({
                "revision_no": r_no,
                "type": "existing_in_doc",
                "label": f"{r_no} (Already in Database for this P&ID ⚠️)",
                "date": er.get("date", ""),
                "originator_name": er.get("originator_name", ""),
                "is_recommended": False,
                "exists_in_doc": True
            })

    # Add remaining distinct revisions from project database
    for r_cand in sorted(project_distinct_revs):
        if r_cand == next_recommended or r_cand in seen_revs_for_doc:
            continue
        if not clean_q or clean_q in r_cand.lower():
            filtered_suggestions.append({
                "revision_no": r_cand,
                "type": "database_preset",
                "label": f"{r_cand} (Project Standard)",
                "is_recommended": False,
                "exists_in_doc": False
            })

    return {
        "status": "success",
        "doc_id": clean_id,
        "has_existing_revisions": len(existing_revisions) > 0,
        "existing_revisions": existing_revisions,
        "next_recommended": next_recommended,
        "suggestions": filtered_suggestions
    }


def check_revision_exists_in_mongo(doc_id: str, rev: str) -> dict:
    """Check whether a specific (doc_id, revision_no) pair exists in MongoDB."""
    p_col, m_col = get_bom_collections()
    cols = [c for c in [p_col, m_col] if c is not None]
    if not cols:
        return {"exists": False, "message": "MongoDB not connected"}

    clean_id = (doc_id or "").strip()
    clean_rev = (rev or "").strip()
    if not clean_id or not clean_rev:
        return {"exists": False, "message": "Missing doc_id or revision"}

    import re
    reg_id = re.compile(f"^{re.escape(clean_id)}$", re.IGNORECASE)
    reg_rev = re.compile(f"^{re.escape(clean_rev)}$", re.IGNORECASE)
    filter_dict = {
        "$and": [
            {"$or": [{"document_id": reg_id}, {"_id": reg_id}, {"drawing_filename": reg_id}]},
            {"revision_no": reg_rev}
        ]
    }

    for c in cols:
        doc = c.find_one(filter_dict)
        if doc:
            return {
                "exists": True,
                "document_id": clean_id,
                "revision_no": clean_rev,
                "date": doc.get("date") or "",
                "originator_name": doc.get("originator_name") or doc.get("orginator_name") or "",
                "reviewer_name": doc.get("reviewer_name") or "",
                "manager_name": doc.get("manager_name") or "",
                "message": f"Revision '{clean_rev}' already exists in MongoDB for document '{clean_id}'."
            }

    return {
        "exists": False,
        "document_id": clean_id,
        "revision_no": clean_rev,
        "message": f"Revision '{clean_rev}' is new for document '{clean_id}'."
    }


