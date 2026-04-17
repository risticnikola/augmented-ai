import json
import os
import uuid
from datetime import datetime
from typing import Any, Dict, List
from pathlib import Path


def _json_default(obj: Any) -> Any:
    """Serialize objects to JSON that aren't natively serializable."""
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, uuid.UUID):
        return str(obj)
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


class JSONStorage:
    """
    File-based JSON storage for development and testing.
    Single-threaded use only — read-modify-write operations are not atomic.
    Replace with a proper database backend for concurrent production use.
    """
    def __init__(self, base_path: str = "db/data"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _path(self, collection: str) -> Path:
        return self.base_path / f"{collection}.json"

    def read(self, collection: str) -> List[Dict[str, Any]]:
        path = self._path(collection)
        if not path.exists():
            return []
        with open(path, "r") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Corrupted storage file '{path}': {exc}") from exc
        if not isinstance(data, list):
            raise TypeError(f"Storage file '{path}' must contain a JSON array, got {type(data).__name__}")
        return data

    def write(self, collection: str, data: List[Dict[str, Any]]) -> None:
        with open(self._path(collection), "w") as f:
            json.dump(data, f, indent=2, default=_json_default)

    def append(self, collection: str, item: Dict[str, Any]) -> None:
        data = self.read(collection)
        data.append(item)
        self.write(collection, data)

    def update_by_id(
        self, collection: str, item_id: str, updates: Dict[str, Any]
    ) -> None:
        data = self.read(collection)
        for i, item in enumerate(data):
            if item.get("id") == item_id:
                data[i] = {**item, **updates}
                self.write(collection, data)
                return
        raise KeyError(f"Item with id '{item_id}' not found in '{collection}'")
