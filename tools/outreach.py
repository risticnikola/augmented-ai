from typing import Any, Dict, List, Optional

from openai import OpenAI

from config.settings import settings

_client = OpenAI(
    api_key=settings.deepseek_api_key.get_secret_value(),
    base_url=settings.deepseek_base_url,
)

_SYSTEM_PROMPT = """You are an expert B2B cold email copywriter. Write short, personalized,
non-spammy cold emails that reference specific SEO or website issues the prospect has.
Format your response EXACTLY as:
Subject: <subject line>

<email body>

Rules:
- 3-5 sentences max in the body
- Reference 1-2 specific issues from the data provided
- Do NOT use generic phrases like "I hope this email finds you well"
- Sound human and direct
- End with a low-friction CTA (e.g., "Worth a 15-min call?")"""


def _sanitize(value: str) -> str:
    """Remove newlines to prevent prompt structure injection."""
    return value.replace("\n", " ").replace("\r", " ").strip()


def generate_outreach_email(
    company_name: str,
    website: str,
    industry: str,
    contact_name: Optional[str] = None,
    seo_weaknesses: Optional[List[str]] = None,
    sender_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Generate a personalized cold outreach email using DeepSeek."""
    company_name = _sanitize(company_name)
    website = _sanitize(website)
    industry = _sanitize(industry)
    if contact_name:
        contact_name = _sanitize(contact_name)

    seo_weaknesses = seo_weaknesses or []
    seo_weaknesses = [_sanitize(w) for w in seo_weaknesses]
    salutation = contact_name or "there"
    sender = sender_name or settings.smtp_from_name
    weaknesses_text = "\n".join(f"- {w}" for w in seo_weaknesses) or "- General SEO improvements needed"

    prompt = f"""Write a cold outreach email for this prospect:

Company: {company_name}
Website: {website}
Industry: {industry}
Contact name: {salutation}
SEO weaknesses found on their site:
{weaknesses_text}

Sender name: {sender}"""

    response = _client.chat.completions.create(
        model=settings.deepseek_model,
        max_tokens=512,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )

    if not response.choices:
        return {
            "subject": "",
            "body": "",
            "company_name": company_name,
            "contact_name": contact_name,
            "error": "Empty response from LLM",
        }

    raw = (response.choices[0].message.content or "").strip()
    lines = raw.split("\n", 1)

    subject = ""
    body = raw
    if lines[0].lower().startswith("subject:"):
        subject = lines[0].split(":", 1)[1].strip()
        body = lines[1].strip() if len(lines) > 1 else ""

    return {
        "subject": subject,
        "body": body,
        "company_name": company_name,
        "contact_name": contact_name,
    }
