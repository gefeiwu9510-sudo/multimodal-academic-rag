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

export async function removeTag(paperId: string, tag: string): Promise<Paper> {
  return request(`/papers/${paperId}/tags/${encodeURIComponent(tag)}`, {
    method: "DELETE",
  });
}

export async function paperChat(
  paperId: string,
  message: string,
  sessionId?: string,
): Promise<ChatResponse> {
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

export async function setLlmProvider(
  provider: "deepseek" | "dashscope",
): Promise<{ provider: string }> {
  return request("/settings/llm", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ provider }),
  });
}

export function pdfUrl(paperId: string): string {
  return `${BASE}/papers/${paperId}/pdf`;
}
