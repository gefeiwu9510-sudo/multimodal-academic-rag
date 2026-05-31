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
            type="button"
            onClick={() => onFigureClick(fig.page, fig.bbox)}
            className="text-left border rounded p-1 hover:border-blue-400"
          >
            <img src={fig.thumb_url} alt={fig.label} className="w-24 h-24 object-contain" />
            <p className="text-xs text-center mt-1">
              {fig.label} · p.{fig.page}
            </p>
          </button>
        ))}
      </div>
    </div>
  );
}
