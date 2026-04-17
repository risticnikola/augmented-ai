import random
from typing import Any, Dict


_SEO_WEAKNESSES_POOL = [
    "No structured data / schema markup detected",
    "Page speed score below 50 on mobile",
    "Missing meta descriptions on key landing pages",
    "Low backlink diversity — most links from same domain",
    "No blog or content marketing strategy visible",
    "Thin content on product/service pages (< 300 words)",
    "Not ranking for high-intent buyer keywords",
    "Broken internal links detected",
    "No HTTPS on all subdomains",
    "Poor Core Web Vitals — LCP > 4s",
]

_SEO_OPPORTUNITIES_POOL = [
    "Publish case studies targeting bottom-of-funnel keywords",
    "Build topical authority with a content hub",
    "Acquire backlinks from industry directories",
    "Fix technical SEO issues to reclaim lost rankings",
    "Optimize for local SEO if serving a specific region",
    "Improve page speed to reduce bounce rate",
    "Add FAQ schema to rank in featured snippets",
]


def analyze_website(website: str) -> Dict[str, Any]:
    """
    Analyze a website's SEO health.
    Production: replace with Moz API / Ahrefs API / SEMrush API calls.
    """
    domain_authority = random.randint(10, 65)
    backlinks = random.randint(50, 15000)
    seo_score = random.randint(30, 80)

    num_weaknesses = random.randint(2, 4)
    num_opportunities = random.randint(2, 3)

    weaknesses = random.sample(_SEO_WEAKNESSES_POOL, num_weaknesses)
    opportunities = random.sample(_SEO_OPPORTUNITIES_POOL, num_opportunities)

    return {
        "website": website,
        "domain_authority": domain_authority,
        "backlinks": backlinks,
        "seo_score": seo_score,
        "weaknesses": weaknesses,
        "opportunities": opportunities,
        "indexed_pages": random.randint(10, 500),
        "organic_keywords": random.randint(20, 2000),
        "monthly_traffic_estimate": random.randint(100, 50000),
    }
