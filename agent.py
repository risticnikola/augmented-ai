import json
import uuid
from datetime import datetime
from typing import Any, Dict, List
import anthropic
from config.settings import settings
from tools.registry import TOOL_SCHEMAS, execute_tool
from utils.logger import get_logger

logger = get_logger(__name__)

_client = anthropic.Anthropic(api_key=settings.anthropic_api_key.get_secret_value())


def _serialize_tool_result(obj: Any) -> Any:
    """Serialize tool result objects for LLM consumption. Warns on unknown types."""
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
    messages: List[Dict[str, Any]] = [{"role": "user", "content": user_message}]

    if send_emails:
        system = SYSTEM_PROMPT + "\n\nIMPORTANT: The user wants emails sent. Use send_email_smtp() after generating each email."
    else:
        system = SYSTEM_PROMPT + "\n\nDo NOT send emails unless explicitly told to."

    for iteration in range(max_iterations):
        logger.info("Agent iteration %d/%d", iteration + 1, max_iterations)

        response = _client.messages.create(
            model="claude-opus-4-7",
            max_tokens=4096,
            system=system,
            tools=TOOL_SCHEMAS,
            messages=messages,
        )

        if response.stop_reason == "end_turn":
            for block in response.content:
                if block.type == "text":
                    return block.text
            logger.warning("end_turn with no text block; content blocks: %d", len(response.content))
            return "Agent completed with no text response."

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    logger.info("Executing tool: %s", block.name)
                    result = execute_tool(block.name, block.input)
                    logger.info("Tool %s result: %s", block.name, str(result)[:200])
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result, default=_serialize_tool_result),
                    })
            messages.append({"role": "user", "content": tool_results})
            continue

        logger.warning("Unexpected stop_reason: %s", response.stop_reason)
        break

    return f"Agent stopped after max iterations ({max_iterations}). Check logs for details."
