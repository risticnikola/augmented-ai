import pytest
from unittest.mock import patch, MagicMock
import httpx


def _mock_response(html: str, status: int = 200, elapsed: float = 0.5) -> MagicMock:
    r = MagicMock(spec=httpx.Response)
    r.text = html
    r.status_code = status
    return r


FULL_HTML = """
<html>
<head>
  <title>Acme GmbH — Car Wash Berlin</title>
  <meta name="description" content="Professional car wash services in Berlin. Book online today." />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link rel="canonical" href="https://acme.de/" />
  <script type="application/ld+json">{"@type":"LocalBusiness"}</script>
</head>
<body>
  <h1>Welcome to Acme Car Wash</h1>
  <img src="car.jpg" alt="Car wash" />
  <img src="promo.jpg" />
</body>
</html>
"""

MINIMAL_HTML = """
<html><head><title>My Site</title></head>
<body><h1>Hello</h1><h1>World</h1></body>
</html>
"""


@pytest.fixture(autouse=True)
def no_http(monkeypatch):
    """Block real HTTP calls in all analysis tests."""
    def fake_get(url, **kwargs):
        if "sitemap.xml" in url:
            r = MagicMock(spec=httpx.Response)
            r.status_code = 200
            r.text = "<?xml version='1.0'?><urlset/>"
            return r
        if "robots.txt" in url:
            r = MagicMock(spec=httpx.Response)
            r.status_code = 200
            r.text = "User-agent: *"
            return r
        return _mock_response(FULL_HTML)

    monkeypatch.setattr("tools.analysis.httpx.get", fake_get)


def test_analyze_website_returns_dict():
    from tools.analysis import analyze_website
    result = analyze_website("https://acme.de")
    assert isinstance(result, dict)


def test_analyze_website_has_real_seo_fields():
    from tools.analysis import analyze_website
    result = analyze_website("https://acme.de")
    for field in ("title", "meta_description", "h1_tags", "has_ssl",
                  "has_sitemap", "has_schema_markup", "weaknesses", "opportunities"):
        assert field in result, f"Missing field: {field}"


def test_analyze_website_detects_good_page():
    from tools.analysis import analyze_website
    result = analyze_website("https://acme.de")
    assert result["title"] == "Acme GmbH — Car Wash Berlin"
    assert "Professional car wash" in result["meta_description"]
    assert result["h1_tags"] == ["Welcome to Acme Car Wash"]
    assert result["has_ssl"] is True
    assert result["has_schema_markup"] is True
    assert result["has_mobile_viewport"] is True


def test_analyze_website_catches_missing_meta(monkeypatch):
    from tools.analysis import analyze_website
    monkeypatch.setattr("tools.analysis.httpx.get", lambda url, **kw: _mock_response(MINIMAL_HTML))
    result = analyze_website("https://broken.de")
    assert any("meta description" in w.lower() for w in result["weaknesses"])


def test_analyze_website_catches_multiple_h1(monkeypatch):
    from tools.analysis import analyze_website
    monkeypatch.setattr("tools.analysis.httpx.get", lambda url, **kw: _mock_response(MINIMAL_HTML))
    result = analyze_website("https://broken.de")
    assert any("h1" in w.lower() for w in result["weaknesses"])


def test_analyze_website_domain_authority_in_range():
    from tools.analysis import analyze_website
    result = analyze_website("https://acme.de")
    assert 10 <= result["domain_authority"] <= 65


def test_analyze_website_timeout_returns_graceful(monkeypatch):
    from tools.analysis import analyze_website
    monkeypatch.setattr(
        "tools.analysis.httpx.get",
        lambda url, **kw: (_ for _ in ()).throw(httpx.TimeoutException("timeout")),
    )
    result = analyze_website("https://slow.de")
    assert "error" in result
    assert "weaknesses" in result
    assert len(result["weaknesses"]) > 0
