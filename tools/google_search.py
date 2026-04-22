import random
import re
import time
from typing import Any, Dict, List
from urllib.parse import quote_plus

import httpx

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)

_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
_HEADERS = {
    "User-Agent": _UA,
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}
_SKIP_DOMAINS = {
    "bing.com", "microsoft.com", "youtube.com", "facebook.com",
    "instagram.com", "twitter.com", "linkedin.com", "wikipedia.org",
    "amazon.com", "ebay.com", "tripadvisor.com", "yelp.com",
}


def search_web(
    query: str,
    start_page: int = 2,
    end_page: int = 5,
) -> List[Dict[str, Any]]:
    """
    Scrape Bing organic results for pages start_page to end_page (1-indexed).
    Uses plain HTTP with retry+backoff — no browser, no CAPTCHA.
    Returns list of {title, url, description, page}.
    """
    results: List[Dict[str, Any]] = []

    for page_num in range(start_page, end_page + 1):
        first = (page_num - 1) * 10 + 1  # Bing: page2=11, page3=21, ...
        url = (
            f"https://www.bing.com/search"
            f"?q={quote_plus(query)}&first={first}&count=10"
        )

        try:
            r = _get_with_retry(url)
            page_results = _parse_bing(r.text, page_num)
            logger.info("Bing page %d: found %d results", page_num, len(page_results))
            results.extend(page_results)
        except Exception as e:
            logger.error("Bing page %d failed after retries: %s", page_num, e)
            continue

        time.sleep(random.uniform(
            settings.scrape_delay_min,
            settings.scrape_delay_max,
        ))

    return results


def _get_with_retry(url: str) -> httpx.Response:
    """GET with exponential backoff on network errors."""
    last_exc: Exception = RuntimeError("no attempts made")
    for attempt in range(settings.search_max_retries):
        try:
            r = httpx.get(
                url,
                headers=_HEADERS,
                timeout=settings.scrape_timeout,
                follow_redirects=True,
            )
            r.raise_for_status()
            return r
        except (httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError) as exc:
            last_exc = exc
            if attempt < settings.search_max_retries - 1:
                wait = (2 ** attempt) + random.uniform(0, 1)
                logger.warning(
                    "Bing request failed (attempt %d/%d), retrying in %.1fs: %s",
                    attempt + 1, settings.search_max_retries, wait, exc,
                )
                time.sleep(wait)
    raise last_exc


def _parse_bing(html: str, page_num: int) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    seen_urls: set = set()

    # Bing wraps each organic result in <li class="b_algo">
    items = re.findall(r'<li\s+class="b_algo">(.*?)</li>', html, re.S | re.I)

    for item in items:
        link_m = re.search(
            r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', item, re.I | re.S
        )
        if not link_m:
            continue

        url = link_m.group(1).strip()
        title = re.sub(r"<[^>]+>", "", link_m.group(2)).strip()

        if not url.startswith("http"):
            continue
        if any(d in url for d in _SKIP_DOMAINS):
            continue
        if url in seen_urls:
            continue
        seen_urls.add(url)

        desc_m = re.search(r"<p[^>]*>(.*?)</p>", item, re.I | re.S)
        desc = re.sub(r"<[^>]+>", "", desc_m.group(1)).strip()[:250] if desc_m else ""

        results.append({
            "title": title,
            "url": url,
            "description": desc,
            "page": page_num,
        })

    return results
