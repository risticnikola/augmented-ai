import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock


@pytest.fixture
def client():
    from app import app
    return TestClient(app)


def test_health_endpoint(client):
    with patch("app.SQLiteStorage") as mock_storage:
        mock_storage.return_value.read.return_value = []
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_endpoint_no_api_key(client, monkeypatch):
    monkeypatch.setattr("app.settings.deepseek_api_key", MagicMock(get_secret_value=lambda: ""))
    with patch("app.SQLiteStorage") as mock_storage:
        mock_storage.return_value.read.return_value = []
        response = client.get("/health")
    assert response.status_code == 503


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


def test_send_email_endpoint_smtp_failure(client):
    with patch("app.send_email_smtp", return_value={"success": False, "error": "Connection refused"}):
        response = client.post("/send-email", json={
            "to_email": "prospect@acme.de",
            "subject": "Quick question",
            "body": "Hi",
        })
    assert response.status_code == 502
    assert "Connection refused" in response.json()["detail"]["error"]


def test_run_agent_returns_job_id(client):
    """POST /run-agent should return 202 with job_id immediately."""
    with patch("app.threading.Thread") as mock_thread:
        mock_thread.return_value.start = MagicMock()
        with patch("app._jobs.create"):
            response = client.post("/run-agent", json={
                "prompt": "Find SaaS companies in Germany",
                "send_emails": False,
            })
    assert response.status_code == 202
    body = response.json()
    assert "job_id" in body
    assert body["status"] == "running"


def test_run_agent_blank_prompt_rejected(client):
    response = client.post("/run-agent", json={"prompt": "   "})
    assert response.status_code == 422


def test_get_job_not_found(client):
    with patch("app._jobs.get", return_value=None):
        response = client.get("/jobs/nonexistent-id")
    assert response.status_code == 404


def test_get_job_found(client):
    fake_job = {
        "job_id": "abc", "status": "done", "prompt": "test",
        "result": "Done!", "error": None,
        "created_at": "2026-01-01T00:00:00+00:00", "finished_at": "2026-01-01T00:01:00+00:00",
    }
    with patch("app._jobs.get", return_value=fake_job):
        response = client.get("/jobs/abc")
    assert response.status_code == 200
    assert response.json()["status"] == "done"


def test_list_jobs(client):
    with patch("app._jobs.list_recent", return_value=[]):
        response = client.get("/jobs")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
