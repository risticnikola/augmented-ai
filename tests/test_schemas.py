import pytest
from datetime import datetime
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
