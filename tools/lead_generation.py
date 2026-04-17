import random
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

# Mock company database — replace with SerpAPI / LinkedIn Sales Navigator / Apollo.io in production
_MOCK_COMPANIES = [
    {"name": "DataFlow GmbH", "website": "https://dataflow.de", "country": "Germany",
     "industry": "SaaS", "contact_email": "info@dataflow.de",
     "description": "B2B data pipeline automation for enterprise teams"},
    {"name": "CloudPeak AG", "website": "https://cloudpeak.de", "country": "Germany",
     "industry": "SaaS", "contact_email": "hello@cloudpeak.de",
     "description": "Cloud infrastructure management for startups"},
    {"name": "ShopSmart GmbH", "website": "https://shopsmart.de", "country": "Germany",
     "industry": "eCommerce", "contact_email": "contact@shopsmart.de",
     "description": "B2C eCommerce platform for retail brands"},
    {"name": "AnalyzeIt GmbH", "website": "https://analyzeit.de", "country": "Germany",
     "industry": "Analytics", "contact_email": "sales@analyzeit.de",
     "description": "B2B analytics and business intelligence SaaS"},
    {"name": "LeadBoost SAS", "website": "https://leadboost.fr", "country": "France",
     "industry": "SaaS", "contact_email": "bonjour@leadboost.fr",
     "description": "B2B lead generation and sales automation platform"},
    {"name": "MarketPro SAS", "website": "https://marketpro.fr", "country": "France",
     "industry": "eCommerce", "contact_email": "info@marketpro.fr",
     "description": "Digital marketing tools for eCommerce businesses"},
    {"name": "TechNova Ltd", "website": "https://technova.co.uk", "country": "UK",
     "industry": "SaaS", "contact_email": "hello@technova.co.uk",
     "description": "Enterprise SaaS for B2B workflow automation"},
    {"name": "GrowthLab Ltd", "website": "https://growthlab.co.uk", "country": "UK",
     "industry": "Marketing", "contact_email": "team@growthlab.co.uk",
     "description": "Growth marketing agency for B2B startups"},
    {"name": "AutoScale GmbH", "website": "https://autoscale.de", "country": "Germany",
     "industry": "DevOps", "contact_email": "ops@autoscale.de",
     "description": "DevOps automation and Kubernetes scaling platform"},
    {"name": "FinSight AG", "website": "https://finsight.de", "country": "Germany",
     "industry": "FinTech", "contact_email": "info@finsight.de",
     "description": "B2B financial analytics for enterprise finance teams"},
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
    parsed = urlparse(website)
    domain = parsed.netloc or parsed.path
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
