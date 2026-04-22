from unittest.mock import MagicMock

from tools.lead_generation import find_companies, _normalise, _build_query


_FAKE_BING_RESULTS = [
    {"title": "DataFlow GmbH - Data Pipelines", "url": "https://dataflow.de", "description": "B2B SaaS for data pipelines", "page": 1},
    {"title": "CloudPeak AG | Cloud Infrastructure", "url": "https://cloudpeak.de", "description": "Cloud infra for startups", "page": 1},
]

_FAKE_SERP_RESULTS = [
    {"title": "TechNova GmbH", "link": "https://technova.de", "snippet": "Enterprise SaaS platform"},
    {"title": "AutoScale AG", "link": "https://autoscale.de", "snippet": "DevOps automation"},
]


def test_find_companies_returns_list_bing_fallback(mocker):
    mocker.patch("tools.lead_generation.search_web", return_value=_FAKE_BING_RESULTS)
    results = find_companies(country="Germany", industry="SaaS")
    assert isinstance(results, list)
    assert len(results) == 2


def test_find_companies_result_has_required_fields(mocker):
    mocker.patch("tools.lead_generation.search_web", return_value=_FAKE_BING_RESULTS)
    results = find_companies(country="Germany", industry="SaaS")
    company = results[0]
    assert "name" in company
    assert "website" in company
    assert "country" in company
    assert "industry" in company
    assert "contact_email" in company
    assert "description" in company


def test_find_companies_respects_limit(mocker):
    mocker.patch("tools.lead_generation.search_web", return_value=_FAKE_BING_RESULTS)
    results = find_companies(country="Germany", industry="SaaS", limit=1)
    assert len(results) == 1


def test_find_companies_uses_serpapi_when_key_set(mocker):
    mocker.patch("tools.lead_generation.settings.serp_api_key.get_secret_value", return_value="test-key")
    mock_get = mocker.patch("tools.lead_generation.httpx.get")
    mock_get.return_value.json.return_value = {"organic_results": _FAKE_SERP_RESULTS}
    mock_get.return_value.raise_for_status = MagicMock()

    results = find_companies(country="Germany", industry="SaaS")
    assert len(results) == 2
    assert results[0]["website"] == "https://technova.de"


def test_find_companies_falls_back_to_bing_on_serpapi_error(mocker):
    mocker.patch("tools.lead_generation.settings.serp_api_key.get_secret_value", return_value="bad-key")
    mocker.patch("tools.lead_generation.httpx.get", side_effect=Exception("API error"))
    mocker.patch("tools.lead_generation.search_web", return_value=_FAKE_BING_RESULTS)

    results = find_companies(country="Germany", industry="SaaS")
    assert len(results) == 2


def test_normalise_strips_title_suffixes():
    raw = {"title": "Acme GmbH - Home", "url": "https://acme.de", "description": "desc"}
    result = _normalise(raw, "Germany", "SaaS")
    assert result["name"] == "Acme GmbH"

    raw2 = {"title": "BetaCorp | Solutions", "link": "https://beta.de", "snippet": "s"}
    result2 = _normalise(raw2, "Germany", "SaaS")
    assert result2["name"] == "BetaCorp"


def test_normalise_contact_email_empty():
    raw = {"title": "Acme", "url": "https://acme.de", "description": ""}
    result = _normalise(raw, "Germany", "SaaS")
    assert result["contact_email"] == ""


def test_build_query_includes_keywords():
    q = _build_query("Germany", "SaaS", ["B2B", "startup"])
    assert "Germany" in q
    assert "SaaS" in q
    assert "B2B" in q
