# Eval: RAGAS + 解析式 vs CLIP 视觉检索 Ablation

**Date:** 2026-06-06  
**Goal:** 增加自动化生成质量评测（RAGAS 或等价 LLM Judge），并完成解析式 vs CPU-CLIP 页级视觉检索的小规模对照实验。

## 范围

| 项 | 做法 | 不在范围 |
|----|------|----------|
| RAGAS | 8 条 QA 子集，`faithfulness` + `answer_relevancy`；优先 `ragas` 库，缺省回退 LLM Judge | 全量 40 条、context_recall（需标准答案） |
| Ablation | 复用 `cross_lingual`（20）+ `figure_linkage`（10）；A=chunk 检索，B=CLIP 页检索→页内 chunk/figure | ColPali、融合权重、在线服务 |
| CLIP | `clip-vit-base-patch32`，CPU，`pypdfium2` 渲染 | GPU、ViT-L/14 |

## 架构

```
scripts/run_eval.py
  ├── --suite ragas          → ragas_runner (RAGAS or judge fallback)
  └── --suite retrieval-ablation
        ├── A parse: retrieve_chunks (bge-m3)
        └── B visual: clip_retriever.search → pages → chunks/figures on pages

scripts/index_clip_pages.py  → backend/data/clip_index/{paper_id}.json
backend/app/services/rag/clip_retriever.py
backend/app/services/eval/ragas_runner.py
docs/eval/ragas_qa.jsonl
```

## 指标

### RAGAS suite
- `faithfulness`：答案是否被 context 支撑
- `answer_relevancy`：答案与问题相关性
- 输入：`run_rag` 的 answer + ranked chunks 文本

### Retrieval ablation
| 数据集 | 指标 | A 解析式 | B CLIP 视觉 |
|--------|------|----------|-------------|
| cross_lingual_retrieval | Recall@5 / @25 | chunk keyword hit | top-K 页 → 页内 chunk 文本 keyword hit |
| figure_linkage_spotcheck | Hit@5 | link_figures | top-K 页 → 页内 figure labels |

## 依赖（optional `eval` extra）

```
ragas, datasets, torch, transformers, pypdfium2, Pillow
```

安装：`pip install -e ".[eval]"`（backend 目录）

## 任务清单

- [x] 1. 本 plan 文档
- [x] 2. `pyproject.toml` 增加 `[eval]` optional dependencies
- [x] 3. `clip_retriever.py` + `index_clip_pages.py`
- [x] 4. `ragas_runner.py` + `ragas_qa.jsonl`
- [x] 5. `run_eval.py` 扩展 `--suite ragas` / `retrieval-ablation`
- [x] 6. 单元测试（mock CLIP / mock judge）
- [x] 7. 更新 `docs/eval/README.md`
- [x] 8. 跑通索引 + 评测（8 篇 CLIP 索引 + ablation 报告已生成）

## 运行命令

```powershell
# 1. 安装 eval 依赖
cd backend
pip install -e ".[eval]"

# 2. 构建 CLIP 页索引（需已索引论文 + paper_map.json）
C:\Python314\python.exe ..\scripts\index_clip_pages.py

# 3. RAGAS 评测（需 DEEPSEEK_API_KEY）
C:\Python314\python.exe ..\scripts\run_eval.py --suite ragas

# 4. 检索 ablation
C:\Python314\python.exe ..\scripts\run_eval.py --suite retrieval-ablation
```

## 产出

- `docs/eval/results.json` 追加 `ragas` / `retrieval-ablation` run
- `docs/eval/retrieval-ablation.md` 人类可读对比表
- 简历可引用：A/B Recall@5、Figure Hit@5、RAGAS faithfulness 均值
