from unittest.mock import MagicMock, patch


def _make_response(text: str) -> MagicMock:
    """Build a mock OpenAI chat completion response."""
    mock_response = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message.content = text
    mock_response.choices = [mock_choice]
    return mock_response


def test_generate_outreach_email_returns_dict():
    with patch("tools.outreach._client") as mock_client:
        mock_client.chat.completions.create.return_value = _make_response(
            "Subject: Test\n\nHi, this is a test email."
        )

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
        mock_client.chat.completions.create.return_value = _make_response(
            "Subject: Quick question about Acme GmbH's SEO\n\nHi Max,\n\nI noticed some issues."
        )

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
        mock_client.chat.completions.create.return_value = _make_response(
            "Subject: Improving your SEO\n\nHi there, I noticed some issues."
        )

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
        mock_response.choices = []
        mock_client.chat.completions.create.return_value = mock_response

        from tools.outreach import generate_outreach_email
        result = generate_outreach_email(
            company_name="Acme GmbH",
            website="https://acme.de",
            industry="SaaS",
        )
        assert result["subject"] == ""
        assert result["body"] == ""
        assert "error" in result
