## Why

Graduate students reading academic papers need more than text summaries—they need verifiable answers backed by page citations, structured table data, and relevant figures. Existing text-only RAG systems lose table precision during PDF extraction and cannot surface figure evidence, making academic Q&A untrustworthy. MultiModeRAG addresses this with accuracy-first structured ingestion and grounded multimodal retrieval for a personal paper library.

## What Changes

- Introduce a single-user personal paper library with PDF upload and async indexing
- Build a structured PDF ingestion pipeline: section-aware text chunks, tables as JSON `{headers, rows}`, figures as image assets with caption and bounding box
- Implement cross-lingual RAG (Chinese/English queries over English papers) with vector recall, reranking, and strict citation grounding
- Deliver Q&A in single-paper and library-wide scopes with figure thumbnail panel below answers
- Add in-app PDF viewer (pdf.js) with page jump and bbox highlight on citation or figure click
- Integrate domestic cloud APIs: SiliconFlow (bge-m3 embedding, bge-reranker), Aliyun OSS (file storage)
- Support user-selectable LLM provider: **DeepSeek-V3** or **Qwen-Max**
- Provide bilingual UI (Chinese/English) and configurable settings

## Capabilities

### New Capabilities

- `paper-library`: Personal paper collection—upload, list, delete, tags, parse status, metadata
- `paper-ingestion`: PDF parsing, table/figure extraction, chunk indexing, OSS storage, async job lifecycle
- `rag-qa`: Cross-lingual retrieval, rerank, grounded answer generation with structured citations and figure linkage
- `pdf-viewer`: In-app PDF rendering, citation-driven page navigation, bbox overlay highlight
- `llm-provider`: Configurable LLM backend switching between DeepSeek-V3 and Qwen-Max via unified adapter

### Modified Capabilities

(none—greenfield project)

## Impact

- **New codebase**: FastAPI backend, web frontend, SQLite metadata, Qdrant vectors, OSS integration
- **External APIs**: DeepSeek, DashScope (Qwen-Max), SiliconFlow (embedding/rerank), Aliyun OSS
- **Parsing dependency**: MinerU or Docling (self-hosted, selected via spike)
- **No breaking changes**: greenfield initial implementation
