# MultiModeRAG Plan 2 — RAG + LLM

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement cross-lingual retrieval, reranking, grounded answer generation with structured citations, figure linkage, and chat API with user-selectable DeepSeek-V3 or Qwen-Max.

**Architecture:** RAG pipeline orchestrates embed → recall (top-25) → rerank (top-5) → figure linker → LLM generation. LLM calls go through OpenAI-compatible adapter. Chat sessions persisted in SQLite with retrieval snapshots.

**Tech Stack:** FastAPI, httpx, SiliconFlow (bge-reranker-v2-m3), DeepSeek API, DashScope (Qwen-Max), pytest

**Depends on:** Plan 1 complete (Paper, Chunk, Figure models, Qdrant, embedding client)

**Specs:** `rag-qa`, `llm-provider`

---

## File Structure

```
backend/app/
├── schemas/
│   ├── chat.py              # ChatRequest, ChatResponse, Citation, RetrievalSnapshot
│   └── llm.py               # LLMProvider enum, AnswerJSON schema
├── api/
│   ├── chat.py              # POST /api/papers/{id}/chat, POST /api/library/chat
│   └── settings.py          # GET/PATCH /api/settings/llm
├── services/
│   ├── llm/
│   │   ├── base.py          # LLMClient Protocol
│   │   ├── deepseek.py
│   │   ├── dashscope.py
│   │   └── factory.py       # get_llm_client()
│   ├── rag/
│   │   ├── retriever.py     # vector recall + scope filter
│   │   ├── reranker.py      # bge-reranker-v2-m3
│   │   ├── figure_linker.py # mentioned_labels + caption match
│   │   ├── generator.py     # prompt + JSON parse
│   │   └── pipeline.py      # orchestrate full RAG
│   └── settings/
│       └── store.py         # read/write Settings table
└── tests/
    ├── test_llm_factory.py
    ├── test_reranker.py
    ├── test_retriever.py
    ├── test_figure_linker.py
    ├── test_generator.py
    ├── test_rag_pipeline.py
    ├── test_chat_api.py
    └── test_settings_api.py
```

---

### Task 1: LLM Schemas & Protocol

**Files:**
- Create: `backend/app/schemas/llm.py`
- Create: `backend/app/services/llm/base.py`
- Create: `backend/tests/test_llm_factory.py`

- [ ] **Step 1: Write failing test**

```python
# backend/tests/test_llm_factory.py
import pytest
from app.services.llm.factory import get_llm_client
from app.services.llm.base import LLMClient

def test_get_llm_client_returns_deepseek(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "deepseek")
    from app.config import settings
    settings.llm_provider = "deepseek"
    client = get_llm_client()
    assert isinstance(client, LLMClient)
    assert client.model == "deepseek-chat"

def test_get_llm_client_returns_qwen(monkeypatch):
    from app.config import settings
    settings.llm_provider = "dashscope"
    client = get_llm_client()
    assert client.model == "qwen-max"
```

- [ ] **Step 2: Run — expect FAIL**

Run: `pytest tests/test_llm_factory.py -v`

- [ ] **Step 3: Implement**

```python
# backend/app/schemas/llm.py
from enum import Enum
from pydantic import BaseModel, Field

class LLMProvider(str, Enum):
    DEEPSEEK = "deepseek"
    DASHSCOPE = "dashscope"

class Citation(BaseModel):
    ref_id: str
    type: str  # text | table | figure
    page: int
    label: str | None = None
    section: str | None = None
    paper_id: str | None = None
    paper_title: str | None = None

class AnswerJSON(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    figure_ids: list[str] = Field(default_factory=list)
```

```python
# backend/app/services/llm/base.py
from typing import Protocol

class LLMClient(Protocol):
    model: str

    async def chat_json(self, system: str, user: str) -> str:
        """Return raw JSON string from LLM."""
        ...
```

```python
# backend/app/services/llm/factory.py
from app.config import settings
from app.services.llm.deepseek import DeepSeekClient
from app.services.llm.dashscope import DashScopeClient

def get_llm_client():
    if settings.llm_provider == "dashscope":
        return DashScopeClient()
    return DeepSeekClient()
```

