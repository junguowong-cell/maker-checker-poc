"""Workflow rules and validation, independent of HTTP."""
from uuid import uuid4
import repository

FIELDS = {"application_name": 150, "applicant_name": 150, "description": 4000}
ROLES = {"MAKER", "CHECKER"}
DRAFT = "DRAFT"
PENDING = "PENDING_CHECKER"
CLOSED = "CLOSED"


class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def require_role(role, expected=None):
    if role not in ROLES:
        raise ApiError("Provide X-User-Role: MAKER or CHECKER.", 403)
    if expected and role != expected:
        raise ApiError(f"This operation requires the {expected} role.", 403)


def validate(data, mandatory=False):
    if not isinstance(data, dict):
        raise ApiError("Expected a JSON object.")
    result = {}
    for key, limit in FIELDS.items():
        value = data.get(key, "")
        label = key.replace("_", " ").capitalize()
        if not isinstance(value, str):
            raise ApiError(f"{label} must be text.")
        value = value.strip()
        if len(value) > limit:
            raise ApiError(f"{label} must be at most {limit} characters.")
        if mandatory and not value:
            raise ApiError(f"{label} is required.")
        result[key] = value
    return result


def load(cursor, application_id, lock=False):
    item = repository.get_application(cursor, application_id, lock=lock)
    if item is None:
        raise ApiError("Application not found.", 404)
    return item


def require_state(item, state):
    if item["status"] != state:
        raise ApiError(f"Application must be in {state} state.", 409)


def list_all(role):
    require_role(role)
    with repository.transaction() as cursor:
        return repository.list_applications(cursor)


def get_one(role, application_id):
    require_role(role)
    with repository.transaction() as cursor:
        item = load(cursor, application_id)
        if role == "CHECKER" and item["status"] == DRAFT:
            raise ApiError("Checkers cannot open drafts.", 403)
        return item


def create(role, data):
    require_role(role, "MAKER")
    if not isinstance(data, dict):
        raise ApiError("Expected a JSON object.")
    status = data.get("status", DRAFT)
    if status not in (DRAFT, PENDING):
        raise ApiError("New applications must be DRAFT or PENDING_CHECKER.")
    fields = validate(data, mandatory=status == PENDING)
    with repository.transaction() as cursor:
        return repository.create_application(cursor, "APP-" + uuid4().hex.upper(),
                                             fields, status, role)


def edit(role, application_id, data):
    require_role(role, "MAKER")
    fields = validate(data)
    with repository.transaction() as cursor:
        require_state(load(cursor, application_id, lock=True), DRAFT)
        return repository.update_draft(cursor, application_id, fields, DRAFT, role)


def submit(role, application_id, data=None):
    require_role(role, "MAKER")
    with repository.transaction() as cursor:
        current = load(cursor, application_id, lock=True)
        require_state(current, DRAFT)
        # Optional full form body lets edit + submit happen in a single transaction.
        fields = validate(current if data is None else data, mandatory=True)
        return repository.update_draft(cursor, application_id, fields, PENDING, role)


def approve(role, application_id):
    require_role(role, "CHECKER")
    with repository.transaction() as cursor:
        require_state(load(cursor, application_id, lock=True), PENDING)
        return repository.approve_application(cursor, application_id, role)


def reject(role, application_id):
    require_role(role, "CHECKER")
    with repository.transaction() as cursor:
        item = load(cursor, application_id)
        require_state(item, PENDING)
        # Intentionally read-only: no update, no audit write, no state transition.
        return {"message": "Reject is not implemented. No changes were made.",
                "application": item}
