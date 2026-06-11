"""Session history browser page."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
import pandas as pd

from frontend.api_client import APIClient

st.title("会话历史管理")

# Initialize API client
if "api_client" not in st.session_state:
    st.session_state.api_client = APIClient()
api_client = st.session_state.api_client

# Fetch sessions
try:
    sessions = api_client.list_sessions()
except Exception as e:
    st.error("无法获取会话列表: {}".format(e))
    sessions = []

if not sessions:
    st.info("还没有任何会话记录。去「智能对话」页面开始第一次对话吧！")
    st.stop()

# Display as table
df = pd.DataFrame([
    {
        "会话ID": s["session_id"][:8] + "...",
        "昵称": s.get("user_nickname", ""),
        "消息数": s.get("message_count", 0),
        "最后活动": s.get("updated_at", "")[:19],
        "最后消息": (s.get("last_message") or "(空)"),
    }
    for s in sessions
])
st.dataframe(df, use_container_width=True, hide_index=True)

st.divider()

# View session detail
selected_idx = st.selectbox(
    "选择一个会话查看详情",
    range(len(sessions)),
    format_func=lambda i: "{} . {}条消息 . {}".format(
        sessions[i]["user_nickname"],
        sessions[i]["message_count"],
        sessions[i]["updated_at"][:19],
    ),
)

if st.button("查看完整对话"):
    session = sessions[selected_idx]
    sid = session["session_id"]

    try:
        detail = api_client.get_session(sid)
    except Exception as e:
        st.error("获取失败: {}".format(e))
        st.stop()

    st.subheader("会话详情 . {}".format(
        detail["metadata"].get("user_nickname", "朋友")
    ))

    col1, col2 = st.columns(2)
    with col1:
        st.metric("总消息数", detail["metadata"].get("total_messages", 0))
    with col2:
        compressed = detail.get("compressed_summary")
        st.metric("已压缩", "是" if compressed else "否")

    if compressed:
        with st.expander("压缩摘要", expanded=True):
            st.text(compressed)

    st.divider()
    st.subheader("对话记录")

    for msg in detail.get("messages", []):
        role = msg.get("role", "")
        content = msg.get("content", "")
        ts = msg.get("timestamp", "")[:19]

        if role == "human":
            avatar = "👤"
            label = "你 — {}".format(ts)
        else:
            avatar = "🧠"
            label = "心聆 — {}".format(ts)

        with st.chat_message(label, avatar=avatar):
            st.markdown(content)

            tool_calls = msg.get("tool_calls")
            if tool_calls:
                with st.expander("工具调用"):
                    st.json(tool_calls)

# Delete button
st.divider()
if st.button("删除选中会话", type="secondary"):
    session = sessions[selected_idx]
    try:
        api_client.delete_session(session["session_id"])
        st.success("会话已删除")
        st.rerun()
    except Exception as e:
        st.error("删除失败: {}".format(e))