Add to `backend/app/config.py`:

```python
llm_provider: str = "deepseek"  # deepseek | dashscope
deepseek_base_url: str = "https://api.deepseek.com/v1"
deepseek_model: str = "deepseek-chat"
dashscope_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
dashscope_model: str = "qwen-max"
rerank_model: str = "BAAI/bge-reranker-v2-m3"
rerank_top_k_recall: int = 25
rerank_top_k_final: int = 5
```

- [ ] **Step 4–5: Run tests (will pass after Task 2), commit after Task 2**

---

### Task 2: DeepSeek & DashScope Clients

**Files:**
- Create: `backend/app/services/llm/deepseek.py`
- Create: `backend/app/services/llm/dashscope.py`
- Create: `backend/tests/test_llm_clients.py`

- [ ] **Step 1: Write failing test**

```python
# backend/tests/test_llm_clients.py
import httpx
import pytest
from app.services.llm.deepseek import DeepSeekClient

@pytest.mark.asyncio
async def test_deepseek_chat_json_returns_content(monkeypatch):
    async def mock_post(self, url, json=None, headers=None):
        class Resp:
            def raise_for_status(self): pass
            def json(self):
                return {"choices": [{"message": {"content": '{"answer":"hi","citations":[],"figure_ids":[]}'}}]}
        return Resp()
    monkeypatch.setattr(httpx.AsyncClient, "post", mock_post)
    client = DeepSeekClient()
    result = await client.chat_json("sys", "user")
    assert "answer" in result
```

- [ ] **Step 3: Implement both clients**

```python
# backend/app/services/llm/deepseek.py
import httpx
from app.config import settings

class DeepSeekClient:
    model = settings.deepseek_model

    async def chat_json(self, system: str, user: str) -> str:
        if not settings.deepseek_api_key:
            raise ValueError("DEEPSEEK_API_KEY is not configured")
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{settings.deepseek_base_url}/chat/completions",
                json={
                    "model": self.model,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                    "temperature": 0.1,
                    "response_format": {"type": "json_object"},
                },
                headers={"Authorization": f"Bearer {settings.deepseek_api_key}"},
                timeout=120.0,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
```

```python
# backend/app/services/llm/dashscope.py
import httpx
from app.config import settings

class DashScopeClient:
    model = settings.dashscope_model

    async def chat_json(self, system: str, user: str) -> str:
        if not settings.dashscope_api_key:
            raise ValueError("DASHSCOPE_API_KEY is not configured")
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{settings.dashscope_base_url}/chat/completions",
                json={
                    "model": self.model,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                    "temperature": 0.1,
                    "response_format": {"type": "json_object"},
                },
                headers={"Authorization": f"Bearer {settings.dashscope_api_key}"},
                timeout=120.0,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add DeepSeek and DashScope LLM clients"
```

---

### Task 3: Settings Store & API

**Files:**
- Create: `backend/app/services/settings/store.py`
- Create: `backend/app/api/settings.py`
- Create: `backend/tests/test_settings_api.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Write failing test**

```python
# backend/tests/test_settings_api.py
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import Base, engine

client = TestClient(app)

def setup_module():
    Base.metadata.create_all(bind=engine)

def test_get_llm_provider_defaults_to_deepseek():
    response = client.get("/api/settings/llm")
    assert response.status_code == 200
    assert response.json()["provider"] in ("deepseek", "dashscope")

def test_patch_llm_provider_persists():
    response = client.patch("/api/settings/llm", json={"provider": "dashscope"})
    assert response.status_code == 200
    assert response.json()["provider"] == "dashscope"
    assert client.get("/api/settings/llm").json()["provider"] == "dashscope"
```

- [ ] **Step 3: Implement**

```python
# backend/app/services/settings/store.py
from app.db.session import SessionLocal
from app.db.models import Settings

LLM_PROVIDER_KEY = "llm_provider"

def get_llm_provider() -> str:
    db = SessionLocal()
    row = db.query(Settings).filter_by(key=LLM_PROVIDER_KEY).first()
    db.close()
    return row.value if row else "deepseek"

