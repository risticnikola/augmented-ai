import pytest
from unittest.mock import MagicMock
from tools.crm import save_lead, update_lead_status, get_leads
from schemas.lead import LeadStatus


@pytest.fixture
def mock_storage(mocker):
    storage = MagicMock()
    storage.read.return_value = []
    storage.find_first.return_value = None
    mocker.patch("tools.crm._storage", storage)
    return storage


def test_save_lead_returns_id(mock_storage):
    mock_storage.find_first.return_value = None
    result = save_lead(
        company_name="Acme GmbH",
        email="ceo@acme.de",
        notes="Found via LinkedIn",
    )
    assert "id" in result
    assert result["status"] == "new"
    mock_storage.append.assert_called_once()


def test_save_lead_deduplicates_same_domain(mock_storage):
    existing = {"id": "existing-1", "company_name": "Acme", "email": "info@acme.de", "status": "new"}
    mock_storage.find_first.return_value = existing
    result = save_lead(company_name="Acme GmbH", email="ceo@acme.de")
    assert result["_duplicate"] is True
    assert result["id"] == "existing-1"
    mock_storage.append.assert_not_called()


def test_get_leads_returns_list(mock_storage):
    mock_storage.read.return_value = [
        {"id": "1", "company_name": "Acme", "email": "a@acme.de", "status": "new"}
    ]
    leads = get_leads()
    assert len(leads) == 1
    assert leads[0]["company_name"] == "Acme"


def test_get_leads_filtered_by_status(mock_storage):
    mock_storage.read.return_value = [
        {"id": "1", "status": "new"},
        {"id": "2", "status": "contacted"},
    ]
    leads = get_leads(status="new")
    assert len(leads) == 1
    assert leads[0]["id"] == "1"


def test_update_lead_status(mock_storage):
    mock_storage.read.return_value = [{"id": "abc", "status": "new"}]
    result = update_lead_status(lead_id="abc", new_status="contacted")
    assert result["success"] is True
    mock_storage.update_by_id.assert_called_once()


def test_update_lead_status_invalid_status(mock_storage):
    result = update_lead_status(lead_id="abc", new_status="unicorn")
    assert result["success"] is False
    assert "Invalid status" in result["error"]


def test_update_lead_status_missing_lead(mock_storage):
    mock_storage.update_by_id.side_effect = KeyError("Item with id 'xyz' not found in 'leads'")
    result = update_lead_status(lead_id="xyz", new_status="contacted")
    assert result["success"] is False
    assert "xyz" in result["error"]


def test_registry_has_all_tools():
    from tools.registry import TOOLS, TOOL_SCHEMAS
    expected = {
        "find_companies", "search_web", "scrape_company_data", "analyze_website",
        "generate_outreach_email", "send_email_smtp",
        "save_lead", "update_lead_status", "get_leads",
    }
    assert set(TOOLS.keys()) == expected
    assert len(TOOL_SCHEMAS) == len(expected)


def test_registry_schemas_valid_structure():
    from tools.registry import TOOL_SCHEMAS
    for schema in TOOL_SCHEMAS:
        assert schema["type"] == "function"
        fn = schema["function"]
        assert "name" in fn
        assert "description" in fn
        assert "parameters" in fn
        assert fn["parameters"]["type"] == "object"
