# MultiModeRAG Plan 3 — Frontend

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build library UI, split reader with pdf.js, citation-driven page jump with bbox highlight, figure thumbnail panel, LLM provider settings, and bilingual UI.

**Architecture:** Vite + React + TypeScript SPA. API client talks to FastAPI backend. Reader page uses split layout: PdfViewer (left) + ChatPanel with FigurePanel (right). Citation clicks emit navigation events to PdfViewer.

**Tech Stack:** Vite, React 18, TypeScript, pdfjs-dist, react-i18next, vitest, @testing-library/react, Tailwind CSS

**Depends on:** Plan 1 (papers API) and Plan 2 (chat API, settings API) complete

**Specs:** `pdf-viewer`, UI coverage for all capabilities

---

## File Structure

```
frontend/
├── package.json
├── vite.config.ts
├── tsconfig.json
├── index.html
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── api/
│   │   └── client.ts           # fetch wrappers for all endpoints
│   ├── types/
│   │   ├── paper.ts
│   │   └── chat.ts
│   ├── i18n/
│   │   ├── index.ts
│   │   ├── en.json
│   │   └── zh.json
│   ├── pages/
│   │   ├── LibraryPage.tsx
│   │   ├── ReaderPage.tsx
│   │   └── SettingsPage.tsx
│   ├── components/
│   │   ├── PaperUpload.tsx
│   │   ├── PaperCard.tsx
│   │   ├── PdfViewer.tsx
│   │   ├── BboxOverlay.tsx
│   │   ├── ChatPanel.tsx
│   │   ├── CitationLink.tsx
│   │   ├── FigurePanel.tsx
│   │   └── StatusBadge.tsx
│   └── hooks/
│       └── usePdfNavigation.ts
└── src/tests/
    ├── CitationLink.test.tsx
    ├── FigurePanel.test.tsx
    ├── BboxOverlay.test.tsx
    └── PaperUpload.test.tsx
```

---

### Task 1: Vite + React Scaffold

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`

- [ ] **Step 1: Scaffold project**

Run:
```bash
cd frontend
npm create vite@latest . -- --template react-ts
npm install react-router-dom pdfjs-dist react-i18next i18next tailwindcss @tailwindcss/vite
npm install -D vitest @testing-library/react @testing-library/jest-dom jsdom
```

- [ ] **Step 2: Configure vite**

```typescript
// frontend/vite.config.ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy: { "/api": "http://localhost:8000" } },
  test: { environment: "jsdom", setupFiles: "./src/tests/setup.ts" },
});
```

```json
// frontend/package.json (scripts section)
{
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "test": "vitest run",
    "preview": "vite preview"
  }
}
```

- [ ] **Step 3: Basic routing**

```tsx
// frontend/src/App.tsx
import { BrowserRouter, Routes, Route } from "react-router-dom";
import LibraryPage from "./pages/LibraryPage";
import ReaderPage from "./pages/ReaderPage";
import SettingsPage from "./pages/SettingsPage";
import "./i18n";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LibraryPage />} />
        <Route path="/papers/:paperId" element={<ReaderPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Routes>
    </BrowserRouter>
  );
}
```

- [ ] **Step 4: Verify dev server starts**

Run: `npm run dev`
Expected: App loads at http://localhost:5173

- [ ] **Step 5: Commit**

```bash
git add frontend/
git commit -m "feat: scaffold Vite React frontend with routing"
```

---

### Task 2: API Client & Types

**Files:**
- Create: `frontend/src/types/paper.ts`
- Create: `frontend/src/types/chat.ts`
- Create: `frontend/src/api/client.ts`
- Create: `frontend/src/tests/client.test.ts`

- [ ] **Step 1: Write failing test**

```typescript
// frontend/src/tests/client.test.ts
import { describe, it, expect, vi } from "vitest";
import { listPapers } from "../api/client";

