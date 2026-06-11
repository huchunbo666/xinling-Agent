"""FastAPI application entry point for XinLing Agent."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.api import chat, session, knowledge, report

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    logger.info(f"XinLing Agent starting: model={settings.LLM_MODEL}")
    logger.info(f"API docs available at http://localhost:{settings.BACKEND_PORT}/docs")
    yield
    logger.info("XinLing Agent shutting down")


# Create FastAPI app
app = FastAPI(
    title="心聆Agent (XinLing Agent) API",
    description="基于 RAG 的心理咨询智能客服系统 — RESTful API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware — allow Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Course project: allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(chat.router, prefix="/api/v1", tags=["Chat"])
app.include_router(session.router, prefix="/api/v1", tags=["Session"])
app.include_router(knowledge.router, prefix="/api/v1", tags=["Knowledge"])
app.include_router(report.router, prefix="/api/v1", tags=["Report"])


@app.get("/api/v1/health")
async def health_check():
    """Health check endpoint."""
    from backend.rag.vector_store import get_collection_stats

    try:
        chroma_stats = get_collection_stats()
        chroma_status = "healthy"
    except Exception as e:
        chroma_stats = {}
        chroma_status = f"error: {str(e)}"

    return {
        "status": "ok",
        "version": "1.0.0",
        "model": settings.LLM_MODEL,
        "embedding_model": settings.EMBEDDING_MODEL,
        "chromadb_status": chroma_status,
        "chromadb_stats": chroma_stats,
    }