def set_llm_provider(provider: str) -> str:
    db = SessionLocal()
    row = db.query(Settings).filter_by(key=LLM_PROVIDER_KEY).first()
    if row:
        row.value = provider
    else:
        db.add(Settings(key=LLM_PROVIDER_KEY, value=provider))
    db.commit()
    db.close()
    return provider
```

```python
# backend/app/api/settings.py
from fastapi import APIRouter
from pydantic import BaseModel
from app.services.settings.store import get_llm_provider, set_llm_provider

router = APIRouter(prefix="/api/settings", tags=["settings"])

class LLMSettingsResponse(BaseModel):
    provider: str

class LLMSettingsPatch(BaseModel):
    provider: str  # deepseek | dashscope

@router.get("/llm", response_model=LLMSettingsResponse)
def get_llm_settings():
    return {"provider": get_llm_provider()}

@router.patch("/llm", response_model=LLMSettingsResponse)
def patch_llm_settings(body: LLMSettingsPatch):
    if body.provider not in ("deepseek", "dashscope"):
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="provider must be deepseek or dashscope")
    return {"provider": set_llm_provider(body.provider)}
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add LLM provider settings API with persistence"
```

---

### Task 4: Reranker Client

**Files:**
- Create: `backend/app/services/rag/reranker.py`
- Create: `backend/tests/test_reranker.py`

- [ ] **Step 1: Write failing test**

```python
# backend/tests/test_reranker.py
import httpx
import pytest
from app.services.rag.reranker import rerank

@pytest.mark.asyncio
async def test_rerank_returns_top_k_in_order(monkeypatch):
    docs = [{"id": "a", "text": "doc a"}, {"id": "b", "text": "doc b"}, {"id": "c", "text": "doc c"}]

    async def mock_post(self, url, json=None, headers=None):
        class Resp:
            def raise_for_status(self): pass
            def json(self):
                return {"results": [{"index": 2, "relevance_score": 0.9},
                                    {"index": 0, "relevance_score": 0.7}]}
        return Resp()

    monkeypatch.setattr(httpx.AsyncClient, "post", mock_post)
    result = await rerank("query", docs, top_k=2)
    assert len(result) == 2
    assert result[0]["id"] == "c"
```

- [ ] **Step 3: Implement**

```python
# backend/app/services/rag/reranker.py
import httpx
from app.config import settings

async def rerank(query: str, documents: list[dict], top_k: int | None = None) -> list[dict]:
    if not documents:
        return []
    top_k = top_k or settings.rerank_top_k_final
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{settings.siliconflow_base_url}/rerank",
            json={
                "model": settings.rerank_model,
                "query": query,
                "documents": [d["text"] for d in documents],
                "top_n": top_k,
            },
            headers={"Authorization": f"Bearer {settings.siliconflow_api_key}"},
            timeout=60.0,
        )
        resp.raise_for_status()
        results = resp.json()["results"]
    ranked = []
    for r in results:
        ranked.append(documents[r["index"]])
    return ranked
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add SiliconFlow reranker client"
```

---

### Task 5: Retriever

**Files:**
- Create: `backend/app/services/rag/retriever.py`
- Create: `backend/tests/test_retriever.py`

- [ ] **Step 1: Write failing test**

```python
# backend/tests/test_retriever.py
from unittest.mock import patch, MagicMock
import pytest
from app.services.rag.retriever import retrieve_chunks

@pytest.mark.asyncio
async def test_retrieve_chunks_filters_by_paper_id():
    mock_hits = [MagicMock(payload={"chunk_id": "c1"}, score=0.9)]
    with patch("app.services.rag.retriever.embed_texts", return_value=[[0.1]*1024]), \
         patch("app.services.rag.retriever.VectorStore") as vs, \
         patch("app.services.rag.retriever.SessionLocal") as db:
        vs.return_value.search.return_value = mock_hits
        db.return_value.query.return_value.filter_by.return_value.all.return_value = []
        result = await retrieve_chunks("query", paper_id="p1")
    vs.return_value.search.assert_called_once()
    assert vs.return_value.search.call_args.kwargs.get("paper_id") == "p1" or \
           vs.return_value.search.call_args[1].get("paper_id") == "p1"
