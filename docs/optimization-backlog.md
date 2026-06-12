# MultiModeRAG v1.1 优化清单

> 基线：v1 全部 OpenSpec 任务已完成（52/52）。  
> 运行方式：**混合开发**（本机 API + Docker Qdrant）。默认 LLM：**DeepSeek-V3**。

## 当前基线（8 篇 benchmark，2026-06-06 全量测评）

| 指标 | 结果 | 目标 | 状态 |
|------|------|------|------|
| 跨语言 recall@25 | **100%** (20/20) | ≥ 90% | ✓ |
| 跨语言 recall@5（解析式） | **95%** | — | ablation |
| 表格数值 QA（contains） | **50%** (5/10，re-index 后复测) | ≥ 70% | 进行中 |
| 图表联动 Hit@5 | **90%** (9/10) | ≥ 80% | ✓ |
| RAGAS / LLM Judge | faithfulness **62.5%**, relevancy **100%** | — | 基线 |
| LLM 对比（10 条） | DeepSeek 10/10 回答，均引文 2.2 | — | ✓ |
| 解析式 vs CLIP 视觉检索 | @25 均为 100%；图表 Hit@5 解析 **60%** > CLIP 40% | — | 见 `retrieval-ablation.md` |

**2026-06-06 P1–P4 迭代后复测：** 图表联动 **60% → 90%**；表格 QA re-index 后仍为 **50%** → 下一步 MinerU 表格后处理 / 扩展评测样例。

---

## P0 — 立即可用 / 阻塞体验

- [ ] **端到端冒烟**：`.\scripts\dev.ps1` → 上传 1 篇 PDF → 等待 `ready` → 中文提问 → 点击引文跳转 PDF
- [ ] **MinerU 环境检查**：`dev.ps1` 启动前检测 `.venv-mineru`（`PARSER=mineru` 时）
- [ ] **索引进度反馈**：前端/ API 展示 `processing` 进度或预估（MinerU 单篇可达数分钟）
- [x] **轮换已泄露的 API Key**（曾在聊天中暴露）

## P1 — 表格与数值 QA（评测 50%，目标 ≥ 70%）

根因：表格 chunk 召回/排序不足、LLM 未强制引用 table chunk；部分数值仅在表格中。

- [x] 表格 chunk **检索加权**：`retrieval_boost.py` — 数值类 query 对 `type=table` boost + rerank 后保留 table 槽位
- [x] 表格 embedding 文本优化：`build_table_embedding_text`（label + caption + 列名 + 首行 + markdown）
- [x] 生成 prompt 强调：**数值答案必须来自 table 引文**
- [x] **重新索引 benchmark 论文**（2026-06-06，`prepare_eval.py --force`，8/8 ready）→ table-qa 仍为 50%
- [ ] MinerU 表格后处理：合并碎片表、过滤空表/重复表（GPT-3 47 tables）
- [ ] 扩展 `table_numeric_qa.jsonl` 并回归

## P2 — 图表联动（评测 90%，目标 ≥ 80% ✓）

- [x] 改进 `mentioned_labels` 提取（`表N` 中文表号）
- [x] `figure_linker`：caption 主题词、中英文 topic 映射、图意图 query 无编号时 caption 匹配
- [x] 评测路径对齐生产：`figure-linkage` 使用 rerank 后 top-5（非裸召回）
- [ ] 解析阶段 figure label 与 PDF 原文进一步对齐（re-index 验证）
- [ ] bbox 人工抽检 5 张图

## P3 — 解析与入库

- [x] 入库成功后 **清理 `data/mineru-parse/{paper_id}`** 中间目录
- [ ] VAE 论文 `partial`（`no_tables_detected`）— 确认是否真无表或 MinerU 漏检
- [ ] Windows MinerU：评估 `MINERU_FORMULA_ENABLE` 收益/成本
- [ ] 大 PDF 分页/超时策略（GPT-3 索引 ~14min）

## P4 — 检索增强

跨语言 recall@25 已满分；优化重心在精度与多模态路由。

- [x] **轻量词面重叠 boost**（`retrieval_boost._lexical_overlap`，替代完整 BM25 v1）
- [x] 按 **section** 对 Methods/Results 类 query boost
- [x] **Qdrant 客户端版本对齐**：`qdrant-client>=1.12,<1.13` 匹配 server 1.12.5
- [ ] 完整 BM25 混合检索（design.md 开放问题 #3，待 table QA 达标后再做）

## P5 — 部署与存储

- [ ] 生产环境配置 **阿里云 OSS**（替代 `backend/data/local_storage/`）
- [ ] 全 Docker 模式：MinerU 侧车容器或 Docling 回退方案
- [ ] 单用户备份脚本：SQLite + Qdrant volume + local_storage

## P6 — 产品与文档

- [x] **RAGAS / LLM Judge 评测** — `scripts/run_eval.py --suite ragas`
- [x] **解析式 vs CLIP ablation** — `retrieval-ablation.md`
- [ ] 填写 `llm-comparison.md` 定性结论
- [ ] OpenSpec 变更 **archive**（`multimodal-academic-rag`）
- [ ] 用户手册：混合开发故障排查（Docker/WSL/MinerU 内存）

---

## 推荐实施顺序

```
重新索引（解锁 P1 embedding）→ 复测 table-qa → P0 冒烟 → P3 解析稳定性 → P5/P6 按需
```

## 相关文件

| 文件 | 用途 |
|------|------|
| `docs/eval/results.json` | 评测明细 |
| `docs/eval/retrieval-ablation.md` | 解析式 vs CLIP 对照 |
| `docs/eval/llm-comparison.md` | LLM 对比报告 |
| `docs/eval/README.md` | 评测运行说明 |
| `backend/app/services/rag/retrieval_boost.py` | P1/P4 检索加权 |
| `backend/app/services/table/embedding_text.py` | P1 表格 embedding |
| `scripts/run_eval.py` | 复跑评测 |
| `scripts/index_clip_pages.py` | CLIP 页索引 |
| `scripts/prepare_eval.py` | 重新索引 benchmark |
| `scripts/dev.ps1` | 混合开发一键启动 |
