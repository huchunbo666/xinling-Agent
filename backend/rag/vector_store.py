"""ChromaDB vector store client and collection management."""
import logging
from pathlib import Path
from typing import List, Optional

import chromadb
from langchain_chroma import Chroma

from backend.config import settings
from backend.rag.embeddings import create_embeddings

logger = logging.getLogger(__name__)

# Collection names
COLLECTION_KNOWLEDGE = "xinling_knowledge"
COLLECTION_CRISIS = "xinling_crisis"
COLLECTION_DISCLAIMERS = "xinling_disclaimers"


def _get_client() -> chromadb.PersistentClient:
    """Get or create the persistent ChromaDB client."""
    chroma_dir = str(settings.CHROMA_DIR)
    Path(chroma_dir).mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=chroma_dir)


def get_or_create_collection(name: str) -> Chroma:
    """Get or create a Chroma vector store collection."""
    embeddings = create_embeddings()
    client = _get_client()
    return Chroma(
        collection_name=name,
        embedding_function=embeddings,
        client=client,
        persist_directory=str(settings.CHROMA_DIR),
    )


def add_documents_to_collection(
    collection_name: str,
    texts: List[str],
    metadatas: Optional[List[dict]] = None,
    ids: Optional[List[str]] = None,
) -> List[str]:
    """Add documents to a collection. Returns list of IDs."""
    vectorstore = get_or_create_collection(collection_name)
    return vectorstore.add_texts(texts=texts, metadatas=metadatas, ids=ids)


def get_collection_stats() -> dict:
    """Return statistics for all collections."""
    client = _get_client()
    stats = {}
    for name in [COLLECTION_KNOWLEDGE, COLLECTION_CRISIS, COLLECTION_DISCLAIMERS]:
        try:
            collection = client.get_collection(name)
            stats[name] = {
                "document_count": collection.count(),
            }
        except Exception:
            stats[name] = {"document_count": 0}
    stats["embedding_model"] = settings.EMBEDDING_MODEL
    return stats


def delete_collection(name: str) -> None:
    """Delete a collection."""
    client = _get_client()
    try:
        client.delete_collection(name)
        logger.info(f"Deleted collection: {name}")
    except Exception as e:
        logger.warning(f"Failed to delete collection {name}: {e}")