describe("listPapers", () => {
  it("returns paper array", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({
      ok: true,
      json: async () => [{ id: "p1", title: "Test", status: "ready", tags: [], parse_stats: null, parse_warnings: [], created_at: "2026-01-01" }],
    }));
    const papers = await listPapers();
    expect(papers).toHaveLength(1);
    expect(papers[0].title).toBe("Test");
  });
});
```

- [ ] **Step 2: Run — expect FAIL**

Run: `npm test`
Expected: FAIL — `listPapers` not exported

- [ ] **Step 3: Implement types and client**

```typescript
// frontend/src/types/paper.ts
export interface Paper {
  id: string;
  title: string;
  status: "pending" | "processing" | "ready" | "partial" | "failed";
  tags: string[];
  parse_stats: { chunks?: number; tables?: number; figures?: number } | null;
  parse_warnings: string[];
  created_at: string;
}
```

```typescript
// frontend/src/types/chat.ts
export interface Citation {
  ref_id: string;
  type: "text" | "table" | "figure";
  page: number;
  label?: string;
  section?: string;
  paper_id?: string;
  paper_title?: string;
}

export interface FigureThumb {
  id: string;
  label: string;
  page: number;
  bbox: number[];
  thumb_url: string;
}

export interface ChatResponse {
  session_id: string;
  answer: string;
  citations: Citation[];
  figure_ids: string[];
  figures: FigureThumb[];
}
```

```typescript
// frontend/src/api/client.ts
import type { Paper } from "../types/paper";
import type { ChatResponse } from "../types/chat";

const BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export async function listPapers(): Promise<Paper[]> {
  return request<Paper[]>("/papers");
}

export async function getPaper(id: string): Promise<Paper> {
  return request<Paper>(`/papers/${id}`);
}

export async function uploadPaper(file: File): Promise<{ id: string; status: string }> {
  const form = new FormData();
  form.append("file", file);
  return request("/papers/upload", { method: "POST", body: form });
}

export async function deletePaper(id: string): Promise<void> {
  return request(`/papers/${id}`, { method: "DELETE" });
}

export async function addTag(paperId: string, tag: string): Promise<Paper> {
  return request(`/papers/${paperId}/tags`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ tag }),
  });
}

export async function paperChat(paperId: string, message: string, sessionId?: string): Promise<ChatResponse> {
  return request(`/papers/${paperId}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId }),
  });
}

export async function libraryChat(message: string, sessionId?: string): Promise<ChatResponse> {
  return request("/library/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId }),
  });
}

export async function getLlmSettings(): Promise<{ provider: string }> {
  return request("/settings/llm");
}

export async function setLlmProvider(provider: "deepseek" | "dashscope"): Promise<{ provider: string }> {
  return request("/settings/llm", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ provider }),
  });
}

export function pdfUrl(paperId: string): string {
  return `${BASE}/papers/${paperId}/pdf`;
}
```

Note: Add `GET /api/papers/{id}/pdf` proxy endpoint in backend (Plan 1 extension) that streams signed OSS URL.

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add typed API client"
```

---

### Task 3: i18n Setup

**Files:**
- Create: `frontend/src/i18n/index.ts`
- Create: `frontend/src/i18n/en.json`
- Create: `frontend/src/i18n/zh.json`

- [ ] **Step 1: Implement i18n**

```typescript
// frontend/src/i18n/index.ts
import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import en from "./en.json";
import zh from "./zh.json";

i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, zh: { translation: zh } },
  lng: localStorage.getItem("lang") || "zh",
  fallbackLng: "en",
  interpolation: { escapeValue: false },
});

