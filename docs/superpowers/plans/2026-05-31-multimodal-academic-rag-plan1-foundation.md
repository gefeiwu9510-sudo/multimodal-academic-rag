# MultiModeRAG Plan 1 — Foundation + Ingestion

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bootstrap the monorepo and implement PDF upload, async ingestion, structured table/figure extraction, vector indexing, and paper library API.

**Architecture:** FastAPI backend with SQLite metadata, Qdrant vectors, Aliyun OSS for files. Parser adapter (MinerU/Docling) produces text chunks, JSON tables, figure assets. Background worker handles indexing lifecycle.

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy, Qdrant, oss2, httpx (SiliconFlow), pytest, Vite+React (scaffold only)

**Depends on:** OpenSpec change `multimodal-academic-rag` — specs `paper-library`, `paper-ingestion`

---

## File Structure

```
MultiModeRAG/
├── backend/
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── db/
│   │   │   ├── session.py
│   │   │   └── models.py
│   │   ├── schemas/
│   │   │   ├── paper.py
│   │   │   └── table.py
│   │   ├── api/
│   │   │   └── papers.py
│   │   ├── services/
│   │   │   ├── storage/oss.py
│   │   │   ├── vector/qdrant.py
│   │   │   ├── embedding/siliconflow.py
│   │   │   ├── parsing/base.py
│   │   │   ├── parsing/docling_parser.py
│   │   │   ├── table/markdown.py
│   │   │   ├── labels/extract.py
│   │   │   └── ingestion/worker.py
│   │   └── jobs/queue.py
│   └── tests/
│       ├── conftest.py
│       ├── test_health.py
│       ├── test_models.py
│       ├── test_table_markdown.py
│       ├── test_labels_extract.py
│       ├── test_oss.py
│       ├── test_papers_api.py
│       └── test_ingestion_worker.py
├── frontend/                  # scaffold only — Plan 3 builds UI
├── docker-compose.yml
├── .env.example
└── docs/parser-spike.md
```

---

### Task 1: Monorepo Bootstrap

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/Dockerfile`
- Create: `backend/app/main.py`
- Create: `backend/app/config.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_health.py`
- Create: `docker-compose.yml`
- Create: `.env.example`

- [ ] **Step 1: Write the failing test**

```python
# backend/tests/test_health.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && pip install -e ".[dev]" && pytest tests/test_health.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app'`

- [ ] **Step 3: Write minimal implementation**

```toml
# backend/pyproject.toml
[project]
name = "multimode-rag-backend"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "fastapi>=0.115",
  "uvicorn[standard]>=0.32",
  "pydantic-settings>=2.6",
  "sqlalchemy>=2.0",
  "httpx>=0.28",
  "python-multipart>=0.0.12",
  "oss2>=2.19",
  "qdrant-client>=1.12",
]

[project.optional-dependencies]
dev = ["pytest>=8.0", "pytest-asyncio>=0.24"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
asyncio_mode = "auto"
```

```python
# backend/app/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./data/multimode.db"
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "paper_chunks"

    oss_endpoint: str = ""
    oss_bucket: str = ""
    oss_access_key_id: str = ""
    oss_access_key_secret: str = ""

    siliconflow_api_key: str = ""
    siliconflow_base_url: str = "https://api.siliconflow.cn/v1"
    embedding_model: str = "BAAI/bge-m3"

    deepseek_api_key: str = ""
    dashscope_api_key: str = ""

    parser: str = "docling"

settings = Settings()
```

```python
# backend/app/main.py
from fastapi import FastAPI

app = FastAPI(title="MultiModeRAG")

@app.get("/health")
def health():
    return {"status": "ok"}
```

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir -e .
COPY app ./app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```yaml
# docker-compose.yml
services:
  qdrant:
    image: qdrant/qdrant:v1.12.5
    ports:
      - "6333:6333"
    volumes:
      - qdrant_data:/qdrant/storage

  api:
    build: ./backend
    ports:
      - "8000:8000"
    env_file: .env
    volumes:
      - ./backend:/app
      - api_data:/app/data
    depends_on:
      - qdrant
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

volumes:
  qdrant_data:
  api_data:
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_health.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/ docker-compose.yml .env.example
git commit -m "feat: bootstrap FastAPI backend with health endpoint"
```

