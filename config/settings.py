from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM
    anthropic_api_key: SecretStr = SecretStr("")
    deepseek_api_key: SecretStr = SecretStr("")

    # Search APIs (optional — falls back to Bing scraper if not set)
    serp_api_key: SecretStr = SecretStr("")  # https://serpapi.com
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    # SMTP
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: SecretStr = SecretStr("")
    smtp_password: SecretStr = SecretStr("")
    smtp_from_email: str = ""
    smtp_from_name: str = "BDR Agent"

    # App
    app_env: Literal["development", "staging", "production"] = "development"
    db_file: str = "db/bdr.sqlite"
    log_level: str = "INFO"
    cors_origins: str = "*"

    # Scraping
    scrape_timeout: int = 15        # seconds per HTTP request
    scrape_delay_min: float = 1.5   # min seconds between search pages
    scrape_delay_max: float = 3.0   # max seconds between search pages
    search_max_retries: int = 3     # retry attempts on network error


settings = Settings()
