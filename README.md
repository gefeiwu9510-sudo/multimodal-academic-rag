# MultiModeRAG

面向研究生论文阅读的多模态学术 RAG 助手：上传 PDF、结构化入库、跨语言问答（中/英）、引文溯源、图表联动，以及应用内 PDF 阅读器（页码跳转 + bbox 高亮）。

## 功能

- **论文库** — PDF 上传、列表、删除、标签管理、解析状态（pending / processing / ready / partial / failed）
- **结构化入库** — 文本块、表格（JSON + Markdown）、图表（OSS 存储 + bbox）
- **RAG 问答** — 单篇 / 全库检索，向量召回 → 重排 →  grounded 生成，带结构化引文
- **PDF 阅读器** — pdf.js 渲染，点击引文或图表缩略图跳转并高亮
- **LLM 切换** — DeepSeek-V3 或 Qwen-Max（Settings 页配置）
- **双语 UI** — 中文 / English

## 技术栈

| 层 | 技术 |
|----|------|
| Backend | FastAPI, SQLAlchemy, SQLite |
| Frontend | Vite, React, TypeScript, Tailwind CSS, pdf.js |
| 向量库 | Qdrant |
| 对象存储 | 阿里云 OSS |
| Embedding / Rerank | SiliconFlow（bge-m3, bge-reranker-v2-m3） |
| LLM | DeepSeek, DashScope Qwen-Max |

## 项目结构

```
MultiModeRAG/
├── backend/          # FastAPI API + RAG 管道
├── frontend/         # Vite React SPA
├── openspec/         # OpenSpec 变更与规格
├── docs/             # 实现计划、parser spike
├── scripts/          # 混合开发启动脚本
├── docker-compose.yml
├── .env.example
└── environment.yml   # conda 环境（Python 3.11）
```

## 运行方式（固定）

**混合开发**：Docker 只跑 **Qdrant**；API、前端、MinerU 在本机。  
**默认 LLM**：**DeepSeek-V3**（`LLM_PROVIDER=deepseek`，Settings 可切 Qwen-Max）。

详细说明见 [`docs/hybrid-dev.md`](docs/hybrid-dev.md)。v1.1 优化项见 [`docs/optimization-backlog.md`](docs/optimization-backlog.md)。

## 前置条件

- **Python** ≥ 3.11（backend 推荐 3.14；MinerU 需 3.12 独立 venv）
- **Node.js** ≥ 18
- **Docker Desktop** — 仅用于 Qdrant
- **API Key**：SiliconFlow（必填）、DeepSeek（默认 LLM）；OSS 可选（未配则用本地存储）

## 快速开始

### 1. 克隆与配置

```powershell
git clone https://github.com/gefeiwu9510-sudo/multimodal-academic-rag.git
cd multimodal-academic-rag
copy .env.example .env
# 填入 SILICONFLOW_API_KEY、DEEPSEEK_API_KEY；LLM_PROVIDER=deepseek 为默认
.\scripts\setup_mineru.ps1   # 首次：MinerU 解析环境
```

### 2. 启动 Qdrant

```bash
docker compose up -d
```

### 3. 启动 Backend

```bash
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 4. 启动 Frontend

```bash
cd frontend
npm install
npm run dev
```

打开 http://localhost:5173

### Windows 一键脚本

```powershell
.\scripts\dev.ps1
```

## 全 Docker 模式（不推荐）

`--profile full` 的 API 镜像**不支持 MinerU**。仅用于无 PDF 解析需求的演示；日常使用请用混合开发。

## 环境变量

见 [`.env.example`](.env.example)。关键项：

| 变量 | 用途 |
|------|------|
| `QDRANT_URL` | 混合模式用 `http://localhost:6333` |
| `OSS_*` | PDF 与图表存储 |
| `SILICONFLOW_API_KEY` | Embedding + Rerank |
| `LLM_PROVIDER` | 默认 `deepseek`；可选 `dashscope`（Qwen-Max） |
| `DEEPSEEK_API_KEY` / `DASHSCOPE_API_KEY` | 对应 LLM 的 Key |

> 切勿提交 `.env` 到 Git。

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/api/papers/upload` | 上传 PDF |
| GET | `/api/papers` | 论文列表 |
| GET | `/api/papers/{id}/pdf` | PDF 流式下载 |
| POST | `/api/papers/{id}/chat` | 单篇问答 |
| POST | `/api/library/chat` | 全库问答 |
| GET/PATCH | `/api/settings/llm` | LLM 提供商 |

## 测试

```bash
# Backend（21 tests）
cd backend && python -m pytest tests -v

# Frontend（8 tests）
cd frontend && npm test
```

## 解析器说明

默认 **`PARSER=mineru`**（`.env` 可改）。需先运行 `.\scripts\setup_mineru.ps1` 创建 `.venv-mineru`；仅混合开发模式（本机 API），全 Docker api 镜像暂不支持 MinerU。对比报告见 [`docs/parser-spike.md`](docs/parser-spike.md)。

## 版本状态

- **v1**：OpenSpec 53/53 完成（见 [`tasks.md`](openspec/changes/multimodal-academic-rag/tasks.md)）
- **v1.1**：见 [`docs/optimization-backlog.md`](docs/optimization-backlog.md)（表格 QA、图表联动等）

## License

Private / 未指定开源协议。