---

### Task 2: SQLite Data Models

**Files:**
- Create: `backend/app/db/session.py`
- Create: `backend/app/db/models.py`
- Create: `backend/tests/test_models.py`

- [ ] **Step 1: Write the failing test**

```python
# backend/tests/test_models.py
import uuid
from app.db.session import Base, engine, SessionLocal
from app.db.models import Paper, ParseStatus

def test_create_paper_with_pending_status():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    paper = Paper(
        id=str(uuid.uuid4()),
        title="Attention Is All You Need",
        oss_pdf_key="papers/test.pdf",
        status=ParseStatus.PENDING,
    )
    db.add(paper)
    db.commit()
    fetched = db.query(Paper).filter_by(title="Attention Is All You Need").one()
    assert fetched.status == ParseStatus.PENDING
    db.close()
```

- [ ] **Step 2: Run test — expect FAIL**

Run: `pytest tests/test_models.py -v`

- [ ] **Step 3: Implement models**

```python
# backend/app/db/models.py
import enum
from datetime import datetime
from sqlalchemy import String, Text, DateTime, ForeignKey, JSON, Enum, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.session import Base

class ParseStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    PARTIAL = "partial"
    FAILED = "failed"

class ChunkType(str, enum.Enum):
    TEXT = "text"
    TABLE = "table"

class Paper(Base):
    __tablename__ = "papers"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(512), default="Untitled")
    oss_pdf_key: Mapped[str] = mapped_column(String(1024))
    status: Mapped[ParseStatus] = mapped_column(Enum(ParseStatus), default=ParseStatus.PENDING)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    parse_stats: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    parse_warnings: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    chunks: Mapped[list["Chunk"]] = relationship(back_populates="paper", cascade="all, delete-orphan")
    figures: Mapped[list["Figure"]] = relationship(back_populates="paper", cascade="all, delete-orphan")

class Chunk(Base):
    __tablename__ = "chunks"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    paper_id: Mapped[str] = mapped_column(ForeignKey("papers.id"))
    type: Mapped[ChunkType] = mapped_column(Enum(ChunkType))
    section: Mapped[str | None] = mapped_column(String(256), nullable=True)
    page_start: Mapped[int] = mapped_column(Integer)
    page_end: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    structured: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    mentioned_labels: Mapped[list] = mapped_column(JSON, default=list)
    embedding_text: Mapped[str] = mapped_column(Text)
    paper: Mapped["Paper"] = relationship(back_populates="chunks")

class Figure(Base):
    __tablename__ = "figures"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    paper_id: Mapped[str] = mapped_column(ForeignKey("papers.id"))
    label: Mapped[str] = mapped_column(String(64))
    caption: Mapped[str] = mapped_column(Text, default="")
    page: Mapped[int] = mapped_column(Integer)
    bbox: Mapped[list] = mapped_column(JSON)
    oss_image_key: Mapped[str] = mapped_column(String(1024))
    oss_thumb_key: Mapped[str] = mapped_column(String(1024))
    paper: Mapped["Paper"] = relationship(back_populates="figures")

class Settings(Base):
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(256))
```

```python
# backend/app/db/session.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import settings

class Base(DeclarativeBase):
    pass

engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 4: Run test — expect PASS**

- [ ] **Step 5: Commit**

```bash
git commit -m "feat: add SQLite models for Paper, Chunk, Figure, Settings"
```

---

### Task 3: Table JSON → Markdown Converter

**Files:**
- Create: `backend/app/schemas/table.py`
- Create: `backend/app/services/table/markdown.py`
- Create: `backend/tests/test_table_markdown.py`

- [ ] **Step 1: Write failing test**

```python
# backend/tests/test_table_markdown.py
from app.services.table.markdown import table_to_markdown

