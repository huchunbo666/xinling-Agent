"""Reusable Streamlit UI components for XinLing Agent."""
import streamlit as st
from backend.config import settings


def render_disclaimer():
    """Render the disclaimer banner at the top of the chat."""
    st.warning(settings.DISCLAIMER_TEXT)


def render_chat_message(role, content, tool_calls=None):
    """Render a single chat message bubble."""
    if role == "human":
        avatar = "👤"
        label = "你"
    else:
        avatar = "🧠"
        label = "心聆"

    with st.chat_message(label, avatar=avatar):
        st.markdown(content)

        if tool_calls:
            with st.expander("工具调用详情", expanded=False):
                for tc in tool_calls:
                    tool_name = tc.get("tool_name", "未知工具")
                    result = tc.get("result_summary", "")
                    st.caption("**工具**: `{}`".format(tool_name))
                    if result:
                        st.text(result[:500])


def render_sidebar(api_client):
    """Render the session management sidebar.

    Returns a dict with current session info.
    """
    st.sidebar.title("心聆Agent")

    # Session selector
    st.sidebar.subheader("会话管理")

    # Fetch sessions
    try:
        sessions = api_client.list_sessions()
    except Exception:
        sessions = []

    # New session
    new_nickname = st.sidebar.text_input("你的昵称", value="朋友", max_chars=10)
    response_style = st.sidebar.selectbox(
        "回答风格",
        options=["warm", "professional", "brief"],
        format_func=lambda x: {"warm": "温暖", "professional": "专业", "brief": "简洁"}[x],
        index=0,
    )

    if st.sidebar.button("新建会话", use_container_width=True):
        try:
            result = api_client.create_session(
                nickname=new_nickname,
                response_style=response_style,
            )
            st.session_state.current_session_id = result["session_id"]
            st.session_state.current_nickname = new_nickname
            st.session_state.current_style = response_style
            st.session_state.messages = []
            st.rerun()
        except Exception as e:
            st.sidebar.error("创建失败: {}".format(e))

    # Session list
    if sessions:
        st.sidebar.divider()
        st.sidebar.caption("共 {} 个会话".format(len(sessions)))

        for s in sessions[:10]:
            sid = s["session_id"]
            col1, col2 = st.sidebar.columns([4, 1])
            with col1:
                label = "{} . {}条".format(
                    s.get("user_nickname", "朋友"),
                    s.get("message_count", 0),
                )
                if st.button(label, key="sel_{}".format(sid), use_container_width=True):
                    st.session_state.current_session_id = sid
                    st.rerun()
            with col2:
                if st.button("X", key="del_{}".format(sid), help="删除"):
                    try:
                        api_client.delete_session(sid)
                        if st.session_state.get("current_session_id") == sid:
                            st.session_state.current_session_id = ""
                        st.rerun()
                    except Exception as e:
                        st.sidebar.error("删除失败")

    # Backend status
    st.sidebar.divider()
    try:
        health = api_client.health_check()
        if health.get("status") == "ok":
            st.sidebar.success("后端在线 . {}".format(health.get("model", "?")))
        else:
            st.sidebar.warning("后端状态异常")
    except Exception:
        st.sidebar.error("后端离线 — 请先启动 python run_backend.py")

    return {
        "session_id": st.session_state.get("current_session_id", ""),
        "nickname": st.session_state.get("current_nickname", new_nickname),
        "response_style": st.session_state.get("current_style", response_style),
    }
