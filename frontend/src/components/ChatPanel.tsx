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
  const [messages, setMessages] = useState<
    Array<{ role: "user" | "assistant"; content: string; response?: ChatResponse }>
  >([]);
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
            <p
              className={`inline-block p-2 rounded ${msg.role === "user" ? "bg-blue-100" : "bg-gray-100"}`}
            >
              {msg.content}
            </p>
            {msg.response && (
              <>
                <div className="mt-1">
                  {msg.response.citations.map((c: Citation, idx: number) => {
                    const fig = msg.response!.figures.find((f) => f.id === c.ref_id);
                    const bbox =
                      c.type === "figure" ? (fig?.bbox ?? figureBboxMap[c.ref_id]) : undefined;
                    return (
                      <CitationLink
                        key={idx}
                        citation={c}
                        index={idx + 1}
                        bbox={bbox}
                        onNavigate={onNavigate}
                      />
                    );
                  })}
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
        <button
          type="button"
          onClick={send}
          disabled={loading}
          className="px-4 py-2 bg-blue-600 text-white rounded disabled:opacity-50"
        >
          {t("reader.send")}
        </button>
      </div>
    </div>
  );
}
