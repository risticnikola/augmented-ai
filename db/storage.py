import json
import os
from typing import Any, Dict, List
from pathlib import Path


class JSONStorage:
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
            return json.load(f)

    def write(self, collection: str, data: List[Dict[str, Any]]) -> None:
        with open(self._path(collection), "w") as f:
            json.dump(data, f, indent=2, default=str)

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
