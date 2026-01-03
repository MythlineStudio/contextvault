import uuid
import json
import hashlib
from pathlib import Path
from typing import Optional, List, Dict

from .models import Record
from .db.connect import connect
from .db.migrate import run_migrations
from .utils.time import utcnow_iso
from .utils.jsoncanon import dumps as json_dumps


class Store:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)

        migrations_dir = Path(__file__).parent / "db" / "migrations"
        run_migrations(self.db_path, migrations_dir)

        with connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS records (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    text TEXT,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    tags_json TEXT NOT NULL DEFAULT '[]',
                    source TEXT,
                    external_ref TEXT,
                    checksum TEXT
                )
                """
            )
            conn.commit()

    def put(
        self,
        *,
        text: str,
        metadata: Optional[Dict] = None,
        tags: Optional[List[str]] = None,
        source: Optional[str] = None,
        external_ref: Optional[str] = None,
        record_id: Optional[str] = None,
    ) -> str:
        rid = record_id or str(uuid.uuid4())
        created_at = utcnow_iso()

        metadata_json = json_dumps(metadata or {})
        tags_json = json_dumps(tags or [])

        checksum_src = f"{text}|{metadata_json}|{tags_json}|{source}|{external_ref}"
        checksum = hashlib.sha256(checksum_src.encode("utf-8")).hexdigest()

        with connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO records (
                    id,
                    created_at,
                    text,
                    metadata_json,
                    tags_json,
                    source,
                    external_ref,
                    checksum
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    text=excluded.text,
                    metadata_json=excluded.metadata_json,
                    tags_json=excluded.tags_json,
                    source=excluded.source,
                    external_ref=excluded.external_ref,
                    checksum=excluded.checksum
                """,
                (
                    rid,
                    created_at,
                    text,
                    metadata_json,
                    tags_json,
                    source,
                    external_ref,
                    checksum,
                ),
            )
            conn.commit()

        return rid

    def get(self, record_id: str) -> Optional[Record]:
        with connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM records WHERE id = ?", (record_id,))
            row = cur.fetchone()

        if not row:
            return None

        return Record(
            id=row["id"],
            created_at=row["created_at"],
            text=row["text"],
            metadata=json.loads(row["metadata_json"]),
            tags=json.loads(row["tags_json"]),
            source=row["source"],
            external_ref=row["external_ref"],
        )

    def search(
        self,
        *,
        text: Optional[str] = None,
        tags: Optional[List[str]] = None,
        source: Optional[str] = None,
        since: Optional[str] = None,
        until: Optional[str] = None,
        limit: int = 50,
    ) -> List[Record]:
        clauses = []
        params = []

        if text:
            clauses.append("(text LIKE ? OR metadata_json LIKE ?)")
            like = f"%{text}%"
            params.extend([like, like])

        if source:
            clauses.append("source = ?")
            params.append(source)

        if since:
            clauses.append("created_at >= ?")
            params.append(since)

        if until:
            clauses.append("created_at <= ?")
            params.append(until)

        where = "WHERE " + " AND ".join(clauses) if clauses else ""
        sql = f"""
            SELECT * FROM records
            {where}
            ORDER BY created_at DESC
            LIMIT ?
        """
        params.append(limit)

        with connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(sql, params)
            rows = cur.fetchall()

        records = [
            Record(
                id=r["id"],
                created_at=r["created_at"],
                text=r["text"],
                metadata=json.loads(r["metadata_json"]),
                tags=json.loads(r["tags_json"]),
                source=r["source"],
                external_ref=r["external_ref"],
            )
            for r in rows
        ]

        if tags:
            tagset = set(tags)
            records = [r for r in records if tagset.issubset(set(r.tags))]

        return records

    def export_json(self) -> List[Dict]:
        with connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM records ORDER BY created_at ASC")
            rows = cur.fetchall()

        return [
            {
                "id": r["id"],
                "created_at": r["created_at"],
                "text": r["text"],
                "metadata": json.loads(r["metadata_json"]),
                "tags": json.loads(r["tags_json"]),
                "source": r["source"],
                "external_ref": r["external_ref"],
            }
            for r in rows
        ]

    def import_json(self, records: List[Dict]) -> int:
        count = 0
        for r in records:
            self.put(
                text=r.get("text"),
                metadata=r.get("metadata"),
                tags=r.get("tags"),
                source=r.get("source"),
                external_ref=r.get("external_ref"),
                record_id=r.get("id"),
            )
            count += 1
        return count
