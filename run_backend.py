"""Launch the FastAPI backend server.

Usage:
    python run_backend.py
    # Or:
    uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

import uvicorn
from backend.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host=settings.BACKEND_HOST,
        port=settings.BACKEND_PORT,
        reload=True,
        log_level="info",
    )
