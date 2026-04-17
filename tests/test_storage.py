import pytest
import os
import json
import tempfile
from db.storage import JSONStorage


@pytest.fixture
def storage(tmp_path):
    return JSONStorage(base_path=str(tmp_path))


def test_write_and_read_collection(storage):
    storage.write("leads", [{"id": "1", "company_name": "Acme"}])
    data = storage.read("leads")
    assert len(data) == 1
    assert data[0]["company_name"] == "Acme"


def test_read_missing_collection_returns_empty(storage):
    data = storage.read("nonexistent")
    assert data == []


def test_append_item(storage):
    storage.append("leads", {"id": "1", "name": "First"})
    storage.append("leads", {"id": "2", "name": "Second"})
    data = storage.read("leads")
    assert len(data) == 2


def test_update_item_by_id(storage):
    storage.append("leads", {"id": "abc", "status": "new"})
    storage.update_by_id("leads", "abc", {"status": "contacted"})
    data = storage.read("leads")
    assert data[0]["status"] == "contacted"


def test_update_nonexistent_id_raises(storage):
    with pytest.raises(KeyError):
        storage.update_by_id("leads", "missing", {"status": "contacted"})


def test_write_overwrites_existing(storage):
    storage.write("leads", [{"id": "1", "name": "First"}])
    storage.write("leads", [{"id": "2", "name": "Second"}])
    data = storage.read("leads")
    assert len(data) == 1
    assert data[0]["id"] == "2"


def test_update_preserves_unmodified_fields(storage):
    storage.append("leads", {"id": "abc", "status": "new", "company": "Acme"})
    storage.update_by_id("leads", "abc", {"status": "contacted"})
    data = storage.read("leads")
    assert data[0]["company"] == "Acme"
    assert data[0]["id"] == "abc"
