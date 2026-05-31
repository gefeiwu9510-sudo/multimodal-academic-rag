## 1. Project Bootstrap

- [x] 1.1 Initialize monorepo structure (`backend/`, `frontend/`, `docker-compose.yml`)
- [x] 1.2 Scaffold FastAPI backend with health endpoint and config loading from env
- [x] 1.3 Scaffold frontend (Next.js or Vite+React) with basic routing
- [x] 1.4 Add Docker Compose: Qdrant (default hybrid); optional `--profile full` for api+frontend
- [x] 1.5 Define env template (`.env.example`) for OSS, DeepSeek, DashScope, SiliconFlow keys

## 2. Parser Spike

- [ ] 2.1 Collect 5–10 benchmark PDFs (dual-column, multi-figure, complex tables)
- [ ] 2.2 Run MinerU and Docling on benchmark set; score text, table, figure, bbox accuracy
- [x] 2.3 Document parser selection and acceptance thresholds in `docs/parser-spike.md`

## 3. Data Model & Storage

- [x] 3.1 Define SQLite schema: Paper, Chunk, Figure, ChatSession, Message, Settings
- [x] 3.2 Implement table JSON schema v1 (`headers`, `rows`, `meta`) and Markdown converter
- [x] 3.3 Integrate Aliyun OSS client for PDF, figure crop, and thumbnail storage
- [x] 3.4 Set up Qdrant collection with chunk ID payload mapping

## 4. Paper Library API

- [x] 4.1 Implement PDF upload endpoint with validation and paper record creation
- [x] 4.2 Implement library list, detail, delete endpoints
- [x] 4.3 Implement tag add/remove endpoints
- [x] 4.4 Expose parse status and quality summary on paper detail

## 5. Ingestion Pipeline

- [x] 5.1 Implement async background job queue for indexing
- [x] 5.2 Integrate chosen parser: text chunks with section, page range, mentioned_labels
- [x] 5.3 Integrate parser table extraction → JSON records + table-type chunks
- [x] 5.4 Integrate parser figure extraction → OSS upload + figure records with bbox
- [x] 5.5 Embed chunks via SiliconFlow bge-m3 and upsert to Qdrant
- [x] 5.6 Update paper status lifecycle (`pending` → `processing` → `ready`|`partial`|`failed`)

## 6. LLM Provider Layer

- [x] 6.1 Implement OpenAI-compatible LLM adapter interface
- [x] 6.2 Implement DeepSeek provider (`deepseek-chat`)
- [x] 6.3 Implement DashScope Qwen-Max provider
- [x] 6.4 Implement settings persistence for provider selection
- [x] 6.5 Add missing API key error handling per provider

## 7. RAG Core

- [x] 7.1 Implement SiliconFlow embedding client (bge-m3)
- [x] 7.2 Implement vector recall (top-25) with paper_id scope filter
- [x] 7.3 Implement SiliconFlow reranker (bge-reranker-v2-m3) → top-5
- [x] 7.4 Implement figure linkage from chunk mentioned_labels and caption similarity
- [x] 7.5 Implement grounded generation prompt with structured JSON output schema
- [x] 7.6 Store retrieval snapshot on each assistant message

## 8. Chat API

- [x] 8.1 Implement single-paper chat endpoint (scoped retrieval)
- [x] 8.2 Implement library-wide chat endpoint (cross-paper retrieval, paper_title in citations)
- [x] 8.3 Implement chat session and message persistence
- [x] 8.4 Implement bilingual response language rule in system prompt

## 9. Frontend — Library

- [x] 9.1 Build library page: upload, paper list, parse status badges
- [x] 9.2 Build tag management UI on paper cards
- [x] 9.3 Build parse warning display for `partial` status papers

## 10. Frontend — Reader & PDF Viewer

- [x] 10.1 Build split reader layout (PDF left, chat right)
- [x] 10.2 Integrate pdf.js with page navigation
- [x] 10.3 Implement citation click → page jump
- [x] 10.4 Implement bbox overlay highlight for figure and table citations
- [x] 10.5 Build figure thumbnail panel below answers with page labels
- [x] 10.6 Wire figure thumbnail click → PDF jump + highlight

## 11. Frontend — Settings & i18n

- [x] 11.1 Build settings page: LLM provider toggle (DeepSeek-V3 | Qwen-Max)
- [x] 11.2 Add i18n support for Chinese and English UI strings

## 12. Quality & Evaluation

- [ ] 12.1 Create cross-lingual retrieval eval set (20 CN queries over EN papers)
- [ ] 12.2 Create table numeric QA eval set
- [ ] 12.3 Create figure linkage spot-check set
- [ ] 12.4 Run DeepSeek vs Qwen-Max comparison on eval set; document results
