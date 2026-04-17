import pytest
from tools.analysis import analyze_website


def test_analyze_website_returns_dict():
    result = analyze_website(website="https://example.de")
    assert isinstance(result, dict)


def test_analyze_website_has_seo_fields():
    result = analyze_website(website="https://example.de")
    assert "domain_authority" in result
    assert "backlinks" in result
    assert "seo_score" in result
    assert "weaknesses" in result
    assert "opportunities" in result


def test_analyze_website_domain_authority_range():
    result = analyze_website(website="https://example.de")
    assert 0 <= result["domain_authority"] <= 100


def test_analyze_website_weaknesses_is_list():
    result = analyze_website(website="https://example.de")
    assert isinstance(result["weaknesses"], list)
    assert len(result["weaknesses"]) > 0
