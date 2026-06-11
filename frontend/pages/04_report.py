"""Counseling report generation page."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st

from frontend.api_client import APIClient

st.title("心理咨询总结报告")
st.caption("根据对话历史生成结构化的咨询总结报告，包含主题、情绪轨迹、建议等。")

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
    st.info("还没有任何会话记录。先去「智能对话」页面创建对话吧！")
    st.stop()

# Session selector
selected_idx = st.selectbox(
    "选择要生成报告的会话",
    range(len(sessions)),
    format_func=lambda i: "{} . {}条消息 . {}".format(
        sessions[i]["user_nickname"],
        sessions[i]["message_count"],
        sessions[i]["updated_at"][:19],
    ),
)

session = sessions[selected_idx]
session_id = session["session_id"]

# Show session info
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("昵称", session.get("user_nickname", "朋友"))
with col2:
    st.metric("消息数", session.get("message_count", 0))
with col3:
    st.metric("最后活动", session.get("updated_at", "")[:10])

# Report type selector
report_type = st.radio(
    "报告类型",
    options=["summary", "detailed"],
    format_func=lambda x: "简要总结" if x == "summary" else "详细报告",
    horizontal=True,
)

# Generate report button
if st.button("生成咨询报告", type="primary", use_container_width=True):
    if session.get("message_count", 0) < 2:
        st.warning("对话消息太少，至少需要2条以上消息才能生成有意义的报告。")
    else:
        with st.spinner("正在分析对话，生成报告中..."):
            try:
                report = api_client.generate_report(
                    session_id=session_id,
                    report_type=report_type,
                )
                st.success("报告生成完成！")
                st.session_state.current_report = report
            except Exception as e:
                st.error("报告生成失败: {}".format(e))

# Display report if available
if "current_report" in st.session_state:
    report = st.session_state.current_report
    st.divider()
    st.subheader("报告内容")

    report_text = report.get("content", "")
    st.download_button(
        label="下载报告 (Markdown)",
        data=report_text,
        file_name="xinling_report_{}.md".format(session_id[:8]),
        mime="text/markdown",
    )

    with st.container(border=True):
        st.markdown(report_text)

# Check for existing reports
st.divider()
if st.button("查看已有报告"):
    try:
        existing = api_client.get_report(session_id)
        st.session_state.current_report = existing
        st.rerun()
    except Exception:
        st.info("此会话还没有生成过报告。")
