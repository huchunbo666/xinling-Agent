"""Report generation API endpoints."""
import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from backend.config import settings
from backend.models.report import ReportGenerateRequest, ReportResponse
from backend.session.manager import get_session_manager

logger = logging.getLogger(__name__)
router = APIRouter()

# In-memory report storage (simplified for course project)
_reports: dict[str, dict] = {}

REPORT_SYSTEM_PROMPT = """你是一位专业的心理咨询督导。请根据以下对话记录，生成一份心理咨询总结报告。

报告应包含以下部分：
1. **咨询主题概述**：用户在对话中讨论的主要话题和困扰
2. **情绪轨迹**：用户情绪状态在对话过程中的变化
3. **使用的心理学技术**：对话中使用或建议的自助方法和心理学技术
4. **关键洞察**：对话中发现的潜在模式或重要认知转变
5. **建议的后续方向**：未来可能有助于用户的方向和资源

注意：
- 保护隐私，不透露具体可识别个人信息
- 使用专业但温暖的语言
- 明确标注这是AI生成的总结，不能替代专业评估"""


def create_report_llm() -> ChatOpenAI:
    """Create LLM client for report generation."""
    return ChatOpenAI(
        model=settings.LLM_MODEL,
        api_key=settings.DASHSCOPE_API_KEY,
        base_url=settings.DASHSCOPE_BASE_URL,
        temperature=0.5,
        max_tokens=2048,
    )


@router.post("/report/generate", response_model=ReportResponse)
async def generate_report(request: ReportGenerateRequest):
    """Generate a counseling summary report for a session.

    Analyzes the conversation history and produces a structured report
    covering themes, emotional trajectory, techniques used, and recommendations.
    """
    session_mgr = get_session_manager()
    session = session_mgr.get(request.session_id)

    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = session.get("messages", [])
    if len(messages) < 2:
        raise HTTPException(
            status_code=400,
            detail="Session has too few messages to generate a report (minimum 2)",
        )

    # Build conversation text
    conversation_parts = []
    for msg in messages:
        role = "用户" if msg.get("role") == "human" else "心聆"
        conversation_parts.append(f"{role}: {msg.get('content', '')}")
    conversation_text = "\n\n".join(conversation_parts)

    # Include compressed summary if available
    compressed = session.get("compressed_summary")
    if compressed:
        conversation_text = f"[历史摘要] {compressed}\n\n[详细对话]\n{conversation_text}"

    # Generate report via LLM
    try:
        llm = create_report_llm()
        response = await llm.ainvoke([
            SystemMessage(content=REPORT_SYSTEM_PROMPT),
            HumanMessage(content=f"请为以下咨询对话生成总结报告：\n\n{conversation_text}"),
        ])
        report_content = response.content
    except Exception as e:
        logger.error(f"Report generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"LLM error: {str(e)}")

    # Add disclaimer to report
    disclaimer = (
        "\n\n---\n"
        "⚠️ **免责声明**：本报告由AI自动生成，仅供参考，"
        "不能替代专业心理咨询师的评估和诊断。"
    )
    report_content += disclaimer

    # Store report
    report_id = str(uuid.uuid4())
    report_data = {
        "report_id": report_id,
        "session_id": request.session_id,
        "content": report_content,
        "report_type": request.report_type or "summary",
        "created_at": datetime.now().isoformat(),
    }
    _reports[report_id] = report_data

    return ReportResponse(**report_data)


@router.get("/report/{session_id}", response_model=ReportResponse)
async def get_report(session_id: str):
    """Get the most recently generated report for a session."""
    # Find report for this session (reverse order: most recent first)
    for report in sorted(
        _reports.values(),
        key=lambda r: r.get("created_at", ""),
        reverse=True,
    ):
        if report["session_id"] == session_id:
            return ReportResponse(**report)

    raise HTTPException(status_code=404, detail="No report found for this session")