export default i18n;
```

```json
// frontend/src/i18n/zh.json
{
  "library.title": "论文库",
  "library.upload": "上传 PDF",
  "library.empty": "暂无论文，上传一篇开始阅读",
  "status.pending": "等待处理",
  "status.processing": "处理中",
  "status.ready": "就绪",
  "status.partial": "部分完成",
  "status.failed": "处理失败",
  "reader.ask": "输入问题…",
  "reader.send": "发送",
  "reader.figures": "相关图表",
  "settings.title": "设置",
  "settings.llm": "LLM 提供商",
  "settings.deepseek": "DeepSeek-V3",
  "settings.qwen": "Qwen-Max"
}
```

```json
// frontend/src/i18n/en.json
{
  "library.title": "Paper Library",
  "library.upload": "Upload PDF",
  "library.empty": "No papers yet. Upload a PDF to get started.",
  "status.pending": "Pending",
  "status.processing": "Processing",
  "status.ready": "Ready",
  "status.partial": "Partial",
  "status.failed": "Failed",
  "reader.ask": "Ask a question…",
  "reader.send": "Send",
  "reader.figures": "Related Figures",
  "settings.title": "Settings",
  "settings.llm": "LLM Provider",
  "settings.deepseek": "DeepSeek-V3",
  "settings.qwen": "Qwen-Max"
}
```

- [ ] **Step 2: Commit**

```bash
git commit -m "feat: add Chinese/English i18n"
```

---

### Task 4: StatusBadge & PaperCard

**Files:**
- Create: `frontend/src/components/StatusBadge.tsx`
- Create: `frontend/src/components/PaperCard.tsx`
- Create: `frontend/src/tests/StatusBadge.test.tsx`

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/tests/StatusBadge.test.tsx
import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import StatusBadge from "../components/StatusBadge";
import "../i18n";

describe("StatusBadge", () => {
  it("shows ready label", () => {
    render(<StatusBadge status="ready" />);
    expect(screen.getByText(/就绪|Ready/)).toBeInTheDocument();
  });
});
```

- [ ] **Step 3: Implement**

```tsx
// frontend/src/components/StatusBadge.tsx
import { useTranslation } from "react-i18next";
import type { Paper } from "../types/paper";

const COLORS: Record<Paper["status"], string> = {
  pending: "bg-gray-200 text-gray-700",
  processing: "bg-yellow-100 text-yellow-800",
  ready: "bg-green-100 text-green-800",
  partial: "bg-orange-100 text-orange-800",
  failed: "bg-red-100 text-red-800",
};

export default function StatusBadge({ status }: { status: Paper["status"] }) {
  const { t } = useTranslation();
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-medium ${COLORS[status]}`}>
      {t(`status.${status}`)}
    </span>
  );
}
```

```tsx
// frontend/src/components/PaperCard.tsx
import { Link } from "react-router-dom";
import StatusBadge from "./StatusBadge";
import type { Paper } from "../types/paper";

export default function PaperCard({ paper, onDelete }: { paper: Paper; onDelete: (id: string) => void }) {
  const canRead = paper.status === "ready" || paper.status === "partial";
  return (
    <div className="border rounded-lg p-4 flex justify-between items-start">
      <div>
        <h3 className="font-medium">{paper.title}</h3>
        <div className="mt-1 flex gap-2 items-center">
          <StatusBadge status={paper.status} />
          {paper.tags.map((tag) => (
            <span key={tag} className="text-xs bg-blue-50 text-blue-700 px-2 py-0.5 rounded">{tag}</span>
          ))}
        </div>
        {paper.status === "partial" && paper.parse_warnings.length > 0 && (
          <p className="text-xs text-orange-600 mt-2">{paper.parse_warnings.join("; ")}</p>
        )}
      </div>
      <div className="flex gap-2">
        {canRead && <Link to={`/papers/${paper.id}`} className="text-sm text-blue-600">Read</Link>}
        <button onClick={() => onDelete(paper.id)} className="text-sm text-red-500">Delete</button>
      </div>
    </div>
  );
}
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add StatusBadge and PaperCard components"
```

---

### Task 5: Library Page & Upload

**Files:**
- Create: `frontend/src/components/PaperUpload.tsx`
- Create: `frontend/src/pages/LibraryPage.tsx`
- Create: `frontend/src/tests/PaperUpload.test.tsx`

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/tests/PaperUpload.test.tsx
import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import PaperUpload from "../components/PaperUpload";
import "../i18n";

describe("PaperUpload", () => {
  it("calls onUpload with selected PDF file", () => {
    const onUpload = vi.fn();
    render(<PaperUpload onUpload={onUpload} />);
    const input = screen.getByLabelText(/upload/i) as HTMLInputElement;
    const file = new File(["pdf"], "test.pdf", { type: "application/pdf" });
    fireEvent.change(input, { target: { files: [file] } });
    expect(onUpload).toHaveBeenCalledWith(file);
  });
});
```

