"""Chat API endpoints — message sending and streaming."""
import json
import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

from backend.agent.graph import run_agent
from backend.agent.prompts import get_disclaimer_message
from backend.models.chat import ChatRequest, ChatResponse, ToolCallInfo
from backend.session.manager import get_session_manager
from backend.session.compressor import compress_history, should_compress

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a message and receive a complete (non-streaming) agent response.

    This endpoint runs the full ReAct cycle and returns the final answer
    along with metadata about tool calls and thinking rounds.
    """
    session_mgr = get_session_manager()

    # Get or create session
    session = session_mgr.get_or_create(request.session_id)
    session_id = session["session_id"]

    # Extract session metadata
    nickname = session.get("metadata", {}).get("user_nickname", "朋友")
    response_style = session.get("metadata", {}).get("response_style", "warm")

    # Build chat history from stored messages (convert to LangChain format)
    chat_history = _build_langchain_history(
        session.get("messages", []),
        compressed_summary=session.get("compressed_summary"),
    )

    # Save user message
    session_mgr.add_message(
        session_id=session_id,
        role="human",
        content=request.message,
    )

    # Check if compression is needed
    msg_count = session.get("metadata", {}).get("total_messages", 0)
    if should_compress(msg_count):
        logger.info(f"Triggering compression for session {session_id[:8]}... ({msg_count} msgs)")
        try:
            summary = await compress_history(
                session.get("messages", []),
                existing_summary=session.get("compressed_summary"),
            )
            session_mgr.update(session_id=session_id, compressed_summary=summary)
        except Exception as e:
            logger.warning(f"Compression skipped: {e}")

    # Run agent
    try:
        result = await run_agent(
            message=request.message,
            session_id=session_id,
            user_nickname=nickname,
            response_style=response_style,
            chat_history=chat_history,
        )
    except Exception as e:
        logger.error(f"Agent run failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

    # Save AI response
    tool_calls_info = [
        ToolCallInfo(
            tool_name=tc.get("tool_name", "unknown"),
            query=tc.get("query"),
            result_summary=tc.get("result_summary", ""),
        )
        for tc in result.get("tool_calls_made", [])
    ]

    session_mgr.add_message(
        session_id=session_id,
        role="ai",
        content=result["reply"],
        tool_calls=result.get("tool_calls_made"),
    )

    # Check if disclaimer needs to be shown
    disclaimer_prefix = ""
    if not session.get("metadata", {}).get("disclaimer_shown"):
        disclaimer_prefix = get_disclaimer_message() + "\n\n---\n\n"
        session_mgr.update(
            session_id=session_id,
            metadata_updates={"disclaimer_shown": True},
        )
        result["reply"] = disclaimer_prefix + result["reply"]

    return ChatResponse(
        reply=result["reply"],
        session_id=session_id,
        tool_calls_made=tool_calls_info,
        thinking_rounds=result["thinking_rounds"],
    )


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Send a message and receive a streaming (SSE) agent response.

    Streams server-sent events with types:
    - 'thinking': Agent is reasoning
    - 'tool_call': A tool is being invoked
    - 'token': A token of the response
    - 'done': Response complete with metadata
    """
    # For now, fall back to non-streaming and wrap as SSE
    # Full streaming implementation would require deeper LangGraph integration
    try:
        response = await chat(request)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    async def generate_sse():
        # Send the reply chunk by chunk to simulate streaming
        reply = response.reply
        chunk_size = 20
        for i in range(0, len(reply), chunk_size):
            chunk = reply[i:i + chunk_size]
            yield f"data: {json.dumps({'type': 'token', 'content': chunk}, ensure_ascii=False)}\n\n"

        # Send done event with metadata
        done_data = {
            "type": "done",
            "metadata": {
                "session_id": response.session_id,
                "tool_calls_made": [tc.model_dump() for tc in response.tool_calls_made],
                "thinking_rounds": response.thinking_rounds,
            },
        }
        yield f"data: {json.dumps(done_data, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate_sse(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


def _build_langchain_history(
    messages: list[dict],
    compressed_summary: str | None = None,
) -> list:
    """Convert stored message dicts to LangChain message objects.

    Args:
        messages: List of message dicts with 'role' and 'content'.
        compressed_summary: Optional compression summary to prepend.

    Returns:
        List of LangChain message objects.
    """
    history = []

    # Prepend compressed summary as system message if available
    if compressed_summary:
        history.append(
            SystemMessage(content=f"[对话历史摘要] {compressed_summary}")
        )

    # Convert stored messages (keep last 20 to avoid context overflow)
    recent = messages[-20:] if len(messages) > 20 else messages
    for msg in recent:
        role = msg.get("role", "")
        content = msg.get("content", "")
        if role == "human":
            history.append(HumanMessage(content=content))
        elif role == "ai":
            history.append(AIMessage(content=content))

    return history
