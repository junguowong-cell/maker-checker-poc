"""All SQL and transaction handling lives here."""
from contextlib import contextmanager
from db import connection


@contextmanager
def transaction():
    with connection() as conn:
        cursor = conn.cursor(dictionary=True)
        try:
            yield cursor
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()


def list_applications(cursor):
    cursor.execute("SELECT id, application_number, application_name, status, created_date FROM applications ORDER BY created_date DESC, id DESC")
    return cursor.fetchall()


def get_application(cursor, application_id, lock=False):
    if lock:
        cursor.execute("SELECT * FROM applications WHERE id = %s FOR UPDATE", (application_id,))
    else:
        cursor.execute("SELECT * FROM applications WHERE id = %s", (application_id,))
    return cursor.fetchone()


def create_application(cursor, number, data, status, role):
    cursor.execute(
        """INSERT INTO applications
           (application_number, application_name, applicant_name, description,
            status, created_by, updated_by, submitted_date)
           VALUES (%s, %s, %s, %s, %s, %s, %s,
                   CASE WHEN %s = 'PENDING_CHECKER' THEN UTC_TIMESTAMP(6) ELSE NULL END)""",
        (number, data["application_name"], data["applicant_name"],
         data["description"], status, role, role, status),
    )
    return get_application(cursor, cursor.lastrowid)


def update_draft(cursor, application_id, data, status, role):
    cursor.execute(
        """UPDATE applications
           SET application_name = %s, applicant_name = %s, description = %s,
               status = %s, updated_by = %s, updated_date = UTC_TIMESTAMP(6),
               submitted_date = CASE WHEN %s = 'PENDING_CHECKER'
                                     THEN UTC_TIMESTAMP(6) ELSE NULL END
           WHERE id = %s AND status = 'DRAFT'""",
        (data["application_name"], data["applicant_name"], data["description"],
         status, role, status, application_id),
    )
    return get_application(cursor, application_id)


def approve_application(cursor, application_id, role):
    cursor.execute(
        """UPDATE applications
           SET status = 'CLOSED', approved_by = %s, approved_date = UTC_TIMESTAMP(6),
               updated_by = %s, updated_date = UTC_TIMESTAMP(6)
           WHERE id = %s AND status = 'PENDING_CHECKER'""",
        (role, role, application_id),
    )
    return get_application(cursor, application_id)