def test_table_to_markdown_renders_headers_and_rows():
    table = {
        "label": "Table 2",
        "caption": "Comparison with baselines",
        "page": 6,
        "headers": [["Method", "BLEU"], ["", "En-De"]],
        "rows": [["Transformer", "27.3"], ["ConvS2S", "25.2"]],
    }
    md = table_to_markdown(table)
    assert "[Table 2, p.6]" in md
    assert "Comparison with baselines" in md
    assert "| Method | BLEU |" in md
    assert "| Transformer | 27.3 |" in md
```

- [ ] **Step 2: Run — expect FAIL**

- [ ] **Step 3: Implement**

```python
# backend/app/schemas/table.py
from pydantic import BaseModel, Field

class TableMeta(BaseModel):
    header_rows: int = 1
    merged_cells: list[dict] = Field(default_factory=list)
    parse_confidence: float = 1.0
    warnings: list[str] = Field(default_factory=list)

class TableJSON(BaseModel):
    label: str
    caption: str = ""
    page: int
    bbox: list[float] = Field(default_factory=list)
    headers: list[list[str]]
    rows: list[list[str]]
    meta: TableMeta = Field(default_factory=TableMeta)
```

```python
# backend/app/services/table/markdown.py
def _flatten_header(headers: list[list[str]]) -> list[str]:
    if not headers:
        return []
    if len(headers) == 1:
        return headers[0]
    top, bottom = headers[0], headers[1]
    result = []
    bi = 0
    for cell in top:
        if cell:
            sub = bottom[bi] if bi < len(bottom) else ""
            result.append(f"{cell} {sub}".strip() if sub else cell)
            bi += 1
        else:
            sub = bottom[bi] if bi < len(bottom) else ""
            result.append(sub)
            bi += 1
    return result

def table_to_markdown(table: dict) -> str:
    label = table.get("label", "Table")
    page = table.get("page", "?")
    caption = table.get("caption", "")
    headers = _flatten_header(table.get("headers", []))
    rows = table.get("rows", [])

    lines = [f"[{label}, p.{page}] {caption}".strip(), ""]
    if headers:
        lines.append("| " + " | ".join(headers) + " |")
        lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines)
```

- [ ] **Step 4: Run — expect PASS**

- [ ] **Step 5: Commit**

```bash
git commit -m "feat: add TableJSON schema and markdown converter"
```

---

### Task 4: Mentioned Labels Extractor

**Files:**
- Create: `backend/app/services/labels/extract.py`
- Create: `backend/tests/test_labels_extract.py`

- [ ] **Step 1: Write failing test**

```python
# backend/tests/test_labels_extract.py
from app.services.labels.extract import extract_mentioned_labels

def test_extract_figure_and_table_labels():
    text = "Results in Figure 3 and Table 2 show improvement. See Fig. 4."
    labels = extract_mentioned_labels(text)
    assert "Figure 3" in labels
    assert "Table 2" in labels
    assert "Figure 4" in labels
```

- [ ] **Step 3: Implement**

```python
# backend/app/services/labels/extract.py
import re

FIGURE_RE = re.compile(r"\b(?:Figure|Fig\.?)\s+(\d+)\b", re.IGNORECASE)
TABLE_RE = re.compile(r"\bTable\s+(\d+)\b", re.IGNORECASE)

def extract_mentioned_labels(text: str) -> list[str]:
    labels: set[str] = set()
    for m in FIGURE_RE.finditer(text):
        labels.add(f"Figure {m.group(1)}")
    for m in TABLE_RE.finditer(text):
        labels.add(f"Table {m.group(1)}")
    return sorted(labels)
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: extract Figure/Table labels from chunk text"
```

---

### Task 5: OSS Storage Client

**Files:**
- Create: `backend/app/services/storage/oss.py`
- Create: `backend/tests/test_oss.py`

- [ ] **Step 1: Write failing test**

```python
# backend/tests/test_oss.py
from unittest.mock import MagicMock, patch
from app.services.storage.oss import OSSStorage

def test_upload_bytes_returns_key():
    storage = OSSStorage()
    mock_bucket = MagicMock()
    with patch.object(storage, "_get_bucket", return_value=mock_bucket):
        key = storage.upload_bytes(b"pdf-content", "papers/abc.pdf", "application/pdf")
    assert key == "papers/abc.pdf"
    mock_bucket.put_object.assert_called_once()