```

- [ ] **Step 3: Implement**

```python
# backend/app/services/rag/retriever.py
from app.services.embedding.siliconflow import embed_texts
from app.services.vector.qdrant import VectorStore
from app.db.session import SessionLocal
from app.db.models import Chunk
from app.config import settings

async def retrieve_chunks(query: str, paper_id: str | None = None) -> list[dict]:
    vector = (await embed_texts([query]))[0]
    hits = VectorStore().search(vector, limit=settings.rerank_top_k_recall, paper_id=paper_id)
    chunk_ids = [h.payload["chunk_id"] for h in hits]
    db = SessionLocal()
    chunks = db.query(Chunk).filter(Chunk.id.in_(chunk_ids)).all()
    db.close()
    chunk_map = {c.id: c for c in chunks}
    documents = []
    for hit in hits:
        cid = hit.payload["chunk_id"]
        chunk = chunk_map.get(cid)
        if not chunk:
            continue
        documents.append({
            "id": chunk.id,
            "paper_id": chunk.paper_id,
            "type": chunk.type.value,
            "text": chunk.text,
            "section": chunk.section,
            "page_start": chunk.page_start,
            "page_end": chunk.page_end,
            "mentioned_labels": chunk.mentioned_labels,
            "structured": chunk.structured,
            "score": hit.score,
        })
    return documents
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add scoped vector retriever"
```

---

### Task 6: Figure Linker

**Files:**
- Create: `backend/app/services/rag/figure_linker.py`
- Create: `backend/tests/test_figure_linker.py`

- [ ] **Step 1: Write failing test**

```python
# backend/tests/test_figure_linker.py
from unittest.mock import MagicMock
from app.services.rag.figure_linker import link_figures

def test_link_figures_from_mentioned_labels():
    chunks = [{"paper_id": "p1", "mentioned_labels": ["Figure 3", "Table 2"]}]
    fig3 = MagicMock(id="f3", label="Figure 3", paper_id="p1", caption="Results")
    fig5 = MagicMock(id="f5", label="Figure 5", paper_id="p1", caption="Architecture")
    db_figures = [fig3, fig5]
    result = link_figures(chunks, db_figures, query="What do results show?", top_k=5)
    ids = [f.id for f in result]
    assert "f3" in ids
    assert "f5" not in ids
```

- [ ] **Step 3: Implement**

```python
# backend/app/services/rag/figure_linker.py
MAX_FIGURES = 5

def link_figures(chunks: list[dict], figures: list, query: str, top_k: int = MAX_FIGURES) -> list:
    labels: set[str] = set()
    paper_ids: set[str] = set()
    for c in chunks:
        paper_ids.add(c["paper_id"])
        labels.update(c.get("mentioned_labels", []))
    figure_labels = {l for l in labels if l.lower().startswith("figure")}

    scored: list[tuple[float, object]] = []
    for fig in figures:
        if fig.paper_id not in paper_ids:
            continue
        score = 0.0
        if fig.label in figure_labels:
            score += 10.0
        if fig.caption and any(word in fig.caption.lower() for word in query.lower().split()[:5]):
            score += 1.0
        if score > 0:
            scored.append((score, fig))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [f for _, f in scored[:top_k]]
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add figure linker from chunk labels"
```

---

### Task 7: Generator (Prompt + JSON Parse)

**Files:**
- Create: `backend/app/services/rag/generator.py`
- Create: `backend/tests/test_generator.py`

- [ ] **Step 1: Write failing test**

```python
# backend/tests/test_generator.py
import json
import pytest
from unittest.mock import AsyncMock, patch
from app.services.rag.generator import generate_answer
from app.schemas.llm import AnswerJSON

@pytest.mark.asyncio
async def test_generate_answer_parses_json():
    mock_json = json.dumps({
        "answer": "The BLEU score is 27.3.",
        "citations": [{"ref_id": "c1", "type": "table", "page": 6, "label": "Table 2"}],
        "figure_ids": ["f3"],
    })
    with patch("app.services.rag.generator.get_llm_client") as gc:
        gc.return_value.chat_json = AsyncMock(return_value=mock_json)
        result = await generate_answer("BLEU score?", [{"id": "c1", "text": "Table data"}], "en")
    assert isinstance(result, AnswerJSON)
    assert result.citations[0].label == "Table 2"
