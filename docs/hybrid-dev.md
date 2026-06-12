# 混合开发指南（推荐）

**架构：** Docker 只跑 **Qdrant**；**Backend**、**Frontend**、**MinerU** 在本机运行。

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  Frontend   │────▶│  Backend     │────▶│  Qdrant     │
│  :5173      │     │  :8000       │     │  :6333      │
│  (本机 npm) │     │  (本机 uvicorn)    │  (Docker)   │
└─────────────┘     └──────┬───────┘     └─────────────┘
                           │
                    ┌──────▼───────┐
                    │ .venv-mineru │
                    │ MinerU 解析  │
                    └──────────────┘
```

## 前置条件

| 组件 | 要求 |
|------|------|
| Docker Desktop | 仅用于 Qdrant |
| Python | 3.14（backend）；3.12（`.venv-mineru`） |
| Node.js | ≥ 18 |
| API Key | SiliconFlow（必填）、DeepSeek（默认 LLM）、DashScope（可选） |

## 一键启动

```powershell
# 首次：MinerU 环境
.\scripts\setup_mineru.ps1

# 配置 .env（见 .env.example）
copy .env.example .env

# 启动
.\scripts\dev.ps1
```

| 服务 | 地址 |
|------|------|
| Frontend | http://localhost:5173 |
| API | http://localhost:8000/health |
| Qdrant | http://localhost:6333 |

## 默认配置

| 项 | 值 |
|----|-----|
| `QDRANT_URL` | `http://localhost:6333` |
| `LLM_PROVIDER` | `deepseek`（DeepSeek-V3） |
| `PARSER` | `mineru` |
| OSS | 留空 → 本地存储 `backend/data/local_storage/` |

Settings 页可切换 Qwen-Max，重启后仍以 `.env` 的 `LLM_PROVIDER` 为初始默认（数据库无记录时）。

## 手动分步启动

```powershell
docker compose up -d qdrant

cd backend
C:\Python314\python.exe -m pip install -e ".[dev]"
C:\Python314\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

cd frontend
npm install
npm run dev
```

## 停止

```powershell
docker compose down          # 停止 Qdrant
# 关闭 backend / frontend 的 PowerShell 窗口
```

## 不推荐：全 Docker 模式

`docker compose --profile full up` 的 API 镜像**不含 MinerU**（`PARSER=mineru` 无法工作）。全 Docker 仅适合 `PARSER=stub` 演示或后续侧车改造。

## 故障排查

| 现象 | 处理 |
|------|------|
| `docker` 找不到 | 重启终端或安装 Docker Desktop |
| 论文一直 `processing` | 查看 backend 窗口日志；确认 `.venv-mineru` 存在 |
| 上传后 `failed` | 检查 SiliconFlow Key；Qdrant 是否运行 |
| 图表缩略图不显示 | OSS 未配时用 `/api/storage/...` 本地路径，确认 API 可访问 |

## 下一步优化

见 [`optimization-backlog.md`](optimization-backlog.md)。
