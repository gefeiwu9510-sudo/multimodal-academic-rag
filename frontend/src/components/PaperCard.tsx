import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { addTag, removeTag } from "../api/client";
import StatusBadge from "./StatusBadge";
import type { Paper } from "../types/paper";

export default function PaperCard({
  paper,
  onDelete,
  onUpdate,
}: {
  paper: Paper;
  onDelete: (id: string) => void;
  onUpdate: (paper: Paper) => void;
}) {
  const { t } = useTranslation();
  const [newTag, setNewTag] = useState("");
  const [busy, setBusy] = useState(false);
  const canRead = paper.status === "ready" || paper.status === "partial";

  const handleAddTag = async () => {
    const tag = newTag.trim();
    if (!tag || busy || paper.tags.includes(tag)) return;
    setBusy(true);
    try {
      const updated = await addTag(paper.id, tag);
      onUpdate(updated);
      setNewTag("");
    } finally {
      setBusy(false);
    }
  };

  const handleRemoveTag = async (tag: string) => {
    if (busy) return;
    setBusy(true);
    try {
      const updated = await removeTag(paper.id, tag);
      onUpdate(updated);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="border rounded-lg p-4 flex justify-between items-start">
      <div className="flex-1 min-w-0">
        <h3 className="font-medium">{paper.title}</h3>
        <div className="mt-1 flex gap-2 items-center flex-wrap">
          <StatusBadge status={paper.status} />
          {paper.tags.map((tag) => (
            <span
              key={tag}
              className="text-xs bg-blue-50 text-blue-700 px-2 py-0.5 rounded inline-flex items-center gap-1"
            >
              {tag}
              <button
                type="button"
                aria-label={t("library.removeTag", { tag })}
                onClick={() => handleRemoveTag(tag)}
                disabled={busy}
                className="text-blue-500 hover:text-blue-800 disabled:opacity-50"
              >
                ×
              </button>
            </span>
          ))}
        </div>
        <div className="mt-2 flex gap-1 items-center">
          <input
            value={newTag}
            onChange={(e) => setNewTag(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleAddTag()}
            placeholder={t("library.addTagPlaceholder")}
            aria-label={t("library.addTagPlaceholder")}
            className="text-xs border rounded px-2 py-0.5 w-28"
          />
          <button
            type="button"
            onClick={handleAddTag}
            disabled={busy || !newTag.trim()}
            className="text-xs text-blue-600 disabled:opacity-50"
          >
            {t("library.addTag")}
          </button>
        </div>
        {paper.status === "partial" && paper.parse_warnings.length > 0 && (
          <p className="text-xs text-orange-600 mt-2">{paper.parse_warnings.join("; ")}</p>
        )}
      </div>
      <div className="flex gap-2 shrink-0 ml-4">
        {canRead && (
          <Link to={`/papers/${paper.id}`} className="text-sm text-blue-600">
            Read
          </Link>
        )}
        <button type="button" onClick={() => onDelete(paper.id)} className="text-sm text-red-500">
          Delete
        </button>
      </div>
    </div>
  );
}
