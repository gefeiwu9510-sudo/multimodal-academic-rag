## Context

MultiModeRAG is a greenfield project targeting graduate students who read academic papers individually and maintain a personal PDF library. Users upload PDFs, ask questions in Chinese or English, and expect grounded answers with page citations, structured table references, and relevant figure thumbnails. Accuracy is prioritized over indexing speed and API cost.

The system is single-user (no multi-tenancy), deployed with domestic cloud APIs, and uses self-hosted PDF parsing for layout fidelity. Tables and figures are treated differently: tables become structured JSON text chunks; figures become image assets linked via captions and in-text mentions.

## Goals / Non-Goals

**Goals:**

- High-quality PDF ingestion: section-aware text, JSON tables, figure crops with bbox
- Cross-lingual retrieval (CN query → EN paper content) with reranking
- Grounded Q&A with structured citation JSON (page, section, table/figure label)
- Figure thumbnail panel driven by retrieval (not LLM hallucination)
- In-app PDF viewer with page jump and bbox highlight
- User-selectable LLM: DeepSeek-V3 or Qwen-Max
- Personal paper library with tags and parse status

**Non-Goals:**

- Multi-user auth or collaboration
- VLM-based chart reading (v1 uses text RAG + figure display)
- Scanned PDF / heavy OCR
- Zotero/BibTeX import
- Full-paper auto-translation
- Cloud-hosted vector DB (local Qdrant suffices for v1)

## Decisions

### 1. Architecture: FastAPI backend + web frontend

**Choice:** FastAPI (Python) backend, React/Next.js frontend, Docker Compose deployment.

**Rationale:** Python ecosystem dominates RAG and PDF tooling. FastAPI gives async job support for indexing. Frontend separated for pdf.js integration.

**Alternatives considered:** Gradio-only (too limited for split PDF/chat layout); full Node backend (weaker PDF/RAG libs).

### 2. PDF parsing: MinerU or Docling (spike before lock-in)

**Choice:** Run a parser spike on 5–10 representative PDFs; select MinerU or Docling based on table accuracy, figure bbox quality, and section ordering.

**Rationale:** Parsing quality is the primary accuracy lever. PyMuPDF plain text extraction fails on dual-column and floating figures.

**Alternatives considered:** GROBID (strong metadata, weaker figure bbox); page-level ColPali embedding (coarse granularity, poor for table numbers).

### 3. Table format: JSON `{headers, rows}` canonical, Markdown for RAG context

**Choice:** Store tables as JSON with optional `meta.merged_cells`, `meta.warnings`, `parse_confidence`. Convert to Markdown only when building LLM context.

**Rationale:** JSON preserves structure for UI rendering and programmatic citation; Markdown is LLM-friendly for numeric QA.

### 4. Figure handling: image assets + metadata index

**Choice:** Extract figure crops with caption, page, normalized bbox `[x0,y0,x1,y1]`, thumbnail. Index caption text; link figures to text chunks via regex label extraction (`Figure 3`, `Fig. 3`).

**Rationale:** User expectation is L2 (show thumbnails + page links), not deep VLM chart reasoning. Retrieval-driven display avoids multimodal token cost.

### 5. Retrieval stack: bge-m3 + bge-reranker-v2-m3

**Choice:** SiliconFlow API for embedding (bge-m3) and reranking (bge-reranker-v2-m3). Recall top-25, rerank to top-5. Optional BM25 hybrid for table numbers and proper nouns.

**Rationale:** bge-m3 excels at cross-lingual retrieval. Reranking yields higher precision than embedding upgrades alone.

**Alternatives considered:** DashScope embedding-only (single vendor, slightly weaker cross-lingual in practice for academic text).

### 6. Generation: text-only LLM with structured JSON output

**Choice:** DeepSeek-V3 (`deepseek-chat`) or Qwen-Max via OpenAI-compatible adapter. Temperature 0–0.2. Output schema: `{answer, citations[], figure_ids[]}`.

**Rationale:** Tables supply numeric context as text; figures displayed by retrieval pipeline. Strong models improve grounding adherence.

### 7. LLM provider abstraction

**Choice:** `LLMClient` interface with provider config (`deepseek` | `dashscope`). User switches via settings UI or env. Separate API keys per provider. Same prompt and JSON schema for both.

**Rationale:** User requested choice between DeepSeek-V3 and Qwen-Max without code changes.

### 8. Storage layout

**Choice:**

| Layer | Technology |
|-------|------------|
| Metadata | SQLite (papers, chunks, figures, sessions) |
| Vectors | Qdrant (local, same Docker Compose) |
| Files | Aliyun OSS (PDF, figure PNG, thumbnails) |

**Rationale:** Single-user scale fits SQLite. OSS decouples file storage from app instance. Local Qdrant minimizes latency and cost.

### 9. Frontend PDF viewer: pdf.js

**Choice:** pdf.js with page navigation and absolute-positioned bbox overlay from normalized coordinates.

**Rationale:** Mature, well-documented. Citation click → `goToPage(n)` + highlight rectangle.

### 10. Indexing model: async background jobs

**Choice:** Upload returns immediately; indexing runs in background with status (`pending` → `processing` → `ready` | `failed` | `partial`). Accept 1–5 min per paper.

**Rationale:** Accuracy-first parsing is slow; async UX is acceptable for single-user upload flow.

## Risks / Trade-offs

| Risk | Mitigation |
|------|------------|
| PDF parser produces wrong table cells | Parser spike with acceptance thresholds; store `meta.warnings`; surface parse stats in UI |
| Figure-caption misalignment | Multi-signal figure linking; cap displayed figures at 5; manual correction UI deferred to v2 |
| Cross-lingual retrieval misses EN chunks for CN queries | bge-m3 + eval set of 20 queries; hybrid BM25 fallback |
| LLM hallucinates citations | Structured JSON output; prompt forbids unsourced claims; retrieval snapshot stored per message |
| Provider API outages | Adapter layer; document fallback procedure (switch provider in settings) |
| Merged table cells lose structure | JSON `merged_cells` metadata; lower retrieval weight when `parse_confidence` low |
| Indexing latency frustrates users | Progress indicator; parse quality summary on completion |

## Migration Plan

Greenfield—no migration. Deployment steps:

1. Docker Compose: API + Qdrant + frontend
2. Configure env: OSS credentials, DeepSeek key, DashScope key, SiliconFlow key
3. Run parser spike; set `PARSER=mineru|docling` in config
4. Smoke test: upload 1 PDF, verify chunks/tables/figures, ask 3 questions

Rollback: redeploy previous container image; SQLite and OSS data persist independently.

## Open Questions

1. **Parser winner:** Resolved by Phase 1 spike (MinerU vs Docling).
2. **Frontend framework:** Next.js vs Vite+React—decide at bootstrap; no architectural impact.
3. **BM25 hybrid:** Enable in v1 or add if vector-only recall insufficient on eval.
4. **Deploy target:** Local machine vs Aliyun ECS—config-only difference for v1.
