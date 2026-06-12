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
  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 5000);
    return () => clearInterval(id);
  }, []);

  const handleUpload = async (file: File) => {
    await uploadPaper(file);
    refresh();
  };

  return (
    <div className="max-w-3xl mx-auto p-6">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">{t("library.title")}</h1>
        <div className="flex gap-3 items-center">
          <Link to="/settings" className="text-sm text-gray-600">
            {t("library.settings")}
          </Link>
          <PaperUpload onUpload={handleUpload} />
        </div>
      </div>
      {papers.length === 0 ? (
        <p className="text-gray-500">{t("library.empty")}</p>
      ) : (
        <div className="space-y-3">
          {papers.map((p) => (
            <PaperCard
              key={p.id}
              paper={p}
              onUpdate={(updated) =>
                setPapers((prev) => prev.map((x) => (x.id === updated.id ? updated : x)))
              }
              onReindex={() => refresh()}
              onDelete={async (id) => {
                await deletePaper(id);
                refresh();
              }}
            />
          ))}
        </div>
      )}
    </div>
  );
}
