"""Parameterized SQL via SQLAlchemy Core, with transaction-scoped connections."""
from contextlib import contextmanager
from sqlalchemy import text
from db import engine


@contextmanager
def transaction():
    # Commits on success, rolls back on exceptions, returns connection to pool.
    with engine.begin() as conn:
        yield conn


def list_applications(conn):
    result = conn.execute(text(
        "SELECT id, application_number, application_name, status, created_date "
        "FROM applications ORDER BY created_date DESC, id DESC"
    ))
    return [dict(row) for row in result.mappings()]


def get_application(conn, application_id, lock=False):
    statement = (
        "SELECT * FROM applications WHERE id = :id FOR UPDATE"
        if lock else "SELECT * FROM applications WHERE id = :id"
    )
    row = conn.execute(text(statement), {"id": application_id}).mappings().first()
    return dict(row) if row is not None else None


def create_application(conn, number, data, status, role):
    result = conn.execute(text(
        """INSERT INTO applications
           (application_number, application_name, applicant_name, description,
            status, created_by, updated_by, submitted_date)
           VALUES (:number, :application_name, :applicant_name, :description,
                   :status, :role, :role,
                   CASE WHEN :status = 'PENDING_CHECKER' THEN UTC_TIMESTAMP(6) ELSE NULL END)"""
    ), {**data, "number": number, "status": status, "role": role})
    return get_application(conn, result.lastrowid)


def update_draft(conn, application_id, data, status, role):
    conn.execute(text(
        """UPDATE applications
           SET application_name = :application_name, applicant_name = :applicant_name,
               description = :description, status = :status, updated_by = :role,
               updated_date = UTC_TIMESTAMP(6),
               submitted_date = CASE WHEN :status = 'PENDING_CHECKER'
                                     THEN UTC_TIMESTAMP(6) ELSE NULL END
           WHERE id = :id AND status = 'DRAFT'"""
    ), {**data, "id": application_id, "status": status, "role": role})
    return get_application(conn, application_id)


def approve_application(conn, application_id, role):
    conn.execute(text(
        """UPDATE applications
           SET status = 'CLOSED', approved_by = :role, approved_date = UTC_TIMESTAMP(6),
               updated_by = :role, updated_date = UTC_TIMESTAMP(6)
           WHERE id = :id AND status = 'PENDING_CHECKER'"""
    ), {"id": application_id, "role": role})
    return get_application(conn, application_id)
