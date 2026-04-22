from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx

from config.settings import settings
from tools.google_search import search_web
from utils.logger import get_logger

logger = get_logger(__name__)


def find_companies(
    country: str,
    industry: str,
    keywords: Optional[List[str]] = None,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """
    Find companies matching the given filters.
    Uses SerpAPI when SERP_API_KEY is set, otherwise falls back to Bing scraper.
    Returns list of {name, website, country, industry, contact_email, description}.
    """
    key = settings.serp_api_key.get_secret_value()
    query = _build_query(country, industry, keywords)
    logger.info("find_companies query: %s", query)

    raw = _serpapi(query, limit) if key else _bing_fallback(query, limit)
    return [_normalise(r, country, industry) for r in raw]


def _build_query(country: str, industry: str, keywords: Optional[List[str]]) -> str:
    parts = [industry, "companies", "in", country]
    if keywords:
        parts += keywords
    return " ".join(parts)


def _serpapi(query: str, limit: int) -> List[Dict[str, Any]]:
    """Fetch organic results from SerpAPI (Google)."""
    try:
        r = httpx.get(
            "https://serpapi.com/search.json",
            params={
                "q": query,
                "num": limit,
                "api_key": settings.serp_api_key.get_secret_value(),
            },
            timeout=settings.scrape_timeout,
        )
        r.raise_for_status()
        data = r.json()
        return data.get("organic_results", [])[:limit]
    except Exception as exc:
        logger.warning("SerpAPI failed, falling back to Bing scraper: %s", exc)
        return _bing_fallback(query, limit)


def _bing_fallback(query: str, limit: int) -> List[Dict[str, Any]]:
    """Scrape Bing when no SerpAPI key is available."""
    results = search_web(query, start_page=1, end_page=3)
    return results[:limit]


def _normalise(raw: Dict[str, Any], country: str, industry: str) -> Dict[str, Any]:
    """Convert SerpAPI or Bing result to a uniform company dict."""
    url = raw.get("link") or raw.get("url", "")
    name = raw.get("title", "")
    # Strip 'Company - Home' style suffixes from page titles
    if " - " in name:
        name = name.split(" - ")[0].strip()
    if " | " in name:
        name = name.split(" | ")[0].strip()

    return {
        "name": name,
        "website": url,
        "country": country,
        "industry": industry,
        "contact_email": "",  # populated later by scrape_company_data
        "description": raw.get("snippet") or raw.get("description", ""),
    }
