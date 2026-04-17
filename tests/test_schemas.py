import pytest
from datetime import datetime
from pydantic import ValidationError
from schemas.company import Company
from schemas.lead import Lead, LeadStatus
from schemas.campaign import Campaign


def test_company_schema():
    c = Company(
        name="Acme GmbH",
        website="https://acme.de",
        country="Germany",
        industry="SaaS",
        domain_authority=45,
        backlinks=1200,
    )
    assert c.name == "Acme GmbH"
    assert c.domain_authority == 45


def test_lead_schema_defaults():
    lead = Lead(company_name="Acme GmbH", email="ceo@acme.de")
    assert lead.status == LeadStatus.NEW
    assert lead.id is not None
    assert isinstance(lead.created_at, datetime)


def test_lead_status_enum():
    assert LeadStatus.NEW == "new"
    assert LeadStatus.CONTACTED == "contacted"
    assert LeadStatus.REPLIED == "replied"
    assert LeadStatus.BOOKED == "booked"


def test_campaign_schema():
    camp = Campaign(
        campaign_name="Q2 Germany SaaS",
        target_industry="SaaS",
        target_country="Germany",
    )
    assert camp.campaign_name == "Q2 Germany SaaS"


def test_lead_requires_company_name_and_email():
    with pytest.raises(ValidationError):
        Lead(email="ceo@acme.de")  # missing company_name
    with pytest.raises(ValidationError):
        Lead(company_name="Acme")  # missing email


def test_lead_updated_at_defaults_to_none():
    lead = Lead(company_name="Acme GmbH", email="ceo@acme.de")
    assert lead.updated_at is None


def test_campaign_defaults():
    camp = Campaign(
        campaign_name="Q2 Germany SaaS",
        target_industry="SaaS",
        target_country="Germany",
    )
    assert camp.status == "active"
    assert camp.keywords == []
    assert camp.id is not None
