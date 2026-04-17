import pytest
from unittest.mock import MagicMock, patch


def test_generate_outreach_email_returns_dict():
    with patch("tools.outreach._client") as mock_client:
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Subject: Test\n\nHi, this is a test email.")]
        mock_client.messages.create.return_value = mock_response

        from tools.outreach import generate_outreach_email
        result = generate_outreach_email(
            company_name="Acme GmbH",
            website="https://acme.de",
            industry="SaaS",
            contact_name="Max",
            seo_weaknesses=["Missing meta descriptions", "Slow page speed"],
        )
        assert "subject" in result
        assert "body" in result
        assert isinstance(result["subject"], str)
        assert isinstance(result["body"], str)


def test_generate_outreach_email_parses_subject_and_body():
    with patch("tools.outreach._client") as mock_client:
        mock_response = MagicMock()
        mock_response.content = [MagicMock(
            text="Subject: Quick question about Acme GmbH's SEO\n\nHi Max,\n\nI noticed some issues."
        )]
        mock_client.messages.create.return_value = mock_response

        from tools.outreach import generate_outreach_email
        result = generate_outreach_email(
            company_name="Acme GmbH",
            website="https://acme.de",
            industry="SaaS",
            contact_name="Max",
            seo_weaknesses=["Missing meta descriptions"],
        )
        assert result["subject"] == "Quick question about Acme GmbH's SEO"
        assert "Hi Max" in result["body"]


def test_generate_outreach_email_empty_weaknesses():
    with patch("tools.outreach._client") as mock_client:
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Subject: Improving your SEO\n\nHi there, I noticed some issues.")]
        mock_client.messages.create.return_value = mock_response

        from tools.outreach import generate_outreach_email
        result = generate_outreach_email(
            company_name="Acme GmbH",
            website="https://acme.de",
            industry="SaaS",
            seo_weaknesses=[],
        )
        assert result["subject"] != ""
        assert result["body"] != ""


def test_generate_outreach_email_empty_response_content():
    with patch("tools.outreach._client") as mock_client:
        mock_response = MagicMock()
        mock_response.content = []
        mock_client.messages.create.return_value = mock_response

        from tools.outreach import generate_outreach_email
        result = generate_outreach_email(
            company_name="Acme GmbH",
            website="https://acme.de",
            industry="SaaS",
        )
        assert result["subject"] == ""
        assert result["body"] == ""
        assert "error" in result
