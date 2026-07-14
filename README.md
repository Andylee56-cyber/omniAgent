<p align="center">
  <h1 align="center">OmniAgent</h1>
</p>

<p align="center">
  面向工程实践的多能力 AI Agent 平台<br/>
  FastAPI + Vue3 · Agent · RAG · Tool / Skill / MCP · SSE 流式对话
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.12+-blue.svg" alt="Python" />
  <img src="https://img.shields.io/badge/vue-3.4+-4FC08D.svg" alt="Vue" />
  <img src="https://img.shields.io/badge/fastapi-0.115+-009688.svg" alt="FastAPI" />
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License" />
</p>

---

## 项目简介

**OmniAgent** 是一个本地可运行的 AI 应用工程项目，把大模型能力落到完整产品形态中：

- **Agent 对话**：支持工具调用、知识库检索增强、SSE 流式输出
- **RAG**：文档解析、向量检索（默认 Chroma）、可选 Elasticsearch 多路召回
- **插件体系**：内置 Tool、Agent Skill、MCP Server，支持 OpenAPI 自定义工具
- **工作区**：多会话、LingSeek 任务拆解与执行可视化、用量看板

本仓库为个人工程实践作品：完成本地部署打通、配置外置与密钥隔离，并增强了检索可解释性、耗时监控与 Tool/MCP/Skill 事件可视化等能力。

> 密钥与数据库密码请只放在本地 `config.yaml`（已加入 `.gitignore`），仓库仅提供 `config.example.yaml`。

---

## 功能亮点

| 模块 | 说明 |
|------|------|
| 对话 Agent | GeneralAgent + SSE；工具事件标注 Tool / MCP / Skill |
| 知识库 RAG | 上传解析入库；检索返回片段 `score` / 来源 |
| 工具与 MCP | 工具管理、MCP Server、Skill 配置 |
| 工作区 | 多会话、任务图编排（LingSeek） |
| 用量看板 | Token 消耗、调用次数、平均耗时 |
| 工程能力 | JWT 登录、MySQL / Redis / MinIO、前后端分离 |

---

## 技术栈

- **后端**：Python、FastAPI、SQLModel、LangChain / LangGraph、JWT
- **前端**：Vue 3、TypeScript、Vite、Element Plus
- **数据与中间件**：MySQL、Redis、Chroma（可选 Milvus / ES）、MinIO
- **模型**：OpenAI-compatible API（如阿里云 DashScope / 通义千问）

---

## 目录结构

```text
OmniAgent/
├── src/
│   ├── backend/agentchat/     # FastAPI 后端
│   └── frontend/              # Vue3 前端
├── scripts/start.py           # 一键启动脚本
├── requirements.txt
├── 完整启动.md                # Windows PowerShell 详细启动说明
└── README.md
```

---

## 快速开始

### 1. 环境准备

- Python 3.12+
- Node.js 18+
- MySQL、Redis
- MinIO（可用 Docker：`omniagent-minio`，端口 `9010`）
- 可用的 LLM API Key（如 DashScope）

### 2. 配置（重要）

```bash
cp src/backend/agentchat/config.example.yaml src/backend/agentchat/config.yaml
```

编辑 `config.yaml`，至少填写：

- MySQL 账号密码与库名 `agentchat`
- `multi_models.*.api_key`
- MinIO 地址（默认 `127.0.0.1:9010`）

建库示例：

```sql
CREATE DATABASE IF NOT EXISTS agentchat CHARACTER SET utf8mb4;
```

### 3. 安装依赖

```bash
# 后端
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 如遇 langgraph 版本冲突，可对齐：
# pip install "langchain==1.2.15" "langgraph==1.1.10"

# 前端
cd src/frontend
npm install --registry=https://registry.npmmirror.com
```

### 4. 启动

```bash
# 终端 1：后端（在 src/backend 下）
uvicorn agentchat.main:app --host 127.0.0.1 --port 7860

# 终端 2：前端（在 src/frontend 下）
npm run dev
```

- 前端：http://localhost:8090/
- 后端健康检查：http://127.0.0.1:7860/health

Windows 用户可参考仓库内 [`完整启动.md`](./完整启动.md)（含服务启动与面试演示路径）。

---

## 演示建议

1. 注册登录 → 创建 Agent 并绑定工具/知识库  
2. 对话中观察 Tool / MCP / Skill 事件标签  
3. 知识库「检索测试」查看召回片段与 score  
4. 数据看板查看 Token 与平均耗时  
5. （可选）工作区 LingSeek 任务图展示任务拆解执行  

---

## 安全说明

- **不要**将真实 `config.yaml`、`.env`、API Key 提交到 Git  
- 仓库默认忽略 `src/backend/agentchat/config.yaml`  
- 若 Key 曾出现在聊天记录或历史提交中，请立即在服务商控制台轮换  

---

## License

MIT

---

## 作者

GitHub: [Andylee56-cyber](https://github.com/Andylee56-cyber)
