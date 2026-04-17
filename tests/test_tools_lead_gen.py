import pytest
from tools.lead_generation import find_companies, scrape_company_data


def test_find_companies_returns_list():
    results = find_companies(country="Germany", industry="SaaS", keywords=["B2B"])
    assert isinstance(results, list)
    assert len(results) > 0


def test_find_companies_result_has_required_fields():
    results = find_companies(country="Germany", industry="SaaS", keywords=[])
    company = results[0]
    assert "name" in company
    assert "website" in company
    assert "country" in company
    assert "industry" in company


def test_find_companies_filters_by_country():
    results = find_companies(country="France", industry="eCommerce", keywords=[])
    for company in results:
        assert company["country"] == "France"


def test_scrape_company_data_returns_enriched():
    data = scrape_company_data(website="https://example.de")
    assert "website" in data
    assert "contact_email" in data
    assert "description" in data
