import os
import pytest
from config.settings import Settings


def test_settings_loads_defaults():
    settings = Settings(
        anthropic_api_key="test-key",
        smtp_username="test@test.com",
        smtp_password="pass",
        smtp_from_email="test@test.com",
    )
    assert settings.smtp_host == "smtp.gmail.com"
    assert settings.smtp_port == 587
    assert settings.db_path == "db/data"


def test_settings_reads_env_vars(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "env-key")
    monkeypatch.setenv("SMTP_USERNAME", "env@test.com")
    monkeypatch.setenv("SMTP_PASSWORD", "env-pass")
    monkeypatch.setenv("SMTP_FROM_EMAIL", "env@test.com")
    monkeypatch.setenv("SMTP_HOST", "smtp.custom.com")
    monkeypatch.setenv("SMTP_PORT", "465")
    settings = Settings()
    assert settings.anthropic_api_key == "env-key"
    assert settings.smtp_host == "smtp.custom.com"
    assert settings.smtp_port == 465
