"""Application configuration via environment variables."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env", override=False)


class Settings:
    """Centralized settings loaded from environment variables."""

    # --- DashScope / LLM ---
    DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "qwen-plus")
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-v4")
    DASHSCOPE_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"

    # --- Server ---
    BACKEND_HOST: str = os.getenv("BACKEND_HOST", "0.0.0.0")
    BACKEND_PORT: int = int(os.getenv("BACKEND_PORT", "8000"))
    FRONTEND_PORT: int = int(os.getenv("FRONTEND_PORT", "8501"))

    # --- Session ---
    MAX_HISTORY_BEFORE_COMPRESS: int = int(
        os.getenv("MAX_HISTORY_BEFORE_COMPRESS", "20")
    )
    SESSION_DIR: Path = PROJECT_ROOT / os.getenv("SESSION_DIR", "data/sessions")
    CHROMA_DIR: Path = PROJECT_ROOT / os.getenv("CHROMA_DIR", "data/chroma_db")
    KNOWLEDGE_DIR: Path = PROJECT_ROOT / "data/knowledge"

    # --- Agent ---
    MAX_THINKING_ROUNDS: int = int(os.getenv("MAX_THINKING_ROUNDS", "3"))
    RAG_TOP_K: int = int(os.getenv("RAG_TOP_K", "5"))
    RAG_SCORE_THRESHOLD: float = float(os.getenv("RAG_SCORE_THRESHOLD", "0.35"))

    # --- Disclaimer ---
    DISCLAIMER_TEXT: str = (
        "⚠️ **温馨提示**：我是心聆AI心理支持助手，不能替代专业的心理咨询、"
        "诊断或治疗。如果你正在经历严重的心理困扰，请寻求专业帮助。\n"
        "📞 全国24小时心理援助热线：**400-161-9995**\n"
        "📞 北京心理援助热线：**010-82951332**"
    )


settings = Settings()
