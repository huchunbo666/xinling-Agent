"""Knowledge base management page."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import json
import streamlit as st
import requests

from frontend.api_client import APIClient

st.title("知识库管理")

# Initialize API client
if "api_client" not in st.session_state:
    st.session_state.api_client = APIClient()
api_client = st.session_state.api_client

# Knowledge base stats
st.subheader("知识库统计")

try:
    stats_response = api_client.get_knowledge_stats()
except Exception as e:
    st.error("无法获取知识库统计: {}".format(e))
    stats_response = {}

collections = stats_response.get("collections", {})
total_docs = stats_response.get("total_documents", 0)
embedding_model = stats_response.get("embedding_model", "?")

col1, col2 = st.columns(2)
with col1:
    st.metric("总文档数", total_docs)
with col2:
    st.metric("嵌入模型", embedding_model)

if collections:
    for name, info in collections.items():
        if name != "embedding_model":
            st.caption("`{}`: {} 篇文档".format(name, info.get("document_count", 0)))

st.divider()

# Reload knowledge base
st.subheader("重载知识库")
st.caption("从 data/knowledge/ 目录重新加载所有心理学知识文档到 ChromaDB。")

if st.button("重载全部知识库", type="primary"):
    with st.spinner("正在重载知识库..."):
        try:
            result = api_client.reload_knowledge()
            st.success(
                "知识库重载完成！加载了 {} 个文件，共 {} 篇文档".format(
                    result.get("files_loaded", 0),
                    result.get("documents_added", 0),
                )
            )
            if result.get("errors"):
                st.warning("部分文件加载失败: {}".format(result["errors"]))
        except Exception as e:
            st.error("重载失败: {}".format(e))

st.divider()

# Knowledge content preview
st.subheader("知识库内容概览")

knowledge_domains = {
    "认知行为疗法 (CBT)": "cognitive_behavioral.json",
    "情绪管理": "emotion_management.json",
    "压力管理": "stress_relief.json",
    "人际沟通": "communication_skills.json",
    "自我认知": "self_awareness.json",
    "危机干预与资源": "crisis_disclaimer.json",
}

selected_domain = st.selectbox("选择知识领域查看内容", list(knowledge_domains.keys()))

knowledge_dir = Path(__file__).parent.parent.parent / "data" / "knowledge"
filename = knowledge_domains[selected_domain]
filepath = knowledge_dir / filename

if filepath.exists():
    with open(filepath, "r", encoding="utf-8") as f:
        entries = json.load(f)

    st.caption("共 {} 个条目".format(len(entries)))

    for entry in entries[:5]:
        with st.expander("{} (难度: {})".format(
            entry.get("topic", ""), entry.get("difficulty", "")
        )):
            st.caption("**分类**: {}".format(entry.get("category", "")))
            st.caption("**标签**: {}".format(", ".join(entry.get("tags", []))))
            st.markdown("**Q**: {}".format(entry.get("question", "")))
            st.text_area(
                "回答内容",
                value=entry.get("answer", "")[:500],
                height=150,
                disabled=True,
                key="kb_{}".format(entry.get("id", "")),
            )
            if entry.get("techniques"):
                st.caption("**技术**: {}".format(", ".join(entry["techniques"])))
else:
    st.warning("知识文件不存在: {}".format(filepath))

st.divider()

# Upload knowledge
st.subheader("上传知识文档")
uploaded_file = st.file_uploader("选择 JSON 格式的知识文档", type=["json"])

if uploaded_file and st.button("上传到知识库"):
    try:
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/json")}
        response = requests.post(
            "http://localhost:8000/api/v1/knowledge/upload",
            files=files,
            timeout=30.0,
        )
        if response.status_code == 200:
            result = response.json()
            st.success("上传成功！添加了 {} 篇文档".format(result.get("documents_added", 0)))
        else:
            st.error("上传失败: {}".format(response.text))
    except Exception as e:
        st.error("上传失败: {}".format(e))
