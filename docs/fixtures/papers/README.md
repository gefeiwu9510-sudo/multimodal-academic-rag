# Benchmark PDFs (Parser Spike)

Open-access arXiv papers for MinerU vs Docling comparison. Traits cover dual-column layout, multi-figure pages, and complex tables.

## Download

```powershell
# From repo root
py -3.14 scripts/fetch_benchmark_pdfs.py
```

PDFs are gitignored (large binaries). `manifest.json` lists expected files.

## Manual scoring (2.2)

After `scripts/parser_spike.py`, fill human scores in [`docs/parser-spike.md`](../../parser-spike.md):

| Metric | How to score |
|--------|----------------|
| Table cell accuracy | Sample 3 tables per PDF; % cells matching PDF |
| Figure recall | % figure labels with bbox + caption |
| Bbox quality | Visual check on 5 random figures |
| Section order | Reading order matches PDF on dual-column papers |
