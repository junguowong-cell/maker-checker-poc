"""SQLAlchemy Core engine; MySQL Connector/Python provides the DBAPI driver."""
import os
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

engine = create_engine(
    URL.create(
        "mysql+mysqlconnector",
        username=os.getenv("DB_USER", "maker_checker"),
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME", "maker_checker"),
    ),
    connect_args={"connection_timeout": 5, "time_zone": "+00:00"},
    pool_pre_ping=True,
)
