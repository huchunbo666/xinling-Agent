"""Tool definitions for XinLing Agent (ReAct tool-calling)."""
import logging
from langchain_core.tools import tool

from backend.rag.retriever import retrieve_relevant_docs, format_retrieved_context

logger = logging.getLogger(__name__)


@tool
def retrieve_knowledge(query: str) -> str:
    """从心理学知识库中检索与用户问题相关的自助技术、理论或指导。

    知识库涵盖：认知行为疗法(CBT)、情绪管理、压力管理、人际沟通、自我认知等领域。
    当用户询问关于具体的心理学技术、应对策略或自助方法时，请使用此工具检索。
    检索结果包含经过验证的心理学知识和实用的自助建议。

    Args:
        query: 用户问题的检索查询字符串，应提取关键概念和主题。

    Returns:
        格式化的相关知识库内容，包含与查询最相关的心理学资料。
    """
    logger.info(f"[Tool] retrieve_knowledge called with query: {query[:100]}...")

    docs = retrieve_relevant_docs(query)

    if not docs:
        return "未在知识库中找到与您问题高度相关的内容。请基于你的一般心理学知识提供回答，并建议用户在需要时咨询专业心理咨询师。"

    context = format_retrieved_context(docs)
    return context


@tool
def get_crisis_resources() -> str:
    """获取全国心理危机干预热线和紧急求助资源信息。

    当用户表达绝望、自杀想法、自伤行为或其他紧急心理危机时，必须使用此工具
    获取准确的热线号码和求助指导。

    Returns:
        心理危机干预热线、紧急求助流程和资源信息。
    """
    logger.info("[Tool] get_crisis_resources called")

    # Search for crisis resources in the crisis collection
    from backend.rag.vector_store import get_or_create_collection, COLLECTION_CRISIS

    try:
        vectorstore = get_or_create_collection(COLLECTION_CRISIS)
        docs = vectorstore.similarity_search("心理危机 自杀 自伤 求助热线", k=5)

        if docs:
            parts = []
            for i, doc in enumerate(docs, 1):
                parts.append(f"【危机资源 {i}】{doc.page_content}\n")
            return "\n".join(parts)
    except Exception as e:
        logger.error(f"Failed to retrieve crisis resources: {e}")

    # Fallback hardcoded resources
    return """## 🆘 紧急心理求助资源

📞 **全国24小时心理援助热线**：400-161-9995
📞 **北京心理援助热线（24小时）**：010-82951332
📞 **希望24热线**：400-161-9995
📞 **北京回龙观医院心理危机干预热线**：800-810-1117

**如果你处于立即危险中**，请第一时间拨打 110 或 120，或前往最近医院的急诊科。

请记住：自杀想法通常是暂时的、可以治疗的状况。你值得被帮助，也值得活下去。"""


# Export all tools as a list
ALL_TOOLS = [retrieve_knowledge, get_crisis_resources]
