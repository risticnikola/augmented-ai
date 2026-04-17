import random
from typing import Any, Dict, List, Optional

# Mock company database — replace with SerpAPI / LinkedIn Sales Navigator / Apollo.io in production
_MOCK_COMPANIES = [
    {"name": "DataFlow GmbH", "website": "https://dataflow.de", "country": "Germany",
     "industry": "SaaS", "contact_email": "info@dataflow.de"},
    {"name": "CloudPeak AG", "website": "https://cloudpeak.de", "country": "Germany",
     "industry": "SaaS", "contact_email": "hello@cloudpeak.de"},
    {"name": "ShopSmart GmbH", "website": "https://shopsmart.de", "country": "Germany",
     "industry": "eCommerce", "contact_email": "contact@shopsmart.de"},
    {"name": "AnalyzeIt GmbH", "website": "https://analyzeit.de", "country": "Germany",
     "industry": "Analytics", "contact_email": "sales@analyzeit.de"},
    {"name": "LeadBoost SAS", "website": "https://leadboost.fr", "country": "France",
     "industry": "SaaS", "contact_email": "bonjour@leadboost.fr"},
    {"name": "MarketPro SAS", "website": "https://marketpro.fr", "country": "France",
     "industry": "eCommerce", "contact_email": "info@marketpro.fr"},
    {"name": "TechNova Ltd", "website": "https://technova.co.uk", "country": "UK",
     "industry": "SaaS", "contact_email": "hello@technova.co.uk"},
    {"name": "GrowthLab Ltd", "website": "https://growthlab.co.uk", "country": "UK",
     "industry": "Marketing", "contact_email": "team@growthlab.co.uk"},
    {"name": "AutoScale GmbH", "website": "https://autoscale.de", "country": "Germany",
     "industry": "DevOps", "contact_email": "ops@autoscale.de"},
    {"name": "FinSight AG", "website": "https://finsight.de", "country": "Germany",
     "industry": "FinTech", "contact_email": "info@finsight.de"},
]


def find_companies(
    country: str,
    industry: str,
    keywords: Optional[List[str]] = None,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """
    Find companies matching the given filters.
    Production: replace with SerpAPI / LinkedIn Sales Navigator / Apollo.io calls.
    """
    keywords = keywords or []
    results = [
        c for c in _MOCK_COMPANIES
        if c["country"].lower() == country.lower()
        and c["industry"].lower() == industry.lower()
    ]
    if keywords:
        kw_lower = [k.lower() for k in keywords]
        filtered = [
            c for c in results
            if any(kw in c["name"].lower() or kw in c.get("description", "").lower()
                   for kw in kw_lower)
        ]
        results = filtered or results  # fallback to unfiltered if no keyword match

    return results[:limit]


def scrape_company_data(website: str) -> Dict[str, Any]:
    """
    Scrape enriched company data from a website.
    Production: replace with Playwright scraping + structured extraction.
    """
    domain = website.replace("https://", "").replace("http://", "").rstrip("/")
    return {
        "website": website,
        "domain": domain,
        "contact_email": f"info@{domain}",
        "description": f"{domain} is a growing B2B company focused on digital solutions.",
        "technologies": ["WordPress", "Google Analytics", "Mailchimp"],
        "social_links": {
            "linkedin": f"https://linkedin.com/company/{domain.split('.')[0]}",
            "twitter": f"https://twitter.com/{domain.split('.')[0]}",
        },
        "founded_year": random.randint(2010, 2022),
        "employee_count": random.choice(["1-10", "11-50", "51-200", "201-500"]),
    }