```

- [ ] **Step 3: Implement**

```python
# backend/app/services/rag/generator.py
import json
from app.services.llm.factory import get_llm_client
from app.schemas.llm import AnswerJSON

SYSTEM_PROMPT = """You are an academic paper assistant. Answer ONLY using the provided context.
If the answer is not in the context, say you cannot find it in the paper(s).
Respond in the same language as the user's question.
Output valid JSON with keys: answer (string), citations (array), figure_ids (array).
Each citation: ref_id, type (text|table|figure), page, label (optional), section (optional).
Do NOT invent citations."""

def _build_context(chunks: list[dict]) -> str:
    parts = []
    for c in chunks:
        header = f"[{c['id']}] p.{c['page_start']}"
        if c.get("section"):
            header += f" §{c['section']}"
        parts.append(f"{header}\n{c['text']}")
    return "\n\n---\n\n".join(parts)

async def generate_answer(query: str, chunks: list[dict], lang_hint: str = "auto") -> AnswerJSON:
    user = f"Context:\n{_build_context(chunks)}\n\nQuestion: {query}"
    raw = await get_llm_client().chat_json(SYSTEM_PROMPT, user)
    data = json.loads(raw)
    return AnswerJSON(**data)
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add grounded answer generator with JSON schema"
```

---

### Task 8: RAG Pipeline Orchestration

**Files:**
- Create: `backend/app/services/rag/pipeline.py`
- Create: `backend/tests/test_rag_pipeline.py`

- [ ] **Step 1: Write failing test**

```python
# backend/tests/test_rag_pipeline.py
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from app.services.rag.pipeline import run_rag

@pytest.mark.asyncio
async def test_run_rag_returns_answer_and_figure_ids():
    mock_chunks = [{"id": "c1", "paper_id": "p1", "text": "t", "page_start": 1,
                    "mentioned_labels": ["Figure 1"], "type": "text", "section": None, "score": 0.9}]
    mock_answer = MagicMock(answer="A", citations=[], figure_ids=["f1"])
    mock_snapshot = {"chunk_ids": ["c1"], "figure_ids": ["f1"]}

    with patch("app.services.rag.pipeline.retrieve_chunks", AsyncMock(return_value=mock_chunks)), \
         patch("app.services.rag.pipeline.rerank", AsyncMock(return_value=mock_chunks)), \
         patch("app.services.rag.pipeline.generate_answer", AsyncMock(return_value=mock_answer)), \
         patch("app.services.rag.pipeline.link_figures", return_value=[MagicMock(id="f1")]), \
         patch("app.services.rag.pipeline.SessionLocal") as db:
        db.return_value.query.return_value.filter.return_value.all.return_value = []
        result = await run_rag("question?", paper_id="p1")
    assert result["answer"] == "A"
    assert "retrieval_snapshot" in result
```

- [ ] **Step 3: Implement**

```python
# backend/app/services/rag/pipeline.py
from app.services.rag.retriever import retrieve_chunks
from app.services.rag.reranker import rerank
from app.services.rag.figure_linker import link_figures
from app.services.rag.generator import generate_answer
from app.db.session import SessionLocal
from app.db.models import Figure, Paper

