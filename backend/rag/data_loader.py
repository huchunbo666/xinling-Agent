"""Load knowledge base JSON files into ChromaDB."""
import sys
from pathlib import Path

# Add project root to Python path for direct script execution
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import json
import logging
from typing import List

from backend.config import settings
from backend.rag.vector_store import (
    add_documents_to_collection,
    delete_collection,
    COLLECTION_KNOWLEDGE,
    COLLECTION_CRISIS,
    COLLECTION_DISCLAIMERS,
    get_collection_stats,
)

logger = logging.getLogger(__name__)

# Map filenames to collection names
FILE_COLLECTION_MAP = {
    "cognitive_behavioral.json": COLLECTION_KNOWLEDGE,
    "emotion_management.json": COLLECTION_KNOWLEDGE,
    "stress_relief.json": COLLECTION_KNOWLEDGE,
    "communication_skills.json": COLLECTION_KNOWLEDGE,
    "self_awareness.json": COLLECTION_KNOWLEDGE,
    "crisis_disclaimer.json": COLLECTION_CRISIS,
}


def _load_json_file(filepath: Path) -> List[dict]:
    """Load and parse a knowledge base JSON file."""
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def _prepare_documents(entries: List[dict]) -> tuple:
    """Prepare texts, metadatas, and IDs from knowledge entries.

    Each entry becomes one document: question + answer concatenated.
    """
    texts = []
    metadatas = []
    ids = []

    for entry in entries:
        # Combine question and answer for better semantic matching
        text = f"问题：{entry.get('question', '')}\n回答：{entry.get('answer', '')}"
        texts.append(text)

        metadata = {
            "doc_id": entry.get("id", ""),
            "category": entry.get("category", ""),
            "topic": entry.get("topic", ""),
            "question": entry.get("question", ""),
            "techniques": ",".join(entry.get("techniques", [])),
            "tags": ",".join(entry.get("tags", [])),
            "difficulty": entry.get("difficulty", ""),
        }
        metadatas.append(metadata)
        ids.append(entry.get("id", ""))

    return texts, metadatas, ids


def load_all_knowledge() -> dict:
    """Load all knowledge base files into ChromaDB.

    Returns:
        Dict with loading statistics.
    """
    knowledge_dir = settings.KNOWLEDGE_DIR
    stats = {"files_loaded": 0, "documents_added": 0, "errors": []}

    for filename, collection_name in FILE_COLLECTION_MAP.items():
        filepath = knowledge_dir / filename
        if not filepath.exists():
            stats["errors"].append(f"File not found: {filepath}")
            continue

        try:
            entries = _load_json_file(filepath)
            texts, metadatas, ids = _prepare_documents(entries)

            # Add to ChromaDB
            add_documents_to_collection(
                collection_name=collection_name,
                texts=texts,
                metadatas=metadatas,
                ids=ids,
            )

            stats["files_loaded"] += 1
            stats["documents_added"] += len(texts)
            logger.info(f"Loaded {len(texts)} documents from {filename} → {collection_name}")

        except Exception as e:
            stats["errors"].append(f"Error loading {filename}: {str(e)}")
            logger.error(f"Failed to load {filename}: {e}")

    return stats


def reload_knowledge_base() -> dict:
    """Delete existing collections and reload all knowledge from scratch.

    Returns:
        Dict with reload statistics.
    """
    logger.info("Reloading knowledge base from scratch...")

    # Delete existing collections
    for collection_name in [COLLECTION_KNOWLEDGE, COLLECTION_CRISIS, COLLECTION_DISCLAIMERS]:
        delete_collection(collection_name)

    # Reload
    result = load_all_knowledge()

    # Final stats
    result["final_stats"] = get_collection_stats()
    logger.info(f"Knowledge base reload complete: {result}")
    return result


if __name__ == "__main__":
    # Configure logging for standalone run
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    result = reload_knowledge_base()
    print(f"\n=== Knowledge Base Loaded ===")
    print(f"Files loaded: {result['files_loaded']}")
    print(f"Documents added: {result['documents_added']}")
    if result["errors"]:
        print(f"Errors: {result['errors']}")
