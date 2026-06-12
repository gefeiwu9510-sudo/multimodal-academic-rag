import { useTranslation } from "react-i18next";
import { normalizeBbox } from "../utils/citationNav";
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
            type="button"
            onClick={() => onFigureClick(fig.page, normalizeBbox(fig.bbox) ?? fig.bbox)}
            className="text-left border rounded p-1 hover:border-blue-400"
          >
            <img
              src={fig.thumb_url}
              alt={fig.label}
              className="w-24 h-24 object-contain bg-gray-50"
              loading="lazy"
              onError={(e) => {
                e.currentTarget.src =
                  "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='96' height='96'%3E%3Crect fill='%23f3f4f6' width='96' height='96'/%3E%3Ctext x='50%25' y='50%25' dominant-baseline='middle' text-anchor='middle' fill='%239ca3af' font-size='10'%3E?%3C/text%3E%3C/svg%3E";
              }}
            />
            <p className="text-xs text-center mt-1">
              {fig.label} · {t("citation.page", { page: fig.page })}
            </p>
          </button>
        ))}
      </div>
    </div>
  );
}
