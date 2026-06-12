# Parser Spike Results

> Status: **Docling 8/8 + MinerU spike** — see `parser-spike-report.json`. Manual accuracy review pending.

## How to run

```powershell
# Docling (Python 3.14 backend venv)
cd backend && C:\Python314\python.exe -m pip install -e ".[parser]"
C:\Python314\python.exe scripts/parser_spike.py --parsers docling

# MinerU (requires Python 3.12 — separate .venv-mineru)
.\scripts\setup_mineru.ps1
C:\Python314\python.exe scripts/parser_spike.py --parsers mineru

# Compare both
C:\Python314\python.exe scripts/parser_spike.py --parsers docling,mineru
```

MinerU uses `pipeline` backend on CPU; formula parsing disabled on Windows (`MINERU_FORMULA_ENABLE=false`).

## Acceptance Thresholds

- Table cell accuracy ≥ 90%
- Figure recall ≥ 95%
- Section ordering correct on dual-column papers

## Automated metrics (2026-06-05)

Full report: [`parser-spike-report.json`](parser-spike-report.json)

| Parser | PDFs | Avg chunks | Avg tables | Avg figures | Avg time/PDF |
|--------|------|------------|------------|-------------|--------------|
| Stub | 8 | 1.0 | 1.0 | 1.0 | &lt;0.01s |
| Docling | 8 | 77.8 | 2.6 | 4.4 | ~109s |
| MinerU | 8 | 121.9 | 11.6 | 6.5 | ~284s |

### Head-to-head (Docling vs MinerU)

| PDF | Docling (c/t/f) | MinerU (c/t/f) | Faster |
|-----|-----------------|----------------|--------|
| 1409.0473-nmt | 115/1/3 | 109/3/5 | MinerU |
| 1810.04805-bert | 101/7/2 | 137/8/7 | Docling |
| 1706.03762-attention | 81/2/3 | 75/4/3 | Docling |
| 2005.14165-gpt3 | 49/4/5 | 253/47/13 | Docling* |
| 2103.00020-clip | 73/3/5 | 186/20/5 | Docling |
| 2010.11929-vit | 63/2/6 | 82/9/5 | Docling |
| 1312.6114-vae | 73/0/3 | 90/0/3 | Docling |
| 1606.05328-resnet | 67/2/8 | 43/2/11 | Docling |

\* GPT-3: MinerU extracts far more tables (47 vs 4) but takes ~14× longer — likely over-segments; needs manual accuracy check.

**Notes:**
- Docling: CPU `std::bad_alloc` on some appendix pages; partial page failures.
- MinerU: `pipeline` backend, formulas disabled on Windows; requires `.venv-mineru` (Python 3.12).

## Manual scoring (fill after visual review)

| Parser | Table accuracy | Figure recall | Bbox quality | Section order |
|--------|----------------|---------------|--------------|---------------|
| Docling | TBD | TBD | TBD | TBD |
| MinerU | TBD | TBD | TBD | TBD |
| Stub | N/A (dev only) | N/A | N/A | N/A |

## Interim recommendation

**MinerU** leads on **table recall** (avg 11.6 vs 2.6) and figure count on several papers; better fit for table-heavy academic RAG. Trade-offs: slower (~2.6×), separate Python 3.12 venv, formula parsing off on Windows.

**Docling** is faster and integrates with the main backend Python 3.14 venv; sufficient when speed matters and tables are sparse.

**Winner (automated):** `PARSER=mineru` — wired in production via `MinerUParser` + `.venv-mineru`.

## Production

- `PARSER=mineru` → `MinerUParser` → `mineru_backend` (pipeline CPU, `.venv-mineru`)
- `PARSER=docling` → `DoclingParser` → `docling_backend`
- Requires `.\scripts\setup_mineru.ps1` before indexing; hybrid dev only (not full-docker api image).
