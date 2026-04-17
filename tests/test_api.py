import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch


@pytest.fixture
def client():
    from app import app
    return TestClient(app)


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_get_leads_endpoint(client):
    with patch("app.get_leads", return_value=[{"id": "1", "company_name": "Acme"}]):
        response = client.get("/leads")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_leads_with_status_filter(client):
    with patch("app.get_leads", return_value=[]) as mock_get:
        response = client.get("/leads?status=new")
    assert response.status_code == 200
    assert response.json() == []
    mock_get.assert_called_once_with(status="new")


def test_send_email_endpoint(client):
    with patch("app.send_email_smtp", return_value={"success": True, "to_email": "a@b.com"}):
        response = client.post("/send-email", json={
            "to_email": "prospect@acme.de",
            "subject": "Quick question",
            "body": "Hi, I noticed some issues with your site.",
        })
    assert response.status_code == 200
    assert response.json()["success"] is True


def test_run_agent_endpoint(client):
    with patch("app.run_agent", return_value="Found 3 companies and saved 3 leads."):
        response = client.post("/run-agent", json={
            "prompt": "Find SaaS companies in Germany",
            "send_emails": False,
        })
    assert response.status_code == 200
    assert "result" in response.json()


def test_send_email_endpoint_smtp_failure(client):
    with patch("app.send_email_smtp", return_value={"success": False, "error": "Connection refused"}):
        response = client.post("/send-email", json={
            "to_email": "prospect@acme.de",
            "subject": "Quick question",
            "body": "Hi",
        })
    assert response.status_code == 502
    assert "Connection refused" in response.json()["detail"]["error"]
