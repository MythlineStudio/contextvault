from pathlib import Path
from .connect import connect
import sqlite3


def run_migrations(db_path: Path, migrations_dir: Path):
    with connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS schema_version (
                version INTEGER PRIMARY KEY
            )
        """)
        cur.execute("SELECT MAX(version) FROM schema_version")
        row = cur.fetchone()
        current = row[0] if row and row[0] is not None else 0

        migrations = sorted(migrations_dir.glob("*.sql"))
        for m in migrations:
            version = int(m.stem.split("_")[0])
            if version <= current:
                continue

            try:
                cur.executescript(m.read_text())
                cur.execute(
                    "INSERT INTO schema_version (version) VALUES (?)",
                    (version,)
                )
                conn.commit()
            except sqlite3.OperationalError as e:
                # Skip optional features (e.g. FTS5) cleanly
                conn.rollback()
                continue
