import logging
import json
from fastapi import WebSocket, WebSocketDisconnect
from .db import (
    create_session,
    insert_event,
    fetch_session_history,
    update_session_close,
)
from .llm import stream_text, detect_tool_call, stream_answer
from .summary import process_session_close

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def websocket_handler(websocket: WebSocket, session_id: str) -> None:
    await websocket.accept()

    # Create a session row when the socket connects
    try:
        logger.info(f"Creating session: {session_id}")
        session = await create_session(session_id=session_id)
        logger.info(f"Session created: {session}")
    except Exception as e:
        logger.error(f"Failed to create session: {e}", exc_info=True)
        # If DB is unavailable, still keep WS alive for now
        pass

    try:
        while True:
            message = await websocket.receive_text()

            # Log user message
            try:
                logger.info(f"Logging user message: {message}")
                result = await insert_event(session_id, "user_message", message)
                logger.info(f"User message logged: {result}")
            except Exception as e:
                logger.error(f"Failed to log user message: {e}", exc_info=True)

            # Decide if a tool should be called
            tool_spec = None
            try:
                tool_spec = detect_tool_call(message)
            except Exception as e:
                logger.error(f"Tool detection error: {e}", exc_info=True)

            tool_result = None
            if tool_spec:
                # Log tool_call event with arguments
                try:
                    logger.info(f"Tool call detected: {tool_spec}")
                    await insert_event(
                        session_id,
                        "tool_call",
                        json.dumps(tool_spec, ensure_ascii=False),
                    )
                except Exception as e:
                    logger.error(f"Failed to log tool_call: {e}", exc_info=True)

                # Execute the tool
                try:
                    name = tool_spec.get("name")
                    args = tool_spec.get("args", {})
                    if name == "get_session_stats":
                        events = await fetch_session_history(session_id)
                        tool_result_obj = {"message_count": len(events), "session_id": session_id}
                        # Log tool_result as an event
                        try:
                            await insert_event(
                                session_id,
                                "tool_result",
                                json.dumps(tool_result_obj, ensure_ascii=False),
                            )
                        except Exception as e:
                            logger.error(f"Failed to log tool_result: {e}", exc_info=True)
                        tool_result = tool_result_obj
                except Exception as e:
                    logger.error(f"Tool execution error: {e}", exc_info=True)

            # Stream AI response token-by-token (uses tool_result if present)
            full_response = []
            try:
                if tool_result is not None:
                    async for chunk in stream_answer(message, tool_result=tool_result):
                        full_response.append(chunk)
                        await websocket.send_text(chunk)
                else:
                    async for chunk in stream_answer(message):
                        full_response.append(chunk)
                        await websocket.send_text(chunk)
            except Exception:
                pass

            # Log final AI message once
            try:
                if full_response:
                    full_text = "".join(full_response)
                    logger.info(f"Logging AI message: {full_text}")
                    result = await insert_event(session_id, "ai_message", full_text)
                    logger.info(f"AI message logged: {result}")
            except Exception as e:
                logger.error(f"Failed to log AI message: {e}", exc_info=True)

    except WebSocketDisconnect:
        # On disconnect: read events and close session with a simple summary
        try:
            await process_session_close(session_id)
        except Exception:
            logger.exception("Failed to process session close")

        try:
            await websocket.close()
        except Exception:
            pass



