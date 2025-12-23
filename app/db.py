import os
import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from supabase import Client, create_client


# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()


def _now_ts() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_client() -> Client:
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        error_msg = "Missing SUPABASE_URL or SUPABASE_KEY in environment"
        logger.error(error_msg)
        raise RuntimeError(error_msg)
    logger.info("Creating Supabase client")
    return create_client(url, key)


_client: Optional[Client] = None


def _client_instance() -> Client:
    global _client
    if _client is None:
        logger.info("Initializing new Supabase client")
        _client = get_client()
    return _client


async def create_session(session_id: str, user_id: Optional[str] = None) -> Dict[str, Any]:
    try:
        logger.info(f"Creating session in DB: {session_id}")
        payload = {
            "session_id": session_id,
            "user_id": user_id,
            "start_time": _now_ts(),
        }
        logger.debug(f"Session payload: {payload}")

        def _insert():
            return _client_instance().table("sessions").upsert(payload, on_conflict="session_id").execute()

        res = await asyncio.to_thread(_insert)
        result = getattr(res, "data", [{}])[0] if getattr(res, "data", None) else {}
        logger.info(f"Session created: {result}")
        return result
    except Exception as e:
        logger.error(f"Error creating session: {e}", exc_info=True)
        raise


async def insert_event(session_id: str, event_type: str, content: str, ts: Optional[str] = None) -> Dict[str, Any]:
    try:
        logger.info(f"Inserting {event_type} event for session: {session_id}")
        payload = {
            "session_id": session_id,
            "event_type": event_type,
            "content": content,
            "timestamp": ts or _now_ts(),
        }
        logger.debug(f"Event payload: {payload}")

        def _insert():
            return _client_instance().table("events").insert(payload).execute()

        res = await asyncio.to_thread(_insert)
        result = getattr(res, "data", [{}])[0] if getattr(res, "data", None) else {}
        logger.info(f"Event inserted: {result}")
        return result
    except Exception as e:
        logger.error(f"Error inserting event: {e}", exc_info=True)
        raise


async def fetch_session_history(session_id: str) -> List[Dict[str, Any]]:
    def _select():
        return (
            _client_instance()
            .table("events")
            .select("*")
            .eq("session_id", session_id)
            .order("timestamp", desc=False)
            .execute()
        )

    res = await asyncio.to_thread(_select)
    return getattr(res, "data", []) or []


async def update_session_close(session_id: str, summary: Optional[str] = None, end_time: Optional[str] = None) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"end_time": end_time or _now_ts(), "summary": summary}

    def _update():
        return _client_instance().table("sessions").update(payload).eq("session_id", session_id).execute()

    res = await asyncio.to_thread(_update)
    # Some drivers return the updated row(s) in data; if not, return payload
    if getattr(res, "data", None):
        return res.data[0]
    return payload
