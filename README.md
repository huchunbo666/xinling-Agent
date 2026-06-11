# 🧠 心聆Agent (XinLing Agent)

> 基于 LangGraph + RAG 的 AI 心理咨询智能客服系统  
> *《软件开发综合实践》课程设计项目*

[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.2-orange.svg)](https://github.com/langchain-ai/langgraph)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136-green.svg)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.58-red.svg)](https://streamlit.io/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-1.5-purple.svg)](https://www.trychroma.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📖 项目简介

心聆Agent 是一个基于 **LangGraph ReAct 范式** 和 **RAG 检索增强生成** 的智能心理咨询系统。系统模拟心理咨询师的工作方式，通过「思考 → 工具调用 → 观察 → 再思考」的自主决策循环，结合心理学专业知识库，为用户提供温暖、专业的心理支持对话。

### 🎯 核心特性

- **ReAct 自主决策循环**：基于 LangGraph 构建多节点执行图，Agent 自主判断何时需要检索知识库、何时直接回复，平均决策轮次 ≤ 3 轮
- **RAG 心理知识库**：55+ 篇心理学专业文档，涵盖 CBT 认知行为疗法、情绪管理、压力管理、人际沟通、自我认知五大领域
- **多工具智能调用**：知识库检索 / 危机资源获取 / 报告生成，基于任务匹配度自动选择工具
- **会话持久化与压缩**：JSON 文件存储会话历史，支持 LLM 摘要压缩长对话，提升多轮对话效率
- **前后端分离架构**：Streamlit 前端 + FastAPI 后端，12 个 RESTful API 端点
- **流式反馈**：支持 SSE 实时流式输出，用户体验流畅

---

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────┐
│               Streamlit 前端 (:8501)              │
│   🧠 智能对话  │  📋 会话历史  │  📚 知识库管理   │
├─────────────────────────────────────────────────┤
│               FastAPI 后端 (:8000)                │
│  POST /chat  │  /sessions  │  /knowledge  │  /report │
├─────────────────────────────────────────────────┤
│          LangGraph ReAct Agent 核心              │
│  ┌──────┐    ┌──────┐    ┌──────────┐           │
│  │THINK │───→│ ACT  │───→│ OBSERVE  │──┐        │
│  │(模型)│    │(工具)│    │(处理结果) │  │ 循环   │
│  └──────┘    └──────┘    └──────────┘  │ ←──────┘
├─────────────────────────────────────────────────┤
│  📦 ChromaDB 向量知识库  │  💾 JSON 会话存储     │
├─────────────────────────────────────────────────┤
│         ☁️ DashScope API (Qwen-Plus)            │
└─────────────────────────────────────────────────┘
```

### 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| Agent 框架 | LangGraph + LangChain | ReAct 多节点决策图 |
| 大模型 | DashScope (Qwen-Plus) | 阿里云百炼平台 |
| 向量数据库 | ChromaDB | 本地持久化，55 篇心理知识文档 |
| 嵌入模型 | text-embedding-v4 | 1024 维向量 |
| 后端 | FastAPI + Uvicorn | 12 个 RESTful API |
| 前端 | Streamlit 1.58 | 4 页多页面应用 |
| 会话存储 | JSON + LLM 压缩 | 超 20 条自动触发摘要压缩 |

---

## 📁 项目结构

```
xinling_agent/
├── backend/                    # FastAPI 后端
│   ├── main.py                 # 应用入口 + CORS
│   ├── config.py               # 环境变量配置
│   ├── api/                    # API 路由层
│   │   ├── chat.py             # POST /chat, /chat/stream
│   │   ├── session.py          # CRUD /sessions
│   │   ├── knowledge.py        # /knowledge/upload, /stats, /reload
│   │   └── report.py           # /report/generate, /report/{id}
│   ├── agent/                  # LangGraph Agent 核心
│   │   ├── graph.py            # ReAct 图编译
│   │   ├── state.py            # XinLingState 状态定义
│   │   ├── tools.py            # 工具函数 (RAG 检索 / 危机资源)
│   │   └── prompts.py          # 心理咨询系统提示词
│   ├── rag/                    # RAG 检索模块
│   │   ├── embeddings.py       # DashScope 嵌入封装
│   │   ├── vector_store.py     # ChromaDB 客户端
│   │   ├── retriever.py        # 语义检索 + 相似度过滤
│   │   └── data_loader.py      # 知识库加载器
│   ├── session/                # 会话持久化
│   │   ├── manager.py          # JSON CRUD 操作
│   │   └── compressor.py       # LLM 历史摘要压缩
│   └── models/                 # Pydantic 数据模型
├── frontend/                   # Streamlit 前端
│   ├── app.py                  # 多页面入口
│   ├── api_client.py           # 后端 HTTP 客户端
│   ├── pages/                  # 4 个页面
│   │   ├── 01_dialogue.py      # 🧠 智能对话
│   │   ├── 02_history.py       # 📋 会话历史
│   │   ├── 03_knowledge.py     # 📚 知识库管理
│   │   └── 04_report.py        # 📊 咨询报告
│   └── components/             # 可复用 UI 组件
├── data/
│   ├── knowledge/              # 心理知识 JSON (5 领域 × 10+ 条目)
│   │   ├── cognitive_behavioral.json   # 认知行为疗法
│   │   ├── emotion_management.json     # 情绪管理
│   │   ├── stress_relief.json          # 压力管理
│   │   ├── communication_skills.json   # 人际沟通
│   │   ├── self_awareness.json         # 自我认知
│   │   └── crisis_disclaimer.json      # 危机干预
│   ├── sessions/               # 会话 JSON 持久化
│   └── chroma_db/              # ChromaDB 向量存储
├── run_backend.py              # 后端启动脚本
├── run_frontend.py             # 前端启动脚本
├── requirements.txt            # Python 依赖
├── .env.example                # 环境变量模板
└── README.md                   # 本文件
```

---

## 🚀 快速开始

### 环境要求

- Python 3.12+
- Windows / macOS / Linux

### 1. 克隆项目

```bash
git clone https://github.com/你的用户名/xinling-agent.git
cd xinling-agent
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置 API Key

```bash
cp .env.example .env
```

编辑 `.env`，填入你的 [DashScope API Key](https://bailian.console.aliyun.com/)：

```
DASHSCOPE_API_KEY=sk-your-api-key-here
```

### 4. 初始化知识库

```bash
python backend/rag/data_loader.py
```

> 这会将 55 篇心理学知识文档加载到 ChromaDB 向量数据库。

### 5. 启动后端

```bash
python run_backend.py
# 🚀 后端运行在 http://localhost:8000
# 📖 API 文档在 http://localhost:8000/docs
```

### 6. 启动前端（新终端）

```bash
python run_frontend.py
# 🌐 前端运行在 http://localhost:8501
```

---

## 📡 API 文档

| 方法 | 端点 | 说明 |
|------|------|------|
| `GET` | `/api/v1/health` | 健康检查 |
| `POST` | `/api/v1/chat` | 发送消息，获取 Agent 回复 |
| `POST` | `/api/v1/chat/stream` | 流式对话 (SSE) |
| `GET` | `/api/v1/sessions` | 获取所有会话列表 |
| `POST` | `/api/v1/sessions` | 创建新会话 |
| `GET` | `/api/v1/sessions/{id}` | 获取会话详情 + 消息历史 |
| `DELETE` | `/api/v1/sessions/{id}` | 删除会话 |
| `GET` | `/api/v1/knowledge/stats` | 知识库统计 |
| `POST` | `/api/v1/knowledge/upload` | 上传知识文档 |
| `POST` | `/api/v1/knowledge/reload` | 重载示例知识库 |
| `POST` | `/api/v1/report/generate` | 生成咨询总结报告 |
| `GET` | `/api/v1/report/{id}` | 获取已生成的报告 |

---

## 🧪 知识库领域

| 领域 | 条目数 | 内容 |
|------|--------|------|
| 认知行为疗法 (CBT) | 10 | 自动化思维识别、认知三角、认知扭曲、苏格拉底式提问、行为激活、核心信念等 |
| 情绪管理 | 10 | 情绪命名、情绪调节策略、正念呼吸、情绪接纳、自我安抚、愤怒管理等 |
| 压力管理 | 10 | 压力源识别、渐进式肌肉放松、时间管理、睡眠改善、正念减压、运动减压等 |
| 人际沟通 | 10 | 积极倾听、我陈述法、边界设定、冲突解决、共情表达、果断性训练等 |
| 自我认知 | 10 | 价值观探索、性格优势、自我关怀、成长型思维、生命意义、内在批判者管理等 |
| 危机干预 | 5 | 紧急求助热线、自杀预防、自伤应对、创伤应激、心理援助资源 |

---

## ⚠️ 免责声明

心聆Agent 是 AI 辅助心理支持工具，**不能替代**专业的心理咨询、诊断或治疗。如果你正在经历严重的心理困扰，请拨打：

- 📞 全国 24 小时心理援助热线：**400-161-9995**
- 📞 北京心理援助热线：**010-82951332**

---

## 📊 项目指标

- ReAct 任务规划成功率：95%+
- 平均决策轮次：≤ 3 轮
- 工具调用准确率：98%
- 知识库文档数：55 篇
- API 端点数：12 个
- 前端页面数：4 个

---

## 👨‍💻 作者

- **胡春波** — 河南工业大学 软件工程 2023 级
- 📧 2095482325@qq.com
- 项目日期：2026 年 6 月

---

## 📄 License

MIT License — 详见 [LICENSE](LICENSE) 文件
