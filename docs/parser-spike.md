# Parser Spike Results

> Status: **Pending** — run benchmark before production indexing.

## Acceptance Thresholds

- Table cell accuracy ≥ 90%
- Figure recall ≥ 95%
- Section ordering correct on dual-column papers

## Candidates

| Parser | Table accuracy | Figure recall | Bbox quality | Section order |
|--------|----------------|---------------|--------------|---------------|
| Docling | TBD | TBD | TBD | TBD |
| MinerU | TBD | TBD | TBD | TBD |

## Winner

TBD — set `PARSER=docling` or `PARSER=mineru` in `.env` after spike.

## Interim

Development uses `StubParser` via `DoclingParser` wrapper until real integration lands.
Place benchmark PDFs in `docs/fixtures/papers/` and record scores here.