async def run_rag(query: str, paper_id: str | None = None, library_mode: bool = False) -> dict:
    candidates = await retrieve_chunks(query, paper_id=paper_id if not library_mode else None)
    ranked = await rerank(query, candidates)
    db = SessionLocal()
    paper_ids = {c["paper_id"] for c in ranked}
    figures = db.query(Figure).filter(Figure.paper_id.in_(paper_ids)).all() if paper_ids else []
    papers = {p.id: p for p in db.query(Paper).filter(Paper.id.in_(paper_ids)).all()}
    db.close()

    linked = link_figures(ranked, figures, query)
    figure_ids = [f.id for f in linked]

    answer = await generate_answer(query, ranked)
    answer.figure_ids = figure_ids  # retrieval-driven, override LLM figure_ids

    citations = []
    for c in answer.citations:
        cit = c.model_dump()
        if library_mode and c.ref_id:
            chunk = next((x for x in ranked if x["id"] == c.ref_id), None)
            if chunk:
                paper = papers.get(chunk["paper_id"])
                cit["paper_id"] = chunk["paper_id"]
                cit["paper_title"] = paper.title if paper else None
        citations.append(cit)

    snapshot = {
        "chunk_ids": [c["id"] for c in ranked],
        "chunk_scores": [c.get("score") for c in ranked],
        "figure_ids": figure_ids,
    }
    return {
        "answer": answer.answer,
        "citations": citations,
        "figure_ids": figure_ids,
        "retrieval_snapshot": snapshot,
    }
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add RAG pipeline orchestration"
```

---

### Task 9: Chat Session Models & API

**Files:**
- Modify: `backend/app/db/models.py` (add ChatSession, Message)
- Create: `backend/app/schemas/chat.py`
- Create: `backend/app/api/chat.py`
- Create: `backend/tests/test_chat_api.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Add models**

```python
# Add to backend/app/db/models.py
class ChatSession(Base):
    __tablename__ = "chat_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    scope: Mapped[str] = mapped_column(String(32))  # paper | library
    paper_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    messages: Mapped[list["Message"]] = relationship(back_populates="session", cascade="all, delete-orphan")

class Message(Base):
    __tablename__ = "messages"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("chat_sessions.id"))
    role: Mapped[str] = mapped_column(String(16))
    content: Mapped[str] = mapped_column(Text)
    citations: Mapped[list | None] = mapped_column(JSON, nullable=True)
    figure_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)
    retrieval_snapshot: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    session: Mapped["ChatSession"] = relationship(back_populates="messages")
```

- [ ] **Step 2: Write failing test**

```python
# backend/tests/test_chat_api.py
import uuid
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import Base, engine, SessionLocal
from app.db.models import Paper, ParseStatus

client = TestClient(app)

def setup_module():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    db.add(Paper(id="p1", title="Test", oss_pdf_key="k", status=ParseStatus.READY))
    db.commit()
    db.close()

def test_paper_chat_returns_answer():
    mock_result = {"answer": "42", "citations": [], "figure_ids": [], "retrieval_snapshot": {}}
    with patch("app.api.chat.run_rag", AsyncMock(return_value=mock_result)):
        response = client.post("/api/papers/p1/chat", json={"message": "What is the result?"})
    assert response.status_code == 200
    assert response.json()["answer"] == "42"
```

- [ ] **Step 3: Implement chat API**

```python
# backend/app/schemas/chat.py
from pydantic import BaseModel

class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None

class ChatResponse(BaseModel):
    session_id: str
    answer: str
    citations: list
    figure_ids: list
    figures: list  # enriched with thumb URLs — populated in handler
```

