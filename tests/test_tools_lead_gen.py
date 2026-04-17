import pytest
from tools.lead_generation import find_companies, scrape_company_data


def test_find_companies_returns_list():
    results = find_companies(country="Germany", industry="SaaS", keywords=[])
    assert isinstance(results, list)
    assert len(results) > 0


def test_find_companies_keyword_filter_matches():
    results = find_companies(country="Germany", industry="SaaS", keywords=["B2B"])
    assert len(results) > 0
    # All results must come from companies with B2B in name or description
    for company in results:
        text = (company["name"] + company.get("description", "")).lower()
        assert "b2b" in text


def test_find_companies_result_has_required_fields():
    results = find_companies(country="Germany", industry="SaaS", keywords=[])
    assert len(results) > 0, "Expected at least one German SaaS company in mock data"
    company = results[0]
    assert "name" in company
    assert "website" in company
    assert "country" in company
    assert "industry" in company


def test_find_companies_filters_by_country():
    results = find_companies(country="France", industry="eCommerce", keywords=[])
    for company in results:
        assert company["country"] == "France"


def test_find_companies_no_match_returns_empty():
    results = find_companies(country="Mars", industry="Quantum", keywords=[])
    assert results == []


def test_scrape_company_data_returns_enriched():
    data = scrape_company_data(website="https://example.de")
    assert "website" in data
    assert "contact_email" in data
    assert "description" in data


def test_scrape_company_data_returns_all_enriched_fields():
    data = scrape_company_data(website="https://example.de")
    assert "website" in data
    assert "contact_email" in data
    assert "description" in data
    assert "technologies" in data
    assert isinstance(data["technologies"], list)
    assert "social_links" in data
    assert "founded_year" in data
    assert "employee_count" in data
