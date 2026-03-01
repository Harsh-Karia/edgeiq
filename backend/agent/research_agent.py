"""Core research agent — uses Mistral function calling to autonomously
gather sports data for a given market."""

import json
import logging

from mistralai import Mistral

from agent.prompts import AGENT_SYSTEM_PROMPT
from agent.tools import TOOL_DEFINITIONS, execute_tool
from config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

MAX_TOOL_CALLS = 8
DEFAULT_BRIEF = {
    "key_factors": [],
    "injury_flags": [],
    "rest_advantage": "No data",
    "recent_form": "No data",
    "head_to_head": "No data",
    "news_summary": "No recent news",
    "data_confidence": "low",
}


def _get_client() -> Mistral:
    return Mistral(api_key=settings.mistral_api_key)


def _parse_brief(text: str) -> dict:
    """Robustly parse the agent's JSON output."""
    # Strip markdown fences if present
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
    if cleaned.endswith("```"):
        cleaned = cleaned.rsplit("```", 1)[0]
    cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to find JSON object in the text
        start = cleaned.find("{")
        end = cleaned.rfind("}") + 1
        if start != -1 and end > start:
            try:
                return json.loads(cleaned[start:end])
            except json.JSONDecodeError:
                pass
    return {**DEFAULT_BRIEF, "raw_output": text}


async def run_research_agent(market: dict) -> dict:
    """Run the agentic research loop for one market.

    Returns a research brief dict with tool call trace attached.
    """
    client = _get_client()
    messages = [
        {"role": "system", "content": AGENT_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Market: {market.get('question', '')}\n"
                f"Sport: {market.get('sport', '')}\n"
                f"Teams: {', '.join(market.get('teams', []))}\n"
                f"Closes: {market.get('closes_at', 'unknown')}"
            ),
        },
    ]
    tool_calls_made: list[dict] = []

    for step in range(MAX_TOOL_CALLS):
        try:
            response = client.chat.complete(
                model="mistral-large-latest",
                messages=messages,
                tools=TOOL_DEFINITIONS,
                tool_choice="auto",
            )
        except Exception:
            logger.exception("Mistral agent call failed at step %d", step)
            break

        choice = response.choices[0]
        msg = choice.message

        # If the model wants to call tools
        if msg.tool_calls:
            # Append assistant message with tool calls
            messages.append(msg)

            for tc in msg.tool_calls:
                fn_name = tc.function.name
                fn_args = tc.function.arguments
                logger.info("Agent tool call #%d: %s(%s)", step, fn_name, fn_args)

                result = await execute_tool(fn_name, fn_args)
                tool_calls_made.append({
                    "tool": fn_name,
                    "args": fn_args if isinstance(fn_args, dict) else json.loads(fn_args) if isinstance(fn_args, str) else fn_args,
                    "result": result,
                })

                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "name": fn_name,
                    "content": json.dumps(result, default=str),
                })
        else:
            # Model returned a final text response — parse it
            text = msg.content or ""
            brief = _parse_brief(text)
            brief["tool_calls"] = tool_calls_made
            return brief

    # Hit the cap — force a summary from what we have
    logger.warning("Agent hit %d-call cap, forcing summary", MAX_TOOL_CALLS)
    return _force_summary(client, messages, tool_calls_made)


def _force_summary(client: Mistral, messages: list, tool_calls_made: list) -> dict:
    """Ask the model to produce a summary when the tool call cap is reached."""
    messages.append({
        "role": "user",
        "content": (
            "You've reached the tool call limit. Based on all the data gathered so far, "
            "please return the JSON research brief now."
        ),
    })
    try:
        response = client.chat.complete(
            model="mistral-large-latest",
            messages=messages,
            tool_choice="none",
        )
        text = response.choices[0].message.content or ""
        brief = _parse_brief(text)
    except Exception:
        logger.exception("Force summary call failed")
        brief = dict(DEFAULT_BRIEF)

    brief["tool_calls"] = tool_calls_made
    return brief