```python
# backend/app/api/chat.py
import uuid
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import Paper, ChatSession, Message, Figure, ParseStatus
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.rag.pipeline import run_rag
from app.services.storage.oss import OSSStorage

router = APIRouter(tags=["chat"])

@router.post("/api/papers/{paper_id}/chat", response_model=ChatResponse)
async def paper_chat(paper_id: str, body: ChatRequest, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    if paper.status not in (ParseStatus.READY, ParseStatus.PARTIAL):
        raise HTTPException(status_code=409, detail="Paper is not ready for Q&A")
    session = _get_or_create_session(db, body.session_id, scope="paper", paper_id=paper_id)
    db.add(Message(id=str(uuid.uuid4()), session_id=session.id, role="user", content=body.message))
    result = await run_rag(body.message, paper_id=paper_id, library_mode=False)
    figures = _enrich_figures(db, result["figure_ids"])
    db.add(Message(
        id=str(uuid.uuid4()), session_id=session.id, role="assistant",
        content=result["answer"], citations=result["citations"],
        figure_ids=result["figure_ids"], retrieval_snapshot=result["retrieval_snapshot"],
    ))
    db.commit()
    return ChatResponse(session_id=session.id, answer=result["answer"],
                        citations=result["citations"], figure_ids=result["figure_ids"], figures=figures)

@router.post("/api/library/chat", response_model=ChatResponse)
async def library_chat(body: ChatRequest, db: Session = Depends(get_db)):
    session = _get_or_create_session(db, body.session_id, scope="library", paper_id=None)
    db.add(Message(id=str(uuid.uuid4()), session_id=session.id, role="user", content=body.message))
    result = await run_rag(body.message, library_mode=True)
    figures = _enrich_figures(db, result["figure_ids"])
    db.add(Message(
        id=str(uuid.uuid4()), session_id=session.id, role="assistant",
        content=result["answer"], citations=result["citations"],
        figure_ids=result["figure_ids"], retrieval_snapshot=result["retrieval_snapshot"],
    ))
    db.commit()
    return ChatResponse(session_id=session.id, answer=result["answer"],
                        citations=result["citations"], figure_ids=result["figure_ids"], figures=figures)

def _get_or_create_session(db, session_id, scope, paper_id):
    if session_id:
        s = db.query(ChatSession).filter_by(id=session_id).first()
        if s:
            return s
    s = ChatSession(id=str(uuid.uuid4()), scope=scope, paper_id=paper_id)
    db.add(s)
    db.flush()
    return s

def _enrich_figures(db, figure_ids):
    storage = OSSStorage()
    figs = db.query(Figure).filter(Figure.id.in_(figure_ids)).all() if figure_ids else []
    return [{"id": f.id, "label": f.label, "page": f.page, "bbox": f.bbox,
             "thumb_url": storage.signed_url(f.oss_thumb_key)} for f in figs]
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add single-paper and library chat API with retrieval snapshots"
```

---

### Task 10: Wire LLM Provider to Settings Store

**Files:**
- Modify: `backend/app/services/llm/factory.py`
- Modify: `backend/app/api/settings.py`

- [ ] **Step 1: Update factory to read from settings store**

```python
# backend/app/services/llm/factory.py
from app.services.settings.store import get_llm_provider
from app.services.llm.deepseek import DeepSeekClient
from app.services.llm.dashscope import DashScopeClient

def get_llm_client():
    provider = get_llm_provider()
    if provider == "dashscope":
        return DashScopeClient()
    return DeepSeekClient()
```

- [ ] **Step 2: Test provider switch affects client**

```python
def test_settings_change_updates_llm_client():
    from app.services.settings.store import set_llm_provider
    from app.services.llm.factory import get_llm_client
    set_llm_provider("dashscope")
    assert get_llm_client().model == "qwen-max"
    set_llm_provider("deepseek")
    assert get_llm_client().model == "deepseek-chat"
```

- [ ] **Step 3: Commit**

```bash
git commit -m "feat: wire LLM factory to persisted settings"
```

---

## Plan 2 Self-Review

| Spec requirement | Task |
|------------------|------|
| Single-paper scoped Q&A | Task 8, 9 |
| Library-wide Q&A | Task 8, 9 |
| Cross-lingual retrieval | Task 5 (bge-m3 from Plan 1) |
| Reranked retrieval top-25→5 | Task 4, 8 |
| Grounded generation | Task 7 |
| Structured citations | Task 7, 9 |
| Library citations include paper_title | Task 8 |
| Figure linkage (retrieval-driven) | Task 6, 8 |
| Bilingual response | Task 7 prompt |
| Retrieval audit snapshot | Task 8, 9 |
| Selectable DeepSeek/Qwen-Max | Task 1–3, 10 |
| Unified adapter | Task 1–2 |
| Separate API keys | Task 2 |
| Consistent JSON schema | Task 7 |
| Provider persistence | Task 3, 10 |

**Exit criteria:** `POST /api/papers/{id}/chat` and `POST /api/library/chat` return grounded answers with citations, figure_ids, enriched figure thumbs, and retrieval snapshots. LLM provider switchable via settings API.

**Next:** Plan 3 — Frontend (`2026-05-31-multimodal-academic-rag-plan3-frontend.md`)
