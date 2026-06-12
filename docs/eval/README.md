# Quality Evaluation Sets

Structured eval data for MultiModeRAG v1. Run after papers are indexed (`status=ready`).

## Files

| File | Task | Description |
|------|------|-------------|
| `cross_lingual_retrieval.jsonl` | 12.1 | 20 Chinese queries over English papers |
| `table_numeric_qa.jsonl` | 12.2 | Table numeric answers with expected values |
| `figure_linkage_spotcheck.jsonl` | 12.3 | Expected figure labels per query |
| `ragas_qa.jsonl` | 12.5 | 8 cases for faithfulness / answer relevancy |

## Install eval extras

```powershell
cd backend
pip install -e ".[eval]"
```

Includes: `torch`, `transformers`, `pypdfium2` (CPU CLIP ablation).

Optional RAGAS library (may fail on Python 3.14):

```powershell
pip install -e ".[ragas]"
```

If `ragas` is unavailable, `--suite ragas` falls back to DeepSeek LLM judge with the same metrics.

## Run

```powershell
# Requires .env with SILICONFLOW_API_KEY and indexed papers (upload + wait for ready)
cd backend
pip install -e ".[dev]"

py -3.14 ../scripts/run_eval.py --suite retrieval
py -3.14 ../scripts/run_eval.py --suite table-qa
py -3.14 ../scripts/run_eval.py --suite figure-linkage
py -3.14 ../scripts/run_eval.py --suite llm-comparison

# RAGAS / LLM-judge generation quality (DEEPSEEK_API_KEY)
py -3.14 ../scripts/run_eval.py --suite ragas
py -3.14 ../scripts/run_eval.py --suite ragas --limit 3

# Parse vs CLIP visual retrieval ablation
py -3.14 ../scripts/index_clip_pages.py
py -3.14 ../scripts/run_eval.py --suite retrieval-ablation
```

Results append to `docs/eval/results.json`.

Human-readable reports:

- `docs/eval/llm-comparison.md`
- `docs/eval/retrieval-ablation.md`

## Paper mapping

Eval rows use `arxiv_id` (e.g. `1706.03762`). After upload, set `paper_id` in `docs/eval/paper_map.json` (gitignored) or run:

```powershell
C:\Python314\python.exe scripts/prepare_eval.py
```

Example `paper_map.json`:

```json
{
  "1706.03762": "uuid-from-upload-api"
}
```

## RAGAS suite

1. Runs `run_rag` on each `ragas_qa.jsonl` case.
2. Builds contexts from top-5 retrieved chunks.
3. Scores **faithfulness** and **answer_relevancy**.
4. Uses `ragas` when installed; otherwise falls back to DeepSeek LLM judge (same metrics).

## Retrieval ablation

| Route | Mechanism |
|-------|-----------|
| **Parse** | bge-m3 chunk retrieval (existing pipeline) |
| **Visual** | CLIP ViT-B/32 page embeddings → top-K pages → chunks/figures on those pages |

Index pages first: `scripts/index_clip_pages.py` (CPU, no GPU required).
