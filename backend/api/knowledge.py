"""Knowledge base management API endpoints."""
import json
import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File, Form

from backend.config import settings
from backend.rag.vector_store import (
    get_collection_stats,
    add_documents_to_collection,
    COLLECTION_KNOWLEDGE,
)
from backend.rag.data_loader import reload_knowledge_base
from backend.rag.embeddings import get_embedding_model_info
from backend.models.knowledge import KnowledgeStats, KnowledgeReloadResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/knowledge/stats", response_model=KnowledgeStats)
async def knowledge_stats():
    """Get knowledge base statistics."""
    stats = get_collection_stats()
    total = sum(
        v.get("document_count", 0)
        for k, v in stats.items()
        if k != "embedding_model"
    )
    return KnowledgeStats(
        collections=stats,
        total_documents=total,
        embedding_model=stats.get("embedding_model", "unknown"),
    )


@router.post("/knowledge/upload", response_model=dict)
async def upload_knowledge(
    file: UploadFile = File(...),
    collection_name: str = Form(default=COLLECTION_KNOWLEDGE),
):
    """Upload a knowledge document (JSON format) to ChromaDB.

    Expected JSON format:
    [
        {
            "id": "unique_id",
            "category": "分类",
            "topic": "主题",
            "question": "问题？",
            "answer": "详细回答...",
            "techniques": ["技术1"],
            "tags": ["标签1"],
            "difficulty": "初级"
        }
    ]
    """
    if not file.filename.endswith(".json"):
        raise HTTPException(status_code=400, detail="Only JSON files are supported")

    try:
        content = await file.read()
        entries = json.loads(content.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {str(e)}")

    if not isinstance(entries, list):
        raise HTTPException(status_code=400, detail="JSON must be a list of entries")

    # Prepare documents
    texts, metadatas, ids = [], [], []
    for entry in entries:
        text = f"问题：{entry.get('question', '')}\n回答：{entry.get('answer', '')}"
        texts.append(text)
        metadatas.append({
            "doc_id": entry.get("id", ""),
            "category": entry.get("category", ""),
            "topic": entry.get("topic", ""),
            "question": entry.get("question", ""),
            "techniques": ",".join(entry.get("techniques", [])),
            "tags": ",".join(entry.get("tags", [])),
            "difficulty": entry.get("difficulty", ""),
        })
        ids.append(entry.get("id", ""))

    # Add to ChromaDB
    try:
        result_ids = add_documents_to_collection(
            collection_name=collection_name,
            texts=texts,
            metadatas=metadatas,
            ids=ids,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"ChromaDB error: {str(e)}")

    # Get updated stats
    stats = get_collection_stats()

    return {
        "documents_added": len(result_ids),
        "collection_name": collection_name,
        "collection_size": stats.get(collection_name, {}).get("document_count", 0),
    }


@router.post("/knowledge/reload", response_model=KnowledgeReloadResponse)
async def reload_knowledge():
    """Reload all sample knowledge from data/knowledge/ into ChromaDB.

    This deletes existing collections and reloads from scratch.
    """
    try:
        result = reload_knowledge_base()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return KnowledgeReloadResponse(
        status="completed",
        files_loaded=result.get("files_loaded", 0),
        documents_added=result.get("documents_added", 0),
        final_stats=result.get("final_stats"),
        errors=result.get("errors", []),
    )