- [ ] **Step 3: Implement**

```tsx
// frontend/src/components/PaperUpload.tsx
import { useRef } from "react";
import { useTranslation } from "react-i18next";

export default function PaperUpload({ onUpload }: { onUpload: (file: File) => void }) {
  const { t } = useTranslation();
  const ref = useRef<HTMLInputElement>(null);
  return (
    <div>
      <input
        ref={ref}
        type="file"
        accept="application/pdf"
        aria-label="upload"
        className="hidden"
        onChange={(e) => e.target.files?.[0] && onUpload(e.target.files[0])}
      />
      <button
        onClick={() => ref.current?.click()}
        className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
      >
        {t("library.upload")}
      </button>
    </div>
  );
}
```

```tsx
// frontend/src/pages/LibraryPage.tsx
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { listPapers, uploadPaper, deletePaper } from "../api/client";
import PaperUpload from "../components/PaperUpload";
import PaperCard from "../components/PaperCard";
import type { Paper } from "../types/paper";

export default function LibraryPage() {
  const { t } = useTranslation();
  const [papers, setPapers] = useState<Paper[]>([]);

  const refresh = () => listPapers().then(setPapers);
  useEffect(() => { refresh(); const id = setInterval(refresh, 5000); return () => clearInterval(id); }, []);

  const handleUpload = async (file: File) => {
    await uploadPaper(file);
    refresh();
  };

  return (
    <div className="max-w-3xl mx-auto p-6">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">{t("library.title")}</h1>
        <div className="flex gap-3">
          <Link to="/settings" className="text-sm text-gray-600">Settings</Link>
          <PaperUpload onUpload={handleUpload} />
        </div>
      </div>
      {papers.length === 0 ? (
        <p className="text-gray-500">{t("library.empty")}</p>
      ) : (
        <div className="space-y-3">
          {papers.map((p) => (
            <PaperCard key={p.id} paper={p} onDelete={async (id) => { await deletePaper(id); refresh(); }} />
          ))}
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add library page with upload and polling"
```

---

### Task 6: PdfViewer with pdf.js

**Files:**
- Create: `frontend/src/components/PdfViewer.tsx`
- Create: `frontend/src/hooks/usePdfNavigation.ts`

- [ ] **Step 1: Implement PdfViewer**

```tsx
// frontend/src/hooks/usePdfNavigation.ts
import { useState, useCallback } from "react";

export interface NavTarget {
  page: number;
  bbox?: number[]; // normalized [x0,y0,x1,y1]
}

export function usePdfNavigation() {
  const [target, setTarget] = useState<NavTarget | null>(null);
  const navigate = useCallback((page: number, bbox?: number[]) => {
    setTarget({ page, bbox });
  }, []);
  return { target, navigate, clearTarget: () => setTarget(null) };
}
```