```

- [ ] **Step 3: Implement**

```python
# backend/app/services/storage/oss.py
import oss2
from app.config import settings

class OSSStorage:
    def _get_bucket(self) -> oss2.Bucket:
        auth = oss2.Auth(settings.oss_access_key_id, settings.oss_access_key_secret)
        return oss2.Bucket(auth, settings.oss_endpoint, settings.oss_bucket)

    def upload_bytes(self, data: bytes, key: str, content_type: str) -> str:
        bucket = self._get_bucket()
        bucket.put_object(key, data, headers={"Content-Type": content_type})
        return key

    def download_bytes(self, key: str) -> bytes:
        bucket = self._get_bucket()
        return bucket.get_object(key).read()

    def delete(self, key: str) -> None:
        bucket = self._get_bucket()
        bucket.delete_object(key)

    def signed_url(self, key: str, expires: int = 3600) -> str:
        bucket = self._get_bucket()
        return bucket.sign_url("GET", key, expires)
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add Aliyun OSS storage client"
```

---

### Task 6: Qdrant + Embedding Clients

**Files:**
- Create: `backend/app/services/vector/qdrant.py`
- Create: `backend/app/services/embedding/siliconflow.py`
- Create: `backend/tests/test_embedding.py`
- Create: `backend/tests/test_qdrant.py`

- [ ] **Step 1: Write failing embedding test**

```python
# backend/tests/test_embedding.py
import httpx
import pytest
from app.services.embedding.siliconflow import embed_texts

@pytest.mark.asyncio
async def test_embed_texts_returns_vectors(monkeypatch):
    async def mock_post(self, url, json=None, headers=None):
        class Resp:
            def raise_for_status(self): pass
            def json(self):
                n = len(json["input"])
                return {"data": [{"embedding": [0.1, 0.2, 0.3]}] * n}
        return Resp()

    monkeypatch.setattr(httpx.AsyncClient, "post", mock_post)
    vectors = await embed_texts(["hello"])
    assert len(vectors) == 1
    assert len(vectors[0]) == 3
```

- [ ] **Step 3: Implement embedding client**

```python
# backend/app/services/embedding/siliconflow.py
import httpx
from app.config import settings

async def embed_texts(texts: list[str]) -> list[list[float]]:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{settings.siliconflow_base_url}/embeddings",
            json={"model": settings.embedding_model, "input": texts},
            headers={"Authorization": f"Bearer {settings.siliconflow_api_key}"},
            timeout=60.0,
        )
        response.raise_for_status()
        data = response.json()["data"]
        return [item["embedding"] for item in data]
```

- [ ] **Step 3b: Implement Qdrant service**

```python
# backend/app/services/vector/qdrant.py
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from app.config import settings

VECTOR_SIZE = 1024  # bge-m3 dimension

class VectorStore:
    def __init__(self):
        self.client = QdrantClient(url=settings.qdrant_url)
        self.collection = settings.qdrant_collection

    def ensure_collection(self):
        names = [c.name for c in self.client.get_collections().collections]
        if self.collection not in names:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
            )

    def upsert(self, points: list[PointStruct]):
        self.ensure_collection()
        self.client.upsert(collection_name=self.collection, points=points)

    def search(self, vector: list[float], limit: int = 25, paper_id: str | None = None):
        query_filter = None
        if paper_id:
            query_filter = Filter(must=[FieldCondition(key="paper_id", match=MatchValue(value=paper_id))])
        return self.client.search(
            collection_name=self.collection,
            query_vector=vector,
            limit=limit,
            query_filter=query_filter,
        )

    def delete_by_paper(self, paper_id: str):
        self.client.delete(
            collection_name=self.collection,
            points_selector=Filter(must=[FieldCondition(key="paper_id", match=MatchValue(value=paper_id))]),
        )
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add SiliconFlow embedding and Qdrant vector store"
```

---

### Task 7: Paper Upload & Library API

**Files:**
- Create: `backend/app/schemas/paper.py`
- Create: `backend/app/api/papers.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_papers_api.py`

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_papers_api.py
import io
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import Base, engine

client = TestClient(app)

def setup_module():
    Base.metadata.create_all(bind=engine)

def test_upload_pdf_returns_paper_id_and_pending_status():
    mock_storage = MagicMock()
    mock_storage.upload_bytes.return_value = "papers/test.pdf"
    with patch("app.api.papers.OSSStorage", return_value=mock_storage):
        response = client.post(
            "/api/papers/upload",
            files={"file": ("test.pdf", io.BytesIO(b"%PDF-1.4 content"), "application/pdf")},
        )
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["status"] == "pending"

def test_upload_non_pdf_rejected():
    response = client.post(
        "/api/papers/upload",
        files={"file": ("test.txt", io.BytesIO(b"hello"), "text/plain")},
    )
    assert response.status_code == 400
    assert "PDF" in response.json()["detail"]
```

