from typing import Any, Callable, Dict, List
from tools.lead_generation import find_companies
from tools.google_search import search_web
from tools.scrapper import scrape_company_data
from tools.analysis import analyze_website
from tools.outreach import generate_outreach_email
from tools.communication import send_email_smtp
from tools.crm import save_lead, update_lead_status, get_leads

TOOLS: Dict[str, Callable] = {
    "find_companies": find_companies,
    "search_web": search_web,
    "scrape_company_data": scrape_company_data,
    "analyze_website": analyze_website,
    "generate_outreach_email": generate_outreach_email,
    "send_email_smtp": send_email_smtp,
    "save_lead": save_lead,
    "update_lead_status": update_lead_status,
    "get_leads": get_leads,
}

TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": (
                "Search Bing for real businesses and return organic results from "
                "pages start_page to end_page. Use this to find local businesses "
                "by search query (e.g. 'car wash in Belgrade'). "
                "Returns a list of {title, url, description, page}."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Google search query, e.g. 'car wash in Belgrade'",
                    },
                    "start_page": {
                        "type": "integer",
                        "description": "First Google page to scrape (default 2)",
                    },
                    "end_page": {
                        "type": "integer",
                        "description": "Last Google page to scrape (default 5)",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_companies",
            "description": "Find companies matching a country, industry, and optional keywords.",
            "parameters": {
                "type": "object",
                "properties": {
                    "country": {"type": "string", "description": "Target country (e.g. Germany)"},
                    "industry": {"type": "string", "description": "Target industry (e.g. SaaS)"},
                    "keywords": {"type": "array", "items": {"type": "string"}, "description": "Optional keyword filters"},
                    "limit": {"type": "integer", "description": "Max results to return (default: 5)"},
                },
                "required": ["country", "industry"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "scrape_company_data",
            "description": "Scrape enriched data from a company website.",
            "parameters": {
                "type": "object",
                "properties": {
                    "website": {"type": "string", "description": "Full URL of company website"},
                },
                "required": ["website"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "analyze_website",
            "description": "Analyze a website's SEO health — domain authority, backlinks, weaknesses.",
            "parameters": {
                "type": "object",
                "properties": {
                    "website": {"type": "string", "description": "Full URL of website to analyze"},
                },
                "required": ["website"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_outreach_email",
            "description": "Generate a personalized cold outreach email tailored to a company's SEO issues.",
            "parameters": {
                "type": "object",
                "properties": {
                    "company_name": {"type": "string", "description": "Name of the target company"},
                    "website": {"type": "string", "description": "Full URL of the company website"},
                    "industry": {"type": "string", "description": "Industry the company operates in (e.g. SaaS, eCommerce)"},
                    "contact_name": {"type": "string", "description": "First name of contact (optional)"},
                    "seo_weaknesses": {"type": "array", "items": {"type": "string"}, "description": "SEO issues found"},
                    "sender_name": {"type": "string", "description": "Sender name (optional)"},
                },
                "required": ["company_name", "website", "industry"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_email_smtp",
            "description": "Send an email via SMTP to a prospect.",
            "parameters": {
                "type": "object",
                "properties": {
                    "to_email": {"type": "string"},
                    "subject": {"type": "string"},
                    "body": {"type": "string"},
                },
                "required": ["to_email", "subject", "body"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_lead",
            "description": "Save a new lead to the CRM.",
            "parameters": {
                "type": "object",
                "properties": {
                    "company_name": {"type": "string"},
                    "email": {"type": "string"},
                    "notes": {"type": "string"},
                    "outreach_email": {"type": "string", "description": "Email body sent to this lead"},
                },
                "required": ["company_name", "email"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_lead_status",
            "description": "Update the status of a lead in the CRM.",
            "parameters": {
                "type": "object",
                "properties": {
                    "lead_id": {"type": "string"},
                    "new_status": {"type": "string", "enum": ["new", "contacted", "replied", "booked"]},
                },
                "required": ["lead_id", "new_status"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_leads",
            "description": "Retrieve all leads from the CRM, optionally filtered by status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {"type": "string", "enum": ["new", "contacted", "replied", "booked"], "description": "Filter by status (optional)"},
                },
                "required": [],
            },
        },
    },
]


def execute_tool(name: str, inputs: Dict[str, Any]) -> Any:
    """Dispatch a tool call by name with given inputs."""
    if name not in TOOLS:
        return {"error": f"Unknown tool: {name}"}
    try:
        return TOOLS[name](**inputs)
    except TypeError as exc:
        return {"error": f"Tool '{name}' called with wrong arguments: {exc}"}
    except Exception as exc:
        return {"error": f"Tool '{name}' raised an unexpected error: {exc}"}
