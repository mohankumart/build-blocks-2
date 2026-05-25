"""
Database connection and utilities for PostgreSQL.
"""

import psycopg2
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
from typing import Optional
import os

# Database configuration
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5434"),
    "database": os.getenv("DB_NAME", "buildblocks"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
}


@contextmanager
def get_db_connection():
    """
    Context manager for database connections.
    Automatically handles connection closing.
    """
    conn = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        yield conn
        conn.commit()
    except Exception as e:
        if conn:
            conn.rollback()
        raise e
    finally:
        if conn:
            conn.close()


def execute_query(query: str, params: Optional[tuple] = None, fetch: bool = False):
    """
    Execute a SQL query with parameters.

    Args:
        query: SQL query string
        params: Query parameters (tuple)
        fetch: If True, return fetched results

    Returns:
        Query results if fetch=True, None otherwise
    """
    with get_db_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, params)
            if fetch:
                return cursor.fetchall()
            return None


def initialize_database():
    """
    Initialize the database schema.
    Creates the url_analysis_jobs table if it doesn't exist.
    """
    create_table_query = """
    CREATE TABLE IF NOT EXISTS url_analysis_jobs (
        id UUID PRIMARY KEY,
        url TEXT NOT NULL,
        url_analysis_id TEXT NOT NULL,
        status VARCHAR(50) NOT NULL,
        screenshot_url TEXT,
        s3_key TEXT,
        s3_bucket TEXT,
        error_message TEXT,
        created_at TIMESTAMP NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
        completed_at TIMESTAMP
    );

    CREATE INDEX IF NOT EXISTS idx_url_analysis_jobs_status ON url_analysis_jobs(status);
    CREATE INDEX IF NOT EXISTS idx_url_analysis_jobs_url_analysis_id ON url_analysis_jobs(url_analysis_id);
    CREATE INDEX IF NOT EXISTS idx_url_analysis_jobs_created_at ON url_analysis_jobs(created_at DESC);
    """

    migrate_query = """
    ALTER TABLE url_analysis_jobs ADD COLUMN IF NOT EXISTS s3_key TEXT;
    ALTER TABLE url_analysis_jobs ADD COLUMN IF NOT EXISTS s3_bucket TEXT;
    """

    execute_query(create_table_query)
    execute_query(migrate_query)
    print("✅ Database schema initialized successfully")