- [ ] **Step 3: Implement papers API**

```python
# backend/app/schemas/paper.py
from pydantic import BaseModel
from datetime import datetime

class PaperResponse(BaseModel):
    id: str
    title: str
    status: str
    tags: list[str]
    parse_stats: dict | None
    parse_warnings: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}

class TagRequest(BaseModel):
    tag: str
```

```python
# backend/app/api/papers.py
import uuid
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.db.models import Paper, ParseStatus
from app.schemas.paper import PaperResponse, TagRequest
from app.services.storage.oss import OSSStorage
from app.services.ingestion.worker import run_indexing

router = APIRouter(prefix="/api/papers", tags=["papers"])

@router.post("/upload", status_code=201)
async def upload_paper(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")
    content = await file.read()
    paper_id = str(uuid.uuid4())
    oss_key = f"papers/{paper_id}.pdf"
    storage = OSSStorage()
    storage.upload_bytes(content, oss_key, "application/pdf")
    paper = Paper(id=paper_id, title=file.filename or "Untitled", oss_pdf_key=oss_key, status=ParseStatus.PENDING)
    db.add(paper)
    db.commit()
    background_tasks.add_task(run_indexing, paper_id)
    return {"id": paper_id, "status": "pending"}

@router.get("", response_model=list[PaperResponse])
def list_papers(db: Session = Depends(get_db)):
    return db.query(Paper).order_by(Paper.created_at.desc()).all()

@router.get("/{paper_id}", response_model=PaperResponse)
def get_paper(paper_id: str, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper

@router.delete("/{paper_id}", status_code=204)
def delete_paper(paper_id: str, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    # Plan 2 adds Qdrant/OSS cleanup; stub here
    db.delete(paper)
    db.commit()

@router.post("/{paper_id}/tags", response_model=PaperResponse)
def add_tag(paper_id: str, body: TagRequest, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter_by(id=paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    if body.tag not in paper.tags:
        paper.tags = paper.tags + [body.tag]
        db.commit()
    return paper
```

```python
# backend/app/main.py (additions)
from app.db.session import Base, engine
from app.api.papers import router as papers_router

Base.metadata.create_all(bind=engine)
app.include_router(papers_router)
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add paper upload and library CRUD API"
```

---

### Task 8: Parser Protocol + Docling Adapter

**Files:**
- Create: `backend/app/services/parsing/base.py`
- Create: `backend/app/services/parsing/docling_parser.py`
- Create: `backend/tests/test_docling_parser.py`

- [ ] **Step 1: Write failing test with stub PDF**

```python
# backend/tests/test_docling_parser.py
from unittest.mock import patch
from app.services.parsing.docling_parser import DoclingParser

def test_parse_returns_parse_result_structure(tmp_path):
    pdf = tmp_path / "test.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    parser = DoclingParser()
    with patch.object(parser, "_run_docling", return_value=_mock_docling_output()):
        result = parser.parse(str(pdf))
    assert len(result.chunks) >= 1
    assert result.chunks[0].section is not None

def _mock_docling_output():
    from app.services.parsing.base import ParsedChunk, ParseResult
    return ParseResult(
        title="Test Paper",
        chunks=[ParsedChunk(section="Introduction", page_start=1, page_end=1, text="We propose a method. See Figure 1.")],
        tables=[], figures=[], warnings=[],
    )
```

- [ ] **Step 3: Implement protocol and adapter**