```tsx
// frontend/src/components/PdfViewer.tsx
import { useEffect, useRef, useState } from "react";
import * as pdfjsLib from "pdfjs-dist";
import pdfjsWorker from "pdfjs-dist/build/pdf.worker?url";
import BboxOverlay from "./BboxOverlay";
import type { NavTarget } from "../hooks/usePdfNavigation";

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfjsWorker;

interface Props {
  url: string;
  navTarget: NavTarget | null;
  onNavComplete?: () => void;
}

export default function PdfViewer({ url, navTarget, onNavComplete }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [pdf, setPdf] = useState<pdfjsLib.PDFDocumentProxy | null>(null);
  const [pageNum, setPageNum] = useState(1);
  const [pageSize, setPageSize] = useState({ width: 0, height: 0 });

  useEffect(() => {
    pdfjsLib.getDocument(url).promise.then(setPdf);
  }, [url]);

  useEffect(() => {
    if (navTarget) setPageNum(navTarget.page);
  }, [navTarget]);

  useEffect(() => {
    if (!pdf || !canvasRef.current) return;
    pdf.getPage(pageNum).then((page) => {
      const viewport = page.getViewport({ scale: 1.5 });
      const canvas = canvasRef.current!;
      canvas.width = viewport.width;
      canvas.height = viewport.height;
      setPageSize({ width: viewport.width, height: viewport.height });
      page.render({ canvasContext: canvas.getContext("2d")!, viewport });
      onNavComplete?.();
    });
  }, [pdf, pageNum]);

  return (
    <div ref={containerRef} className="relative overflow-auto border rounded bg-gray-100 flex-1">
      <canvas ref={canvasRef} className="mx-auto block" />
      {navTarget?.bbox && pageSize.width > 0 && (
        <BboxOverlay bbox={navTarget.bbox} pageWidth={pageSize.width} pageHeight={pageSize.height} />
      )}
      <div className="sticky bottom-0 bg-white border-t p-2 flex justify-center gap-4">
        <button disabled={pageNum <= 1} onClick={() => setPageNum((p) => p - 1)}>◀</button>
        <span>{pageNum} / {pdf?.numPages ?? "?"}</span>
        <button disabled={!pdf || pageNum >= pdf.numPages} onClick={() => setPageNum((p) => p + 1)}>▶</button>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Manual verify**

Run: `npm run dev`, open a paper reader, confirm PDF renders.

- [ ] **Step 3: Commit**

```bash
git commit -m "feat: add PdfViewer with pdf.js and page navigation"
```

---

### Task 7: BboxOverlay

**Files:**
- Create: `frontend/src/components/BboxOverlay.tsx`
- Create: `frontend/src/tests/BboxOverlay.test.tsx`

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/tests/BboxOverlay.test.tsx
import { render } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import BboxOverlay from "../components/BboxOverlay";

describe("BboxOverlay", () => {
  it("positions highlight from normalized bbox", () => {
    const { container } = render(
      <BboxOverlay bbox={[0.1, 0.2, 0.5, 0.6]} pageWidth={800} pageHeight={1000} />
    );
    const el = container.firstChild as HTMLElement;
    expect(el.style.left).toBe("80px");
    expect(el.style.top).toBe("200px");
    expect(el.style.width).toBe("320px");
    expect(el.style.height).toBe("400px");
  });
});
```

- [ ] **Step 3: Implement**

```tsx
// frontend/src/components/BboxOverlay.tsx
interface Props {
  bbox: number[];
  pageWidth: number;
  pageHeight: number;
}

export default function BboxOverlay({ bbox, pageWidth, pageHeight }: Props) {
  const [x0, y0, x1, y1] = bbox;
  const style: React.CSSProperties = {
    position: "absolute",
    left: x0 * pageWidth,
    top: y0 * pageHeight,
    width: (x1 - x0) * pageWidth,
    height: (y1 - y0) * pageHeight,
    border: "2px solid #f59e0b",
    backgroundColor: "rgba(245,158,11,0.15)",
    pointerEvents: "none",
  };
  return <div style={style} data-testid="bbox-overlay" />;
}
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add bbox highlight overlay for PDF viewer"
```

---

### Task 8: CitationLink

**Files:**
- Create: `frontend/src/components/CitationLink.tsx`
- Create: `frontend/src/tests/CitationLink.test.tsx`

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/tests/CitationLink.test.tsx
import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import CitationLink from "../components/CitationLink";

describe("CitationLink", () => {
  it("calls onNavigate with page and bbox", () => {
    const onNavigate = vi.fn();
    render(
      <CitationLink
        citation={{ ref_id: "c1", type: "figure", page: 5, label: "Figure 3" }}
        bbox={[0.1, 0.2, 0.5, 0.6]}
        onNavigate={onNavigate}
      />
    );
    fireEvent.click(screen.getByRole("button"));
    expect(onNavigate).toHaveBeenCalledWith(5, [0.1, 0.2, 0.5, 0.6]);
  });
});
```

- [ ] **Step 3: Implement**

```tsx
// frontend/src/components/CitationLink.tsx
import type { Citation } from "../types/chat";

