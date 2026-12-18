"""Connections are opened per repository operation, never shared across requests."""
import os
from contextlib import contextmanager


@contextmanager
def connection():
    import mysql.connector

    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "maker_checker"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "maker_checker"),
        autocommit=False,
        connection_timeout=5,
        time_zone="+00:00",
    )
    try:
        yield conn
    finally:
        conn.close()
