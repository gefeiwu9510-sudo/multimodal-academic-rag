import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  clearPaperChatHistory,
  getPaperChatHistory,
  paperChatStream,
} from "../api/client";
import CitationLink from "./CitationLink";
import ConfirmDialog from "./ConfirmDialog";
import FigurePanel from "./FigurePanel";
import type { ChatResponse, Citation, HistoryMessage } from "../types/chat";

type UiMessage = {
  role: "user" | "assistant";
  content: string;
  response?: ChatResponse;
  streaming?: boolean;
};

interface Props {
  paperId: string;
  onNavigate: (page: number, bbox?: number[], excerpt?: string) => void;
}

function historyToUi(messages: HistoryMessage[]): UiMessage[] {
  return messages.map((msg) => {
    if (msg.role === "user") {
      return { role: "user", content: msg.content };
    }
    return {
      role: "assistant",
      content: msg.content,
      response: {
        session_id: "",
        answer: msg.content,
        citations: msg.citations ?? [],
        figure_ids: (msg.figures ?? []).map((f) => f.id),
        figures: msg.figures ?? [],
      },
    };
  });
}

export default function ChatPanel({ paperId, onNavigate }: Props) {
  const { t, i18n } = useTranslation();
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | undefined>();
  const [messages, setMessages] = useState<UiMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [confirmClear, setConfirmClear] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    bottomRef.current?.scrollIntoView({ block: "end" });
  }, [messages, loading, historyLoading]);

  useEffect(() => {
    setHistoryLoading(true);
    getPaperChatHistory(paperId)
      .then((history) => {
        setSessionId(history.session_id ?? undefined);
        setMessages(historyToUi(history.messages));
      })
      .finally(() => setHistoryLoading(false));
  }, [paperId]);

  const send = async () => {
    if (!input.trim() || loading) return;
    const question = input.trim();
    setInput("");
    setMessages((m) => [...m, { role: "user", content: question }]);
    setLoading(true);
    setMessages((m) => [...m, { role: "assistant", content: "", streaming: true }]);
    try {
      const response = await paperChatStream(
        paperId,
        question,
        sessionId,
        i18n.language,
        (token) => {
          setMessages((m) => {
            const next = [...m];
            const idx = next.length - 1;
            const msg = next[idx];
            if (msg?.role === "assistant" && msg.streaming) {
              next[idx] = {
                ...msg,
                content: msg.content + token,
                streaming: true,
              };
            }
            return next;
          });
        },
      );
      setSessionId(response.session_id);
      setMessages((m) => {
        const next = [...m];
        const idx = next.length - 1;
        next[idx] = {
          role: "assistant",
          content: response.answer,
          response,
        };
        return next;
      });
    } catch {
      setMessages((m) => {
        const next = [...m];
        if (next[next.length - 1]?.streaming) next.pop();
        return next;
      });
    } finally {
      setLoading(false);
    }
  };

  const handleClearHistory = async () => {
    await clearPaperChatHistory(paperId);
    setSessionId(undefined);
    setMessages([]);
    setConfirmClear(false);
  };

  return (
    <div className="flex flex-col h-full border rounded p-4">
      <div className="flex justify-end mb-2">
        <button
          type="button"
          onClick={() => setConfirmClear(true)}
          disabled={historyLoading || loading || messages.length === 0}
          className="text-xs text-gray-500 hover:text-red-600 disabled:opacity-50"
        >
          {t("reader.clearHistory")}
        </button>
      </div>
      <div className="flex-1 overflow-y-auto space-y-4 mb-4">
        {historyLoading && <p className="text-sm text-gray-500">{t("reader.loading")}</p>}
        {messages.map((msg, i) => (
          <div key={i} className={msg.role === "user" ? "text-right" : ""}>
            <p
              className={`inline-block p-2 rounded whitespace-pre-wrap ${msg.role === "user" ? "bg-blue-100" : "bg-gray-100"}`}
            >
              {msg.content}
              {msg.streaming && !msg.content && (
                <span className="inline-flex items-center gap-2 text-sm text-gray-500">
                  <span className="inline-block w-3 h-3 border-2 border-gray-300 border-t-blue-600 rounded-full animate-spin" />
                  {t("reader.thinking")}
                </span>
              )}
            </p>
            {msg.response && !msg.streaming && (
              <>
                <div className="mt-1">
                  {msg.response.citations.map((c: Citation, idx: number) => (
                    <CitationLink
                      key={idx}
                      citation={c}
                      index={idx + 1}
                      figures={msg.response!.figures}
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
        <div ref={bottomRef} aria-hidden />
      </div>
      <div className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder={t("reader.ask")}
          className="flex-1 border rounded px-3 py-2"
        />
        <button
          type="button"
          onClick={send}
          disabled={loading || historyLoading}
          className="px-4 py-2 bg-blue-600 text-white rounded disabled:opacity-50"
        >
          {t("reader.send")}
        </button>
      </div>
      <ConfirmDialog
        open={confirmClear}
        title={t("reader.clearHistoryTitle")}
        message={t("reader.clearHistoryMessage")}
        confirmLabel={t("reader.clearHistory")}
        cancelLabel={t("common.cancel")}
        onCancel={() => setConfirmClear(false)}
        onConfirm={handleClearHistory}
      />
    </div>
  );
}
