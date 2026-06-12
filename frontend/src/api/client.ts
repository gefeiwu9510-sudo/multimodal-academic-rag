import type { Paper } from "../types/paper";
import type { ChatHistoryResponse, ChatResponse } from "../types/chat";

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

export async function reindexPaper(id: string): Promise<{ id: string; status: string }> {
  return request(`/papers/${id}/reindex`, { method: "POST" });
}

export async function addTag(paperId: string, tag: string): Promise<Paper> {
  return request(`/papers/${paperId}/tags`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ tag }),
  });
}

export async function removeTag(paperId: string, tag: string): Promise<Paper> {
  return request(`/papers/${paperId}/tags/${encodeURIComponent(tag)}`, {
    method: "DELETE",
  });
}

export async function getPaperChatHistory(paperId: string): Promise<ChatHistoryResponse> {
  return request<ChatHistoryResponse>(`/papers/${paperId}/chat/history`);
}

export async function paperChat(
  paperId: string,
  message: string,
  sessionId?: string,
  locale?: string,
): Promise<ChatResponse> {
  return request(`/papers/${paperId}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      session_id: sessionId,
      locale: locale?.startsWith("zh") ? "zh" : "en",
    }),
  });
}

export async function clearPaperChatHistory(paperId: string): Promise<void> {
  return request(`/papers/${paperId}/chat/history`, { method: "DELETE" });
}

export async function paperChatStream(
  paperId: string,
  message: string,
  sessionId: string | undefined,
  locale: string | undefined,
  onToken: (text: string) => void,
): Promise<ChatResponse> {
  const res = await fetch(`${BASE}/papers/${paperId}/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      session_id: sessionId,
      locale: locale?.startsWith("zh") ? "zh" : "en",
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  if (!res.body) throw new Error("No response body");

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let pending = "";
  let result: ChatResponse | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    pending += decoder.decode(value, { stream: true });
    const parts = pending.split("\n\n");
    pending = parts.pop() ?? "";
    for (const part of parts) {
      const line = part.trim();
      if (!line.startsWith("data: ")) continue;
      const event = JSON.parse(line.slice(6)) as {
        type: string;
        text?: string;
        message?: string;
        session_id?: string;
        answer?: string;
        citations?: ChatResponse["citations"];
        figure_ids?: string[];
        figures?: ChatResponse["figures"];
      };
      if (event.type === "token" && event.text) onToken(event.text);
      if (event.type === "error") throw new Error(event.message || "Stream failed");
      if (event.type === "done" && event.session_id) {
        result = {
          session_id: event.session_id,
          answer: event.answer ?? "",
          citations: event.citations ?? [],
          figure_ids: event.figure_ids ?? [],
          figures: event.figures ?? [],
        };
      }
    }
  }
  if (!result) throw new Error("Stream ended without response");
  return result;
}

export async function libraryChat(
  message: string,
  sessionId?: string,
  locale?: string,
): Promise<ChatResponse> {
  return request("/library/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      session_id: sessionId,
      locale: locale?.startsWith("zh") ? "zh" : "en",
    }),
  });
}

export async function getLlmSettings(): Promise<{ provider: string }> {
  return request("/settings/llm");
}

export async function setLlmProvider(
  provider: "deepseek" | "dashscope",
): Promise<{ provider: string }> {
  return request("/settings/llm", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ provider }),
  });
}

export async function getParserSettings(): Promise<{ parser: string }> {
  return request("/settings/parser");
}

export async function setParserMode(
  parser: "docling" | "mineru",
): Promise<{ parser: string }> {
  return request("/settings/parser", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ parser }),
  });
}

export function pdfUrl(paperId: string): string {
  return `${BASE}/papers/${paperId}/pdf`;
}
