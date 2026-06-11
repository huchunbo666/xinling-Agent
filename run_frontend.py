"""Launch the Streamlit frontend.

Usage:
    python run_frontend.py
    # Or:
    streamlit run frontend/app.py
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

import subprocess
from backend.config import settings

if __name__ == "__main__":
    subprocess.run([
        "streamlit", "run",
        str(Path(__file__).parent / "frontend" / "app.py"),
        "--server.port", str(settings.FRONTEND_PORT),
        "--server.address", "localhost",
    ])
