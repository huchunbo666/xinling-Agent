"""RAG retriever with similarity score filtering."""
import logging
from typing import List, Tuple

from langchain_core.documents import Document

from backend.config import settings
from backend.rag.vector_store import get_or_create_collection, COLLECTION_KNOWLEDGE

logger = logging.getLogger(__name__)


def retrieve_relevant_docs(
    query: str,
    top_k: int = None,
    score_threshold: float = None,
) -> List[Document]:
    """Retrieve relevant documents from the knowledge base.

    Args:
        query: The search query string.
        top_k: Number of top documents to return.
        score_threshold: Minimum similarity score (0-1) for filtering.

    Returns:
        List of LangChain Document objects sorted by relevance.
    """
    top_k = top_k or settings.RAG_TOP_K
    score_threshold = score_threshold or settings.RAG_SCORE_THRESHOLD

    vectorstore = get_or_create_collection(COLLECTION_KNOWLEDGE)

    # Use similarity search with score
    docs_with_scores: List[Tuple[Document, float]] = vectorstore.similarity_search_with_score(
        query, k=top_k
    )

    # Chroma returns L2 distance; convert to cosine similarity approximation
    # and filter by threshold
    filtered = []
    for doc, score in docs_with_scores:
        # For Chroma's default (l2), lower score = more similar
        # Convert to a rough 0-1 similarity: 1 / (1 + distance)
        similarity = 1.0 / (1.0 + score)
        if similarity >= score_threshold:
            doc.metadata["similarity"] = round(similarity, 4)
            filtered.append(doc)
            logger.debug(
                f"Retrieved doc [{doc.metadata.get('category', '')}] "
                f"score={score:.4f} similarity={similarity:.4f}"
            )

    logger.info(f"Retrieved {len(filtered)}/{len(docs_with_scores)} docs for query (threshold={score_threshold})")
    return filtered


def format_retrieved_context(docs: List[Document]) -> str:
    """Format retrieved documents into a context string for the LLM prompt.

    Args:
        docs: List of retrieved Document objects.

    Returns:
        Formatted context string, or empty string if no docs.
    """
    if not docs:
        return ""

    parts = []
    for i, doc in enumerate(docs, 1):
        category = doc.metadata.get("category", "未知")
        topic = doc.metadata.get("topic", "")
        similarity = doc.metadata.get("similarity", 0)
        parts.append(
            f"【参考资料 {i}】主题：{topic} | 分类：{category} | 相关度：{similarity}\n"
            f"{doc.page_content}\n"
        )

    return "\n".join(parts)
