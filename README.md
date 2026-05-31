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

## 前置条件

- **Python** ≥ 3.11（推荐 3.14 跑测试；避免旧版 Anaconda 3.10）
- **Node.js** ≥ 18
- **Docker Desktop** — 混合模式下仅用于 Qdrant
- 云服务 API Key：阿里云 OSS、SiliconFlow、DeepSeek 或 DashScope

## 快速开始（混合模式，推荐）

默认：**Docker 只跑 Qdrant**，API 与前端在本机运行。

### 1. 克隆与配置

```bash
git clone https://github.com/gefeiwu9510-sudo/multimodal-academic-rag.git
cd multimodal-academic-rag
copy .env.example .env   # Windows
# 编辑 .env，填入 OSS、SiliconFlow、LLM 等 Key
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

## 全 Docker 模式（可选）

```bash
docker compose --profile full up --build
```

- Frontend: http://localhost:5173  
- API: http://localhost:8000/health  

## 环境变量

见 [`.env.example`](.env.example)。关键项：

| 变量 | 用途 |
|------|------|
| `QDRANT_URL` | 混合模式用 `http://localhost:6333` |
| `OSS_*` | PDF 与图表存储 |
| `SILICONFLOW_API_KEY` | Embedding + Rerank |
| `DEEPSEEK_API_KEY` / `DASHSCOPE_API_KEY` | LLM（Settings 中选择其一） |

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

当前 `PARSER=docling` 实际使用 **StubParser**（开发用占位数据）。正式 PDF 解析需完成 MinerU / Docling 对比实验，见 [`docs/parser-spike.md`](docs/parser-spike.md)。

## 路线图

- [ ] Parser spike（MinerU vs Docling）
- [ ] 评测集：跨语言检索、表格 QA、图表联动
- [ ] DeepSeek vs Qwen-Max 对比报告

详细任务进度见 [`openspec/changes/multimodal-academic-rag/tasks.md`](openspec/changes/multimodal-academic-rag/tasks.md)。

## License

Private / 未指定开源协议。
