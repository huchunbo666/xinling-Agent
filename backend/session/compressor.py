"""LLM-based conversation history compressor."""
import logging
from datetime import datetime

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from backend.config import settings

logger = logging.getLogger(__name__)

COMPRESSION_PROMPT = """你是一个对话摘要助手。请对以下心理咨询对话的历史记录进行摘要。

要求：
1. 保留关键主题：用户在讨论什么话题和困扰？
2. 保留情感轨迹：用户的情绪状态如何变化？
3. 保留已使用的技术：咨询过程中提到或建议了哪些自助技术和方法？
4. 保留用户偏好：用户的沟通风格偏好、重要的个人背景信息
5. 保留重要决策和行动：用户承诺尝试了什么？有什么反馈？
6. 省略冗长的具体对话，提取核心信息

请用一段简洁的中文摘要（200字以内）总结上述要点。"""


def create_compression_llm() -> ChatOpenAI:
    """Create a lightweight LLM for compression tasks."""
    return ChatOpenAI(
        model=settings.LLM_MODEL,
        api_key=settings.DASHSCOPE_API_KEY,
        base_url=settings.DASHSCOPE_BASE_URL,
        temperature=0.3,  # Lower temperature for more consistent summaries
        max_tokens=512,
    )


async def compress_history(
    messages: list[dict],
    existing_summary: str | None = None,
) -> str:
    """Compress conversation history into a concise summary.

    Uses the LLM to generate a structured summary that preserves
    key therapeutic context while dramatically reducing token usage.

    Args:
        messages: List of message dicts with 'role' and 'content'.
        existing_summary: Previous compression summary if any.

    Returns:
        Compression summary string (~200 chars).
    """
    if not messages:
        return ""

    # Build conversation text from messages
    conversation_parts = []
    for msg in messages:
        role = "用户" if msg.get("role") == "human" else "心聆"
        content = msg.get("content", "")
        # Truncate each message to 300 chars for the compression prompt
        if len(content) > 300:
            content = content[:300] + "..."
        conversation_parts.append(f"{role}: {content}")

    conversation_text = "\n".join(conversation_parts)

    # Build prompt
    prompt = COMPRESSION_PROMPT
    if existing_summary:
        prompt += f"\n\n【上次对话的摘要】\n{existing_summary}\n\n"

    prompt += f"\n【需要摘要的对话记录】\n{conversation_text}"

    try:
        llm = create_compression_llm()
        response = await llm.ainvoke([
            SystemMessage(content="你是一个高效精准的对话摘要助手。"),
            HumanMessage(content=prompt),
        ])
        summary = response.content.strip()
        logger.info(f"History compressed: {len(messages)} messages → {len(summary)} chars")
        return summary
    except Exception as e:
        logger.error(f"Compression failed: {e}")
        # Fallback: simple truncation-based summary
        return f"[对话摘要] 共 {len(messages)} 条历史消息。" if not existing_summary else existing_summary


def should_compress(
    message_count: int,
    max_before_compress: int | None = None,
) -> bool:
    """Check if compression should be triggered.

    Args:
        message_count: Current number of messages in the session.
        max_before_compress: Threshold for compression trigger.

    Returns:
        True if compression should be performed.
    """
    threshold = max_before_compress or settings.MAX_HISTORY_BEFORE_COMPRESS
    return message_count > threshold
