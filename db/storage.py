import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class SQLiteStorage:
    """
    SQLite-backed storage with WAL mode for concurrent reads.
    Same interface as the old JSONStorage so callers need no changes.
    """

    def __init__(self, db_path: str = "db/bdr.sqlite"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS records (
                    collection TEXT NOT NULL,
                    id         TEXT NOT NULL,
                    data       TEXT NOT NULL,
                    PRIMARY KEY (collection, id)
                )
            """)

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    @staticmethod
    def _dumps(obj: Any) -> str:
        def default(o: Any) -> Any:
            if isinstance(o, datetime):
                return o.isoformat()
            if isinstance(o, uuid.UUID):
                return str(o)
            raise TypeError(f"Not serializable: {type(o).__name__}")
        return json.dumps(obj, default=default)

    def read(self, collection: str) -> List[Dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT data FROM records WHERE collection = ? ORDER BY rowid",
                (collection,),
            ).fetchall()
        return [json.loads(r[0]) for r in rows]

    def write(self, collection: str, data: List[Dict[str, Any]]) -> None:
        """Replace all records in a collection atomically."""
        with self._conn() as conn:
            conn.execute("DELETE FROM records WHERE collection = ?", (collection,))
            for item in data:
                item_id = str(item.get("id", uuid.uuid4()))
                conn.execute(
                    "INSERT INTO records (collection, id, data) VALUES (?, ?, ?)",
                    (collection, item_id, self._dumps(item)),
                )

    def append(self, collection: str, item: Dict[str, Any]) -> None:
        item_id = str(item.get("id", uuid.uuid4()))
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO records (collection, id, data) VALUES (?, ?, ?)",
                (collection, item_id, self._dumps(item)),
            )

    def update_by_id(
        self, collection: str, item_id: str, updates: Dict[str, Any]
    ) -> None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT data FROM records WHERE collection = ? AND id = ?",
                (collection, item_id),
            ).fetchone()
            if not row:
                raise KeyError(f"Item with id '{item_id}' not found in '{collection}'")
            data = json.loads(row[0])
            data.update(updates)
            conn.execute(
                "UPDATE records SET data = ? WHERE collection = ? AND id = ?",
                (self._dumps(data), collection, item_id),
            )

    def find_first(
        self, collection: str, field: str, value: str
    ) -> Optional[Dict[str, Any]]:
        """Return first record where data[field] contains value (case-insensitive)."""
        value_lower = value.lower()
        for record in self.read(collection):
            if value_lower in str(record.get(field, "")).lower():
                return record
        return None
