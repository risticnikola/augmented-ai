import pytest
from unittest.mock import patch, MagicMock
from tools.communication import send_email_smtp


def test_send_email_returns_success(mocker):
    mock_smtp = MagicMock()
    mocker.patch("tools.communication.smtplib.SMTP", return_value=mock_smtp)
    mock_smtp.__enter__ = MagicMock(return_value=mock_smtp)
    mock_smtp.__exit__ = MagicMock(return_value=False)

    result = send_email_smtp(
        to_email="prospect@acme.de",
        subject="Quick question about your SEO",
        body="Hi Max, I noticed...",
    )
    assert result["success"] is True
    assert result["to_email"] == "prospect@acme.de"


def test_send_email_logs_failure(mocker):
    mocker.patch(
        "tools.communication.smtplib.SMTP",
        side_effect=Exception("Connection refused"),
    )
    result = send_email_smtp(
        to_email="prospect@acme.de",
        subject="Test",
        body="Test body",
    )
    assert result["success"] is False
    assert "Connection refused" in result["error"]
