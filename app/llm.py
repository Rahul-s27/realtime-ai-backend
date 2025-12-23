import asyncio
from typing import AsyncIterator, Optional, Dict, Any


async def stream_text(prompt: str) -> AsyncIterator[str]:
    """A simple streaming generator that yields small chunks of text.
    Replace this with a real LLM streaming call when ready.
    """
    response = f"Echo: {prompt}"
    chunk_size = 4
    for i in range(0, len(response), chunk_size):
        await asyncio.sleep(0.02)
        yield response[i : i + chunk_size]


def detect_tool_call(prompt: str) -> Optional[Dict[str, Any]]:
    """Very simple detector that decides when to call get_session_stats.
    Triggers on phrases like 'about this session', 'session stats', or 'how many messages'.
    """
    text = prompt.lower().strip()
    triggers = [
        "about this session",
        "session stats",
        "how many messages",
        "messages so far",
        "tell me about this session",
    ]
    if any(t in text for t in triggers):
        return {"name": "get_session_stats", "args": {}}
    return None


async def stream_answer(prompt: str, tool_result: Optional[Dict[str, Any]] = None) -> AsyncIterator[str]:
    """Stream an answer; if a tool result is provided, use it to craft the reply."""
    if tool_result is not None:
        mc = tool_result.get("message_count")
        sid = tool_result.get("session_id")
        response = (
            f"So far, we've exchanged {mc} messages in session '{sid}'."
            if mc is not None and sid is not None
            else f"Here are the current session stats: {tool_result}"
        )
    else:
        response = f"Echo: {prompt}"
    chunk_size = 4
    for i in range(0, len(response), chunk_size):
        await asyncio.sleep(0.02)
        yield response[i : i + chunk_size]
