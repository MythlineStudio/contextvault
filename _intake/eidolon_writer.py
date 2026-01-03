# ============================================================
# Eidolon Writer — Memory Boundary Adapter
# ============================================================

import sqlite3
import datetime
from pathlib import Path
from typing import List, Optional


DB_PATH = Path("naf_memory.db")


class EidolonWriter:
    """
    Transitional memory adapter.
    Today: SQLite.
    Tomorrow: full MemoryForge.
    """

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._ensure_schema()

    def _ensure_schema(self):
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()

            # Core hypotheses table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS voxa_hypotheses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT,
                    query TEXT,
                    hypothesis TEXT,
                    confidence REAL,
                    domains TEXT,
                    created_at TEXT
                )
            """)

            # Backward-compat: add domains column if upgrading older DB
            cur.execute("""
                PRAGMA table_info(voxa_hypotheses)
            """)
            cols = {row[1] for row in cur.fetchall()}
            if "domains" not in cols:
                cur.execute("""
                    ALTER TABLE voxa_hypotheses
                    ADD COLUMN domains TEXT
                """)

            conn.commit()

    def write_voxa_hypothesis(
        self,
        *,
        run_id: str,
        query: str,
        hypothesis: str,
        confidence: float,
        domains: Optional[List[str]] = None
    ):
        domain_blob = ",".join(domains) if domains else None

        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO voxa_hypotheses
                (run_id, query, hypothesis, confidence, domains, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    query,
                    hypothesis,
                    confidence,
                    domain_blob,
                    datetime.datetime.utcnow().isoformat() + "Z",
                )
            )
            conn.commit()
