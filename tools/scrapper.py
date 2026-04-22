import re
import time
import random
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse, urljoin

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)

# Contact page paths ordered by likelihood, including Serbian/Balkan variants
_CONTACT_PATHS = [
    "/contact",
    "/about",
    "/contact-us",
    "/about-us",
    "/kontakt",            # Serbian/German
    "/o-nama",             # Serbian "about us"
    "/kontaktirajte-nas",  # Serbian "contact us"
    "/impressum",          # German/Austrian legal page
    "/team",
    "/info",
]

# Patterns that indicate a junk/placeholder email
_JUNK = [
    "example.", "@example", "test@", "noreply", "no-reply",
    "@sentry", "@w3.org", "your@", "email@", "you@", "user@",
    "@domain", "@company", ".png", ".jpg", ".gif", ".svg",
    "spam", "abuse", "postmaster", "webmaster@example",
]

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_MAILTO_RE = re.compile(r'mailto:([A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,})', re.I)


class ScrapeError(Exception):
    pass


def normalize_url(url: str) -> str:
    """Ensure URL has a scheme and strip tracking query params."""
    if not url.startswith("http"):
        url = f"https://{url}"
    p = urlparse(url)
    # Drop UTM / tracking params entirely — keep only clean path
    return f"{p.scheme}://{p.netloc}{p.path}".rstrip("/")


def normalize_domain(website: str) -> str:
    parsed = urlparse(website)
    domain = parsed.netloc or parsed.path
    return domain.replace("www.", "").strip("/")


def extract_email(html: str, text: str = "") -> Optional[str]:
    """
    Return the first real email found.
    Priority: mailto: links (most reliable) → visible text regex.
    """
    # 1. mailto: links are authoritative
    for match in _MAILTO_RE.finditer(html):
        email = match.group(1)
        if not _is_junk(email):
            return email.lower()

    # 2. Regex on full HTML + visible text
    sources = [html, text]
    for source in sources:
        for match in _EMAIL_RE.finditer(source):
            email = match.group(0)
            if not _is_junk(email):
                return email.lower()

    return None


def _is_junk(email: str) -> bool:
    el = email.lower()
    return any(j in el for j in _JUNK)


def _base_url(website: str) -> str:
    p = urlparse(website)
    return f"{p.scheme}://{p.netloc}"


def scrape_company_data(website: str) -> Dict[str, Any]:
    """
    Scrape company data from a website.
    Visits the main page, then tries contact/about pages to find an email.
    Returns: website, domain, title, description, contact_email,
             email_found, technologies, social_links, raw_text_sample.
    """
    website = normalize_url(website)
    domain = normalize_domain(website)
    base = _base_url(website)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-blink-features=AutomationControlled",
                    "--disable-dev-shm-usage",
                ],
            )
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
            )
            page = context.new_page()

            # --- Main page ---
            page.goto(website, timeout=settings.scrape_timeout * 1000)
            page.wait_for_load_state("networkidle", timeout=10000)

            html = page.content()
            text_content = page.inner_text("body")
            title = page.title()

            email = extract_email(html, text_content)

            # --- Contact/about pages (if no email yet) ---
            if not email:
                email = _hunt_contact_email(context, base)

            technologies = _detect_technologies(html)
            social_links = _extract_social_links(html)

            browser.close()

    except PlaywrightTimeout:
        raise ScrapeError(f"Timeout loading {website}")
    except Exception as e:
        raise ScrapeError(f"Failed to scrape {website}: {e}")

    return {
        "website": website,
        "domain": domain,
        "title": title,
        "description": title,
        "contact_email": email or f"info@{domain}",
        "email_found": email is not None,
        "technologies": technologies,
        "social_links": social_links,
        "raw_text_sample": text_content[:1000],
    }


def _hunt_contact_email(context, base_url: str) -> Optional[str]:
    """Try contact/about pages in one browser tab to find an email."""
    page = context.new_page()
    try:
        for path in _CONTACT_PATHS:
            url = base_url.rstrip("/") + path
            try:
                resp = page.goto(url, timeout=8000)
                if not resp or resp.status >= 400:
                    continue
                time.sleep(random.uniform(0.3, 0.7))
                html = page.content()
                text = page.inner_text("body")
                email = extract_email(html, text)
                if email:
                    logger.info("Found email %s on %s", email, url)
                    return email
            except Exception:
                continue
    finally:
        page.close()
    return None


def _detect_technologies(html: str) -> List[str]:
    html_lower = html.lower()
    checks = [
        ("WordPress", "wp-content"),
        ("Google Analytics", "gtag("),
        ("Google Analytics", "google-analytics.com"),
        ("Mailchimp", "mailchimp"),
        ("HubSpot", "hubspot"),
        ("Shopify", "shopify"),
        ("WooCommerce", "woocommerce"),
        ("React", "react.min.js"),
        ("jQuery", "jquery"),
        ("Bootstrap", "bootstrap"),
        ("Webflow", "webflow"),
    ]
    seen: set = set()
    result: List[str] = []
    for name, signal in checks:
        if name not in seen and signal in html_lower:
            result.append(name)
            seen.add(name)
    return result


def _extract_social_links(html: str) -> Dict[str, str]:
    patterns = {
        "linkedin": r"https?://(?:www\.)?linkedin\.com/(?:company|in)/[^\s\"'<>]+",
        "twitter": r"https?://(?:www\.)?twitter\.com/[^\s\"'<>]+",
        "facebook": r"https?://(?:www\.)?facebook\.com/[^\s\"'<>]+",
        "instagram": r"https?://(?:www\.)?instagram\.com/[^\s\"'<>]+",
    }
    social: Dict[str, str] = {}
    for platform, pattern in patterns.items():
        m = re.search(pattern, html)
        if m:
            social[platform] = m.group(0)
    return social
