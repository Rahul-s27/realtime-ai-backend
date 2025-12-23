import logging
from typing import List, Dict, Any, Optional
import asyncio

from .db import fetch_session_history, update_session_close
from .llm import stream_text

logger = logging.getLogger(__name__)


def _format_conversation(events: List[Dict[str, Any]]) -> str:
    """Format events as a readable conversation for the LLM."""
    lines = []
    for e in events:
        et = e.get("event_type")
        content = e.get("content", "")
        if et == "user_message":
            lines.append(f"User: {content}")
        elif et == "ai_message":
            lines.append(f"AI: {content}")
        # Skip tool_call/tool_result for summary brevity
    return "\n".join(lines)


async def _llm_summarize(conversation: str) -> str:
    """Generate a concise summary using the LLM."""
    prompt = f"""Summarize this conversation in 3-4 lines:

{conversation}

Summary:"""
    # Collect the full LLM response
    chunks = []
    async for chunk in stream_text(prompt):
        chunks.append(chunk)
    return "".join(chunks).strip()


async def process_session_close(session_id: str) -> str:
    try:
        events = await fetch_session_history(session_id)
    except Exception as e:
        logger.error(f"Failed to fetch events for summary: {e}", exc_info=True)
        events = []

    # Generate summary with LLM if we have conversation
    if events:
        conversation_text = _format_conversation(events)
        try:
            summary = await _llm_summarize(conversation_text)
        except Exception as e:
            logger.error(f"LLM summary failed: {e}", exc_info=True)
            # Fallback to heuristic
            summary = _format_events_brief(events)
    else:
        summary = "No conversation events."

    try:
        await update_session_close(session_id, summary=summary)
    except Exception as e:
        logger.error(f"Failed to update session close: {e}", exc_info=True)

    return summary


def _format_events_brief(events: List[Dict[str, Any]]) -> str:
    """Fallback heuristic summary."""
    total = len(events)
    last_user: Optional[str] = None
    last_ai: Optional[str] = None
    for e in events:
        if e.get("event_type") == "user_message":
            last_user = e.get("content")
        elif e.get("event_type") == "ai_message":
            last_ai = e.get("content")
    parts = [f"Total events: {total}."]
    if last_user:
        parts.append(f"Last user: {last_user[:120]}")
    if last_ai:
        parts.append(f"Last AI: {last_ai[:120]}")
    return " ".join(parts)
