export interface Citation {
  ref_id: string;
  type: "text" | "table" | "figure";
  page: number;
  label?: string;
  section?: string;
  paper_id?: string;
  paper_title?: string;
}

export interface FigureThumb {
  id: string;
  label: string;
  page: number;
  bbox: number[];
  thumb_url: string;
}

export interface ChatResponse {
  session_id: string;
  answer: string;
  citations: Citation[];
  figure_ids: string[];
  figures: FigureThumb[];
}
