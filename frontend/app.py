"""XinLing Agent — Streamlit Multi-Page Frontend.

Run:
    streamlit run frontend/app.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

st.set_page_config(
    page_title="心聆Agent — AI心理支持助手",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize session state
if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = ""
if "current_nickname" not in st.session_state:
    st.session_state.current_nickname = "朋友"
if "current_style" not in st.session_state:
    st.session_state.current_style = "warm"
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Define pages
pages = {
    "对话": [
        st.Page(
            "pages/01_dialogue.py",
            title="🧠 智能对话",
            icon="🧠",
            default=True,
        ),
    ],
    "管理": [
        st.Page(
            "pages/02_history.py",
            title="📋 会话历史",
            icon="📋",
        ),
        st.Page(
            "pages/03_knowledge.py",
            title="📚 知识库管理",
            icon="📚",
        ),
        st.Page(
            "pages/04_report.py",
            title="📊 咨询报告",
            icon="📊",
        ),
    ],
}

# Navigation
pg = st.navigation(pages)
pg.run()
