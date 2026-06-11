"""DashScope embedding wrapper compatible with LangChain."""
from typing import List
from langchain_core.embeddings import Embeddings
from openai import OpenAI

from backend.config import settings


class DashScopeEmbeddings(Embeddings):
    """Custom LangChain-compatible embeddings for DashScope.

    Uses the raw OpenAI client because langchain-openai's OpenAIEmbeddings
    sends a request format incompatible with DashScope's API.
    """

    def __init__(self):
        self._client = OpenAI(
            api_key=settings.DASHSCOPE_API_KEY,
            base_url=settings.DASHSCOPE_BASE_URL,
        )
        self._model = settings.EMBEDDING_MODEL

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of documents.

        Args:
            texts: List of document texts to embed.

        Returns:
            List of embedding vectors.
        """
        embeddings = []
        # DashScope embedding API supports batch input
        for i in range(0, len(texts), 25):  # Batch size 25 for safety
            batch = texts[i:i + 25]
            response = self._client.embeddings.create(
                model=self._model,
                input=batch,
            )
            embeddings.extend([d.embedding for d in response.data])
        return embeddings

    def embed_query(self, text: str) -> List[float]:
        """Embed a single query text.

        Args:
            text: Query text to embed.

        Returns:
            Embedding vector.
        """
        response = self._client.embeddings.create(
            model=self._model,
            input=text,
        )
        return response.data[0].embedding


def create_embeddings() -> DashScopeEmbeddings:
    """Create a DashScope embeddings client.

    Returns:
        DashScopeEmbeddings instance compatible with LangChain.
    """
    return DashScopeEmbeddings()


def get_embedding_model_info() -> dict:
    """Return embedding model metadata for the API."""
    return {
        "model": settings.EMBEDDING_MODEL,
        "provider": "DashScope (OpenAI-compatible)",
        "dimensions": 1024,
    }
