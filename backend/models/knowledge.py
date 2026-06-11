"""Knowledge base models."""
from typing import Optional
from pydantic import BaseModel, Field


class KnowledgeUploadRequest(BaseModel):
    """Request to upload a knowledge document."""
    collection_name: str = Field(
        default="xinling_knowledge",
        description="Target ChromaDB collection name"
    )


class KnowledgeStats(BaseModel):
    """Knowledge base statistics."""
    collections: dict
    total_documents: int
    embedding_model: str


class KnowledgeReloadResponse(BaseModel):
    """Response after reloading the knowledge base."""
    status: str
    files_loaded: int
    documents_added: int
    final_stats: Optional[dict] = None
    errors: list = []
