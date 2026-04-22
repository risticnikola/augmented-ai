import pytest
from unittest.mock import MagicMock, patch
import httpx

_BING_HTML = """
<html><body>
<ol id="b_results">
  <li class="b_algo">
    <h2><a href="https://carwash-belgrade.rs">Top Car Wash Belgrade</a></h2>
    <div class="b_caption"><p>Best car wash in Belgrade city center.</p></div>
  </li>
  <li class="b_algo">
    <h2><a href="https://autowash.rs">Auto Wash Serbia</a></h2>
    <div class="b_caption"><p>Quality car wash service.</p></div>
  </li>
  <li class="b_algo">
    <h2><a href="https://bing.com/something">Bing internal</a></h2>
    <div class="b_caption"><p>Should be filtered.</p></div>
  </li>
  <li class="b_algo">
    <h2><a href="https://carwash-belgrade.rs">Duplicate URL</a></h2>
    <div class="b_caption"><p>Should be deduped.</p></div>
  </li>
</ol>
</body></html>
"""


@pytest.fixture
def mock_httpx(monkeypatch):
    def fake_get(url, **kwargs):
        r = MagicMock(spec=httpx.Response)
        r.text = _BING_HTML
        r.status_code = 200
        r.raise_for_status = lambda: None
        return r

    monkeypatch.setattr("tools.google_search.httpx.get", fake_get)
    monkeypatch.setattr("tools.google_search.time.sleep", lambda _: None)


def test_search_web_returns_list(mock_httpx):
    from tools.google_search import search_web
    results = search_web("car wash Belgrade", start_page=2, end_page=3)
    assert isinstance(results, list)
    assert len(results) > 0


def test_search_web_filters_bing_domains(mock_httpx):
    from tools.google_search import search_web
    results = search_web("car wash Belgrade", start_page=2, end_page=2)
    urls = [r["url"] for r in results]
    assert not any("bing.com" in u for u in urls)


def test_search_web_deduplicates_urls(mock_httpx):
    from tools.google_search import search_web
    results = search_web("car wash Belgrade", start_page=2, end_page=2)
    urls = [r["url"] for r in results]
    assert len(urls) == len(set(urls))


def test_search_web_result_has_required_fields(mock_httpx):
    from tools.google_search import search_web
    results = search_web("car wash Belgrade", start_page=2, end_page=2)
    assert len(results) > 0
    r = results[0]
    assert "title" in r
    assert "url" in r
    assert "description" in r
    assert "page" in r


def test_search_web_correct_titles(mock_httpx):
    from tools.google_search import search_web
    results = search_web("car wash Belgrade", start_page=2, end_page=2)
    titles = [r["title"] for r in results]
    assert "Top Car Wash Belgrade" in titles
    assert "Auto Wash Serbia" in titles


def test_search_web_http_error_skips_page(monkeypatch):
    """If a page request fails, it should skip that page and continue."""
    call_count = {"n": 0}

    def fake_get(url, **kwargs):
        call_count["n"] += 1
        if call_count["n"] == 1:
            raise httpx.ConnectError("Network error")
        r = MagicMock(spec=httpx.Response)
        r.text = _BING_HTML
        r.status_code = 200
        r.raise_for_status = lambda: None
        return r

    monkeypatch.setattr("tools.google_search.httpx.get", fake_get)
    monkeypatch.setattr("tools.google_search.time.sleep", lambda _: None)

    from tools.google_search import search_web
    results = search_web("car wash Belgrade", start_page=2, end_page=3)
    # Page 2 fails, page 3 succeeds — should still get results from page 3
    assert isinstance(results, list)
