# Retrieval Ablation: Parse vs CLIP Visual

Generated: 2026-06-06T12:30:35.053172+00:00

## Cross-lingual keyword recall

| Route | Recall@5 | Recall@25 |
|-------|----------|-----------|
| Parse (bge-m3 chunk) | 95.0% | 100.0% |
| Visual (CLIP page → chunk) | 90.0% | 100.0% |

## Figure linkage Hit@5

| Route | Hit@5 |
|-------|-------|
| Parse (chunk + linker) | 60.0% |
| Visual (CLIP page → figures) | 40.0% |

## Notes
- Visual route requires `scripts/index_clip_pages.py` (CPU CLIP index).
- Fair comparison: same papers, same queries; visual uses page-level retrieval then page chunks/figures.