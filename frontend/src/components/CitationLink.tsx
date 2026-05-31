import type { Citation } from "../types/chat";

interface Props {
  citation: Citation;
  index: number;
  bbox?: number[];
  onNavigate: (page: number, bbox?: number[]) => void;
}

export default function CitationLink({ citation, index, bbox, onNavigate }: Props) {
  const label = citation.label
    ? `${citation.label}, p.${citation.page}`
    : citation.section
      ? `p.${citation.page} §${citation.section}`
      : `p.${citation.page}`;

  return (
    <button
      type="button"
      onClick={() => onNavigate(citation.page, bbox)}
      className="text-xs text-blue-600 hover:underline mx-0.5"
    >
      [{index}] {citation.paper_title ? `${citation.paper_title}, ` : ""}
      {label}
    </button>
  );
}
