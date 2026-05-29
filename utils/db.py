"""
Database Utilities
Centralized SQLite connection management and schema initialization.
"""

import os
import sqlite3
import logging
from contextlib import contextmanager

logger = logging.getLogger(__name__)

# ── Database path (configurable via environment variable) ──
DB_PATH = os.getenv("DATABASE_PATH", "recruitment.db")


@contextmanager
def get_db():
    """
    Context manager for database connections.
    Automatically commits on success and rolls back on error.
    Always closes the connection.

    Usage:
        with get_db() as (conn, cursor):
            cursor.execute("SELECT ...")
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # enable column-name access
    conn.execute("PRAGMA journal_mode=WAL") # better concurrency on Render
    conn.execute("PRAGMA foreign_keys=ON")
    cursor = conn.cursor()
    try:
        yield conn, cursor
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"[DB] Transaction rolled back due to error: {e}")
        raise
    finally:
        conn.close()


def init_db():
    """
    Create all required database tables if they don't exist.
    Safe to call multiple times (idempotent).
    Also adds missing columns to existing tables (migration).
    """
    logger.info(f"[DB] Initializing database at: {os.path.abspath(DB_PATH)}")

    with get_db() as (conn, cursor):
        # ── Candidates table ──
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            name              TEXT NOT NULL,
            email             TEXT NOT NULL,
            phone             TEXT,
            gender            TEXT,
            department        TEXT,
            post              TEXT,
            resume_path       TEXT,
            semantic_score    REAL,
            research_score    REAL,
            teaching_score    REAL,
            interview_score   REAL,
            psychometric_score REAL,
            final_score       REAL,
            overall_summary   TEXT,
            shortlist         TEXT DEFAULT 'Pending',
            status            TEXT DEFAULT 'Pending',
            created_at        TEXT,
            updated_at        TEXT,
            tech_time         INTEGER DEFAULT 0,
            psycho_time       INTEGER DEFAULT 0
        )
        """)

        # ── Questions table ──
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            department     TEXT,
            subject        TEXT,
            question       TEXT NOT NULL,
            option1        TEXT,
            option2        TEXT,
            option3        TEXT,
            option4        TEXT,
            correct_option INTEGER,
            type           TEXT DEFAULT 'technical'
        )
        """)

        # ── Analytics history table ──
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS analytics_history (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            date     TEXT UNIQUE,
            attended INTEGER DEFAULT 0,
            selected INTEGER DEFAULT 0,
            rejected INTEGER DEFAULT 0
        )
        """)

        # ── Migration: add missing columns to candidates if upgrading ──
        existing = {row[1] for row in cursor.execute("PRAGMA table_info(candidates)")}
        migrations = {
            "tech_time": "ALTER TABLE candidates ADD COLUMN tech_time INTEGER DEFAULT 0",
            "psycho_time": "ALTER TABLE candidates ADD COLUMN psycho_time INTEGER DEFAULT 0",
            "research_score": "ALTER TABLE candidates ADD COLUMN research_score REAL",
            "teaching_score": "ALTER TABLE candidates ADD COLUMN teaching_score REAL",
        }
        for col, sql in migrations.items():
            if col not in existing:
                try:
                    cursor.execute(sql)
                    logger.info(f"[DB] Migration: added column '{col}'")
                except Exception as e:
                    logger.warning(f"[DB] Migration warning for '{col}': {e}")

        # ── Migration: add 'type' column to questions if missing ──
        q_existing = {row[1] for row in cursor.execute("PRAGMA table_info(questions)")}
        if "type" not in q_existing:
            try:
                cursor.execute("ALTER TABLE questions ADD COLUMN type TEXT DEFAULT 'technical'")
                logger.info("[DB] Migration: added 'type' column to questions")
            except Exception as e:
                logger.warning(f"[DB] Migration warning for questions.type: {e}")

    logger.info("[DB] Initialization complete.")
