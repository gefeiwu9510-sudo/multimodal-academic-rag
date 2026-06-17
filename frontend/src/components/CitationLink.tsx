import { useTranslation } from "react-i18next";
import { resolveCitationNav } from "../utils/citationNav";
import type { Citation, FigureThumb } from "../types/chat";

interface Props {
  citation: Citation;
  index: number;
  figures: FigureThumb[];
  onNavigate: (page: number, bbox?: number[], excerpt?: string) => void;
}

export default function CitationLink({ citation, index, figures, onNavigate }: Props) {
  const { t } = useTranslation();
  const label = citation.label
    ? t("citation.pageLabel", { label: citation.label, page: citation.page })
    : citation.section
      ? t("citation.pageSection", { page: citation.page, section: citation.section })
      : t("citation.page", { page: citation.page });

  return (
    <button
      type="button"
      onClick={() => {
        const { page, bbox, excerpt } = resolveCitationNav(citation, figures);
        onNavigate(page, bbox, excerpt);
      }}
      className="text-xs text-blue-600 hover:underline mx-0.5"
    >
      [{index}] {citation.paper_title ? `${citation.paper_title}${t("common.titleSeparator")}` : ""}
      {label}
    </button>
  );
}
