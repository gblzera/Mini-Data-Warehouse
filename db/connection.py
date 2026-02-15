"""Database connection manager."""

import os
from sqlalchemy import create_engine
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://dw_user:dw_pass@localhost:5432/mini_dw"
)


def get_engine():
    """Create and return a SQLAlchemy engine."""
    return create_engine(DATABASE_URL, pool_pre_ping=True)