```python
# backend/app/services/parsing/base.py
from dataclasses import dataclass, field
from typing import Protocol

@dataclass
class ParsedChunk:
    section: str | None
    page_start: int
    page_end: int
    text: str

@dataclass
class ParsedTable:
    label: str
    caption: str
    page: int
    bbox: list[float]
    headers: list[list[str]]
    rows: list[list[str]]
    meta: dict = field(default_factory=dict)

@dataclass
class ParsedFigure:
    label: str
    caption: str
    page: int
    bbox: list[float]
    image_bytes: bytes

@dataclass
class ParseResult:
    title: str
    chunks: list[ParsedChunk]
    tables: list[ParsedTable]
    figures: list[ParsedFigure]
    warnings: list[str]

class ParserProtocol(Protocol):
    def parse(self, pdf_path: str) -> ParseResult: ...
```

```python
# backend/app/services/parsing/docling_parser.py
from app.services.parsing.base import ParseResult, ParserProtocol

class DoclingParser:
    def parse(self, pdf_path: str) -> ParseResult:
        return self._run_docling(pdf_path)

    def _run_docling(self, pdf_path: str) -> ParseResult:
        # Integrate docling DocumentConverter here after parser spike confirms choice
        raise NotImplementedError("Wire docling after parser spike")
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add parser protocol and Docling adapter skeleton"
```

---

### Task 9: Ingestion Worker

**Files:**
- Create: `backend/app/services/ingestion/worker.py`
- Create: `backend/tests/test_ingestion_worker.py`

- [ ] **Step 1: Write failing integration test**

```python
# backend/tests/test_ingestion_worker.py
import uuid
from unittest.mock import patch, MagicMock, AsyncMock
from app.db.session import Base, engine, SessionLocal
from app.db.models import Paper, ParseStatus
from app.services.parsing.base import ParseResult, ParsedChunk
from app.services.ingestion.worker import run_indexing

def test_run_indexing_sets_ready_status():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    paper_id = str(uuid.uuid4())
    db.add(Paper(id=paper_id, title="T", oss_pdf_key="papers/t.pdf", status=ParseStatus.PENDING))
    db.commit()
    db.close()

    mock_result = ParseResult(
        title="T", chunks=[ParsedChunk("Intro", 1, 1, "Text about Figure 1.")],
        tables=[], figures=[], warnings=[],
    )
    with patch("app.services.ingestion.worker.get_parser") as gp, \
         patch("app.services.ingestion.worker.OSSStorage") as oss, \
         patch("app.services.ingestion.worker.embed_texts", new=AsyncMock(return_value=[[0.1]*1024])), \
         patch("app.services.ingestion.worker.VectorStore") as vs:
        gp.return_value.parse.return_value = mock_result
        oss.return_value.download_bytes.return_value = b"%PDF"
        run_indexing(paper_id)

    db = SessionLocal()
    paper = db.query(Paper).filter_by(id=paper_id).one()
    assert paper.status in (ParseStatus.READY, ParseStatus.PARTIAL)
    assert len(paper.chunks) == 1
    db.close()
```

- [ ] **Step 3: Implement worker**

