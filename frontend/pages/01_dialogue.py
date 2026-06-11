"""Main dialogue page — the core chat interface."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st

from frontend.api_client import APIClient
from frontend.components import render_disclaimer, render_chat_message, render_sidebar

st.title("心聆Agent . 智能心理支持对话")

# Render disclaimer
render_disclaimer()

# Initialize API client
if "api_client" not in st.session_state:
    st.session_state.api_client = APIClient()
api_client = st.session_state.api_client

# Render sidebar and get session context
session_ctx = render_sidebar(api_client)
session_id = session_ctx["session_id"]

# Show current session status
if session_id:
    st.caption("当前会话: `{}...` | 昵称: {} | 风格: {}".format(
        session_id[:8], session_ctx["nickname"], session_ctx["response_style"]
    ))
else:
    st.info("请先创建或选择一个会话，然后开始对话")

# Initialize messages in session state for display
if "display_messages" not in st.session_state:
    st.session_state.display_messages = []

# Load messages from backend when session changes
if session_id:
    try:
        session = api_client.get_session(session_id)
        msgs = session.get("messages", [])
        st.session_state.display_messages = []
        for msg in msgs:
            st.session_state.display_messages.append({
                "role": msg.get("role", ""),
                "content": msg.get("content", ""),
                "tool_calls": msg.get("tool_calls"),
            })
    except Exception:
        pass

# Display chat history
for msg in st.session_state.display_messages:
    render_chat_message(msg["role"], msg["content"], msg.get("tool_calls"))

# Chat input
prompt = st.chat_input("在这里输入你想说的话...", disabled=not session_id)

if prompt:
    # Show user message immediately
    render_chat_message("human", prompt)

    # Send to backend
    with st.spinner("心聆正在思考中..."):
        try:
            response = api_client.send_message(
                session_id=session_id,
                message=prompt,
                stream=False,
            )

            reply = response.get("reply", "抱歉，我暂时无法回复。")
            tool_calls = response.get("tool_calls_made", [])
            thinking_rounds = response.get("thinking_rounds", 0)

            # Show AI response
            render_chat_message("ai", reply, tool_calls)

            # Show thinking summary
            if tool_calls:
                tools_used = [tc.get("tool_name", "") for tc in tool_calls]
                st.caption("使用了 {} 个工具 ({}) . 思考 {} 轮".format(
                    len(tool_calls), ", ".join(tools_used), thinking_rounds
                ))

        except Exception as e:
            st.error("对话失败: {}".format(e))