interface Props {
  citation: Citation;
  index: number;
  bbox?: number[];
  onNavigate: (page: number, bbox?: number[]) => void;
}

export default function CitationLink({ citation, index, bbox, onNavigate }: Props) {
  const label = citation.label
    ? `${citation.label}, p.${citation.page}`
    : citation.section
    ? `p.${citation.page} §${citation.section}`
    : `p.${citation.page}`;

  return (
    <button
      role="button"
      onClick={() => onNavigate(citation.page, bbox)}
      className="text-xs text-blue-600 hover:underline mx-0.5"
    >
      [{index}] {citation.paper_title ? `${citation.paper_title}, ` : ""}{label}
    </button>
  );
}
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add clickable citation links"
```

---

### Task 9: FigurePanel

**Files:**
- Create: `frontend/src/components/FigurePanel.tsx`
- Create: `frontend/src/tests/FigurePanel.test.tsx`

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/tests/FigurePanel.test.tsx
import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import FigurePanel from "../components/FigurePanel";
import "../i18n";

const figures = [
  { id: "f1", label: "Figure 3", page: 5, bbox: [0, 0, 1, 1], thumb_url: "http://x/thumb.png" },
];

describe("FigurePanel", () => {
  it("renders thumbnails and handles click", () => {
    const onFigureClick = vi.fn();
    render(<FigurePanel figures={figures} onFigureClick={onFigureClick} />);
    fireEvent.click(screen.getByAltText("Figure 3"));
    expect(onFigureClick).toHaveBeenCalledWith(5, [0, 0, 1, 1]);
  });
});
```

- [ ] **Step 3: Implement**

```tsx
// frontend/src/components/FigurePanel.tsx
import { useTranslation } from "react-i18next";
import type { FigureThumb } from "../types/chat";

interface Props {
  figures: FigureThumb[];
  onFigureClick: (page: number, bbox: number[]) => void;
}

export default function FigurePanel({ figures, onFigureClick }: Props) {
  const { t } = useTranslation();
  if (figures.length === 0) return null;
  return (
    <div className="mt-4 border-t pt-3">
      <h4 className="text-sm font-medium text-gray-600 mb-2">{t("reader.figures")}</h4>
      <div className="flex gap-3 flex-wrap">
        {figures.map((fig) => (
          <button
            key={fig.id}
            onClick={() => onFigureClick(fig.page, fig.bbox)}
            className="text-left border rounded p-1 hover:border-blue-400"
          >
            <img src={fig.thumb_url} alt={fig.label} className="w-24 h-24 object-contain" />
            <p className="text-xs text-center mt-1">{fig.label} · p.{fig.page}</p>
          </button>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 4–5: Run tests, commit**

```bash
git commit -m "feat: add figure thumbnail panel"
```

---

### Task 10: ChatPanel

**Files:**
- Create: `frontend/src/components/ChatPanel.tsx`

- [ ] **Step 1: Implement ChatPanel**

```tsx
// frontend/src/components/ChatPanel.tsx
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { paperChat } from "../api/client";
import CitationLink from "./CitationLink";
import FigurePanel from "./FigurePanel";
import type { ChatResponse, Citation } from "../types/chat";

interface Props {
  paperId: string;
  onNavigate: (page: number, bbox?: number[]) => void;
  figureBboxMap: Record<string, number[]>;
}

