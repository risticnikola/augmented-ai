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
    base_url="https://api.deepseek.com",
)


def _serialize_tool_result(obj: Any) -> Any:
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, uuid.UUID):
        return str(obj)
    logger.warning("Non-serializable type in tool result: %s — converting to str", type(obj).__name__)
    return str(obj)


SYSTEM_PROMPT = """You are an AI Business Development Representative (BDR) agent.

Your job is to help find potential customers, research their companies, analyze their SEO weaknesses,
generate personalized outreach emails, save leads to CRM, and optionally send emails.

When given a task like "Find SaaS companies in Germany and generate outreach", you should:
1. Call find_companies() to get a list of target companies
2. For each company, call analyze_website() to find their SEO weaknesses
3. Call generate_outreach_email() with the company data and SEO issues
4. Call save_lead() to store each lead in the CRM (include the generated email in outreach_email)
5. Summarize what you did

Always be methodical. Process companies one by one. Report clearly what you accomplished."""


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
            model="deepseek-chat",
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
