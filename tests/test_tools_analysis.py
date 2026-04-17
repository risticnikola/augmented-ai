import pytest
import random
from tools.analysis import analyze_website


@pytest.fixture(autouse=True)
def seed_random():
    random.seed(42)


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
    assert 10 <= result["domain_authority"] <= 65


def test_analyze_website_weaknesses_is_list():
    result = analyze_website(website="https://example.de")
    assert isinstance(result["weaknesses"], list)
    assert len(result["weaknesses"]) > 0


def test_analyze_website_opportunities_is_list():
    result = analyze_website(website="https://example.de")
    assert isinstance(result["opportunities"], list)
    assert len(result["opportunities"]) > 0