export default function ChatPanel({ paperId, onNavigate, figureBboxMap }: Props) {
  const { t } = useTranslation();
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | undefined>();
  const [messages, setMessages] = useState<Array<{ role: "user" | "assistant"; content: string; response?: ChatResponse }>>([]);
  const [loading, setLoading] = useState(false);

  const send = async () => {
    if (!input.trim() || loading) return;
    const question = input.trim();
    setInput("");
    setMessages((m) => [...m, { role: "user", content: question }]);
    setLoading(true);
    try {
      const response = await paperChat(paperId, question, sessionId);
      setSessionId(response.session_id);
      setMessages((m) => [...m, { role: "assistant", content: response.answer, response }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full border rounded p-4">
      <div className="flex-1 overflow-y-auto space-y-4 mb-4">
        {messages.map((msg, i) => (
          <div key={i} className={msg.role === "user" ? "text-right" : ""}>
            <p className={`inline-block p-2 rounded ${msg.role === "user" ? "bg-blue-100" : "bg-gray-100"}`}>
              {msg.content}
            </p>
            {msg.response && (
              <>
                <div className="mt-1">
                  {msg.response.citations.map((c: Citation, idx: number) => (
                    <CitationLink
                      key={idx}
                      citation={c}
                      index={idx + 1}
                      bbox={c.type === "figure" ? figureBboxMap[c.ref_id] : undefined}
                      onNavigate={onNavigate}
                    />
                  ))}
                </div>
                <FigurePanel
                  figures={msg.response.figures}
                  onFigureClick={(page, bbox) => onNavigate(page, bbox)}
                />
              </>
            )}
          </div>
        ))}
      </div>
      <div className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder={t("reader.ask")}
          className="flex-1 border rounded px-3 py-2"
        />
        <button onClick={send} disabled={loading} className="px-4 py-2 bg-blue-600 text-white rounded">
          {t("reader.send")}
        </button>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git commit -m "feat: add chat panel with citations and figures"
```

---

### Task 11: Reader Page (Split Layout)

**Files:**
- Create: `frontend/src/pages/ReaderPage.tsx`

- [ ] **Step 1: Implement ReaderPage**

```tsx
// frontend/src/pages/ReaderPage.tsx
import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { getPaper, pdfUrl } from "../api/client";
import PdfViewer from "../components/PdfViewer";
import ChatPanel from "../components/ChatPanel";
import { usePdfNavigation } from "../hooks/usePdfNavigation";
import type { Paper } from "../types/paper";

export default function ReaderPage() {
  const { paperId } = useParams<{ paperId: string }>();
  const [paper, setPaper] = useState<Paper | null>(null);
  const { target, navigate, clearTarget } = usePdfNavigation();
  const figureBboxMap: Record<string, number[]> = {}; // populated from last chat response if needed

  useEffect(() => {
    if (paperId) getPaper(paperId).then(setPaper);
  }, [paperId]);

  if (!paper || !paperId) return <div>Loading…</div>;

  return (
    <div className="h-screen flex flex-col">
      <header className="border-b px-4 py-2 flex items-center gap-4">
        <Link to="/" className="text-sm text-gray-600">← Library</Link>
        <h1 className="font-medium truncate">{paper.title}</h1>
      </header>
      <div className="flex flex-1 overflow-hidden">
        <div className="w-1/2 p-2">
          <PdfViewer url={pdfUrl(paperId)} navTarget={target} onNavComplete={clearTarget} />
        </div>
        <div className="w-1/2 p-2">
          <ChatPanel paperId={paperId} onNavigate={navigate} figureBboxMap={figureBboxMap} />
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Manual E2E verify**

1. Upload PDF → wait for `ready`
2. Open reader → PDF renders left, chat right
3. Ask question → answer + citations + figure thumbs appear
4. Click citation → PDF jumps to page with highlight
5. Click figure thumb → same navigation

- [ ] **Step 3: Commit**

```bash
git commit -m "feat: add split reader page with PDF and chat"
```

---

### Task 12: Settings Page

**Files:**
- Create: `frontend/src/pages/SettingsPage.tsx`

- [ ] **Step 1: Implement SettingsPage**

```tsx
// frontend/src/pages/SettingsPage.tsx
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { getLlmSettings, setLlmProvider } from "../api/client";

export default function SettingsPage() {
  const { t, i18n } = useTranslation();
  const [provider, setProvider] = useState<"deepseek" | "dashscope">("deepseek");

  useEffect(() => { getLlmSettings().then((s) => setProvider(s.provider as "deepseek" | "dashscope")); }, []);

  const changeProvider = async (p: "deepseek" | "dashscope") => {
    await setLlmProvider(p);
    setProvider(p);
  };

  return (
    <div className="max-w-lg mx-auto p-6">
      <Link to="/" className="text-sm text-gray-600">← Library</Link>
      <h1 className="text-2xl font-bold mt-4 mb-6">{t("settings.title")}</h1>

      <section className="mb-8">
        <h2 className="font-medium mb-2">{t("settings.llm")}</h2>
        <div className="flex gap-3">
          <button
            onClick={() => changeProvider("deepseek")}
            className={`px-4 py-2 rounded border ${provider === "deepseek" ? "border-blue-600 bg-blue-50" : ""}`}
          >
            {t("settings.deepseek")}
          </button>
          <button
            onClick={() => changeProvider("dashscope")}
            className={`px-4 py-2 rounded border ${provider === "dashscope" ? "border-blue-600 bg-blue-50" : ""}`}
          >
            {t("settings.qwen")}
          </button>
        </div>
      </section>

      <section>
        <h2 className="font-medium mb-2">Language</h2>
        <div className="flex gap-3">
          <button onClick={() => { i18n.changeLanguage("zh"); localStorage.setItem("lang", "zh"); }} className="px-4 py-2 border rounded">中文</button>
          <button onClick={() => { i18n.changeLanguage("en"); localStorage.setItem("lang", "en"); }} className="px-4 py-2 border rounded">English</button>
        </div>
      </section>
    </div>
  );
}
```

- [ ] **Step 2: Verify provider switch persists after reload**

- [ ] **Step 3: Commit**

```bash
git commit -m "feat: add settings page with LLM provider and language toggle"
```

---

### Task 13: Docker Compose Frontend Service

**Files:**
- Modify: `docker-compose.yml`

- [ ] **Step 1: Add frontend service**

```yaml
  frontend:
    build: ./frontend
    ports:
      - "5173:5173"
    volumes:
      - ./frontend:/app
    command: npm run dev -- --host
    depends_on:
      - api
```

- [ ] **Step 2: Create frontend Dockerfile**

```dockerfile
# frontend/Dockerfile
FROM node:20-slim
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
CMD ["npm", "run", "dev", "--", "--host"]
```

- [ ] **Step 3: Commit**

```bash
git commit -m "chore: add frontend to docker-compose"
```

---

## Plan 3 Self-Review

| Spec requirement | Task |
|------------------|------|
| In-app PDF rendering | Task 6, 11 |
| Citation page jump | Task 8, 10, 11 |
| Bbox highlight | Task 7, 6 |
| Figure thumbnail panel | Task 9, 10 |
| Thumbnail click navigates | Task 9, 11 |
| Split reading layout | Task 11 |
| Upload/list/status UI | Task 4, 5 |
| Partial parse warnings | Task 4 |
| LLM provider toggle | Task 12 |
| Bilingual UI | Task 3, 12 |

**Gap:** Backend needs `GET /api/papers/{id}/pdf` endpoint (add to Plan 1 or as Plan 3 prerequisite patch).

**Exit criteria:** Full user flow works: upload → read → ask → cite → jump → switch LLM → switch language.

---

## Execution Handoff

All three plans saved under `docs/superpowers/plans/`:

1. `2026-05-31-multimodal-academic-rag-plan1-foundation.md`
2. `2026-05-31-multimodal-academic-rag-plan2-rag-llm.md`
3. `2026-05-31-multimodal-academic-rag-plan3-frontend.md`

**Two execution options:**

1. **Subagent-Driven (recommended)** — fresh subagent per task, review between tasks
2. **Inline Execution** — run via `/opsx-apply` or `executing-plans` with checkpoints

Which approach?