```python
# backend/app/services/ingestion/worker.py
import uuid
import tempfile
from qdrant_client.models import PointStruct
from app.db.session import SessionLocal
from app.db.models import Paper, Chunk, Figure, ChunkType, ParseStatus
from app.services.storage.oss import OSSStorage
from app.services.parsing.docling_parser import DoclingParser
from app.services.table.markdown import table_to_markdown
from app.services.labels.extract import extract_mentioned_labels
from app.services.embedding.siliconflow import embed_texts
from app.services.vector.qdrant import VectorStore
from app.config import settings

def get_parser():
    if settings.parser == "docling":
        return DoclingParser()
    raise ValueError(f"Unknown parser: {settings.parser}")

def run_indexing(paper_id: str):
    db = SessionLocal()
    paper = db.query(Paper).filter_by(id=paper_id).one()
    paper.status = ParseStatus.PROCESSING
    db.commit()
    try:
        storage = OSSStorage()
        pdf_bytes = storage.download_bytes(paper.oss_pdf_key)
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            f.write(pdf_bytes)
            tmp_path = f.name
        result = get_parser().parse(tmp_path)
        paper.title = result.title or paper.title
        chunk_records = []
        for pc in result.chunks:
            chunk = Chunk(
                id=str(uuid.uuid4()), paper_id=paper_id, type=ChunkType.TEXT,
                section=pc.section, page_start=pc.page_start, page_end=pc.page_end,
                text=pc.text, embedding_text=pc.text,
                mentioned_labels=extract_mentioned_labels(pc.text),
            )
            db.add(chunk)
            chunk_records.append(chunk)
        for pt in result.tables:
            structured = {"label": pt.label, "caption": pt.caption, "page": pt.page,
                          "bbox": pt.bbox, "headers": pt.headers, "rows": pt.rows, "meta": pt.meta}
            md = table_to_markdown(structured)
            chunk = Chunk(
                id=str(uuid.uuid4()), paper_id=paper_id, type=ChunkType.TABLE,
                section=None, page_start=pt.page, page_end=pt.page,
                text=md, structured=structured, embedding_text=md,
                mentioned_labels=[pt.label],
            )
            db.add(chunk)
            chunk_records.append(chunk)
        for pf in result.figures:
            img_key = f"figures/{paper_id}/{pf.label.replace(' ', '_')}.png"
            thumb_key = f"figures/{paper_id}/{pf.label.replace(' ', '_')}_thumb.png"
            storage.upload_bytes(pf.image_bytes, img_key, "image/png")
            storage.upload_bytes(pf.image_bytes, thumb_key, "image/png")  # resize in prod
            fig = Figure(
                id=str(uuid.uuid4()), paper_id=paper_id, label=pf.label,
                caption=pf.caption, page=pf.page, bbox=pf.bbox,
                oss_image_key=img_key, oss_thumb_key=thumb_key,
            )
            db.add(fig)
        db.commit()
        texts = [c.embedding_text for c in chunk_records]
        vectors = __import__("asyncio").run(embed_texts(texts))
        points = [
            PointStruct(id=c.id, vector=v, payload={"chunk_id": c.id, "paper_id": paper_id, "type": c.type.value})
            for c, v in zip(chunk_records, vectors)
        ]
        VectorStore().upsert(points)
        paper.parse_stats = {"chunks": len(result.chunks), "tables": len(result.tables), "figures": len(result.figures)}
        paper.parse_warnings = result.warnings
        paper.status = ParseStatus.PARTIAL if result.warnings else ParseStatus.READY
        db.commit()
    except Exception:
        paper.status = ParseStatus.FAILED
        db.commit()
        raise
    finally:
        db.close()
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add async ingestion worker pipeline"
```

---

### Task 10: Parser Spike Documentation

**Files:**
- Create: `docs/parser-spike.md`

- [ ] Collect 5–10 benchmark PDFs in `docs/fixtures/papers/`
- [ ] Run MinerU and Docling; score table cell accuracy, figure recall, bbox quality, section order
- [ ] Document winner and thresholds in `docs/parser-spike.md`:

```markdown
# Parser Spike Results

## Acceptance Thresholds
- Table cell accuracy ≥ 90%
- Figure recall ≥ 95%
- Section ordering correct on dual-column papers

## Winner: docling | mineru
## Rationale: ...
```

- [ ] **Commit**

```bash
git commit -m "docs: add parser spike results"
```

---

## Plan 1 Self-Review

| Spec requirement | Task |
|------------------|------|
| Upload PDF | Task 7 |
| Invalid file rejected | Task 7 |
| List/delete/tags | Task 7 |
| Parse status | Task 7, 9 |
| Async indexing | Task 9 |
| Section-aware chunks | Task 8, 9 |
| Table JSON | Task 3, 9 |
| Figure assets + OSS | Task 5, 9 |
| Vector indexing | Task 6, 9 |
| Parse quality reporting | Task 9 |

**Exit criteria:** Upload a PDF via API → status transitions to `ready` → chunks/figures in DB → vectors in Qdrant.

**Next:** Plan 2 — RAG + LLM (`2026-05-31-multimodal-academic-rag-plan2-rag-llm.md`)
