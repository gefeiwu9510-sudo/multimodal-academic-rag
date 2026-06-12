import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useParams, Link } from "react-router-dom";
import { getPaper, pdfUrl } from "../api/client";
import PdfViewer from "../components/PdfViewer";
import ChatPanel from "../components/ChatPanel";
import { usePdfNavigation } from "../hooks/usePdfNavigation";
import type { Paper } from "../types/paper";

export default function ReaderPage() {
  const { t } = useTranslation();
  const { paperId } = useParams<{ paperId: string }>();
  const [paper, setPaper] = useState<Paper | null>(null);
  const { target, navigate } = usePdfNavigation();
  useEffect(() => {
    if (paperId) getPaper(paperId).then(setPaper);
  }, [paperId]);

  if (!paper || !paperId) return <div className="p-6">{t("reader.loading")}</div>;

  return (
    <div className="h-screen flex flex-col">
      <header className="border-b px-4 py-2 flex items-center gap-4">
        <Link to="/" className="text-sm text-gray-600">
          ← {t("reader.back")}
        </Link>
        <h1 className="font-medium truncate">{paper.title}</h1>
      </header>
      <div className="flex flex-1 overflow-hidden">
        <div className="w-1/2 p-2 flex flex-col">
          <PdfViewer url={pdfUrl(paperId)} navTarget={target} />
        </div>
        <div className="w-1/2 p-2">
          <ChatPanel paperId={paperId} onNavigate={navigate} />
        </div>
      </div>
    </div>
  );
}
