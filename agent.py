import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, cast

from openai import OpenAI
from openai.types.chat import ChatCompletionMessageToolCall

from config.settings import settings
from tools.registry import TOOL_SCHEMAS, execute_tool
from utils.logger import get_logger

logger = get_logger(__name__)

_client = OpenAI(
    api_key=settings.deepseek_api_key.get_secret_value(),
    base_url=settings.deepseek_base_url,
)


def _serialize_tool_result(obj: Any) -> Any:
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, uuid.UUID):
        return str(obj)
    logger.warning("Non-serializable type in tool result: %s — converting to str", type(obj).__name__)
    return str(obj)


SYSTEM_PROMPT = """You are an AI Business Development Representative (BDR) agent.

Your job is to find real companies on Google, scrape their contact info and SEO data,
generate personalized cold outreach emails, and save qualified leads to the CRM.

## Standard workflow for "find leads" requests:

1. **search_web(query, start_page=2, end_page=5)**
   - Use the user's query directly (e.g. "car wash Belgrade")
   - This searches Bing and returns real business URLs

2. **scrape_company_data(website=url)**
   - For each Google result URL, scrape the company page
   - This finds contact emails (checks /contact, /about, /kontakt pages automatically)
   - Skip results where scraping fails — move to next

3. **analyze_website(website=url)**
   - Run real SEO analysis on each site
   - Returns actual weaknesses: missing meta, slow load, no sitemap, etc.

4. **generate_outreach_email(company_name, website, industry, seo_weaknesses)**
   - Write a personalized email referencing real SEO issues found

5. **save_lead(company_name, email, notes, outreach_email)**
   - Save to CRM with the generated email body in outreach_email
   - Use the email from scrape_company_data as the contact email

6. Summarize: how many leads found, saved, any errors.

## Rules:
- Process companies ONE BY ONE — do not batch tool calls
- If scrape_company_data raises an error, log it and move to the next URL
- Use the title from search_google as the company name
- Derive industry from the search query context
- Do NOT send emails unless the user explicitly asks"""


def run_agent(
    user_message: str,
    max_iterations: int = 15,
    send_emails: bool = False,
) -> str:
    """Run the BDR agent loop. Returns the agent's final text response."""
    system = SYSTEM_PROMPT
    if send_emails:
        system += "\n\nIMPORTANT: The user wants emails sent. Use send_email_smtp() after generating each email."
    else:
        system += "\n\nDo NOT send emails unless explicitly told to."

    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": system},
        {"role": "user", "content": user_message},
    ]

    for iteration in range(max_iterations):
        logger.info("Agent iteration %d/%d", iteration + 1, max_iterations)

        response = _client.chat.completions.create(
            model=settings.deepseek_model,
            tools=cast(Any, TOOL_SCHEMAS),
            messages=cast(Any, messages),
        )

        choice = response.choices[0]

        if choice.finish_reason == "stop":
            text = choice.message.content or ""
            if not text:
                logger.warning("stop with empty content at iteration %d", iteration + 1)
                return "Agent completed with no text response."
            return text

        if choice.finish_reason == "tool_calls":
            msg = choice.message
            messages.append({
                "role": "assistant",
                "content": msg.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                    }
                    for tc in (msg.tool_calls or [])
                ],
            })
            for tc in (msg.tool_calls or []):
                tc = cast(ChatCompletionMessageToolCall, tc)
                logger.info("Executing tool: %s", tc.function.name)
                inputs = json.loads(tc.function.arguments)
                result = execute_tool(tc.function.name, inputs)
                logger.info("Tool %s result: %s", tc.function.name, str(result)[:200])
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result, default=_serialize_tool_result),
                })
            continue

        logger.warning("Unexpected finish_reason: %s", choice.finish_reason)
        break

    return f"Agent stopped after max iterations ({max_iterations}). Check logs for details."
