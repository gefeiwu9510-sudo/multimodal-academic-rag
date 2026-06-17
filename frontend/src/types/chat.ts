export interface Citation {
  ref_id: string;
  type: "text" | "table" | "figure";
  page: number;
  label?: string;
  section?: string;
  paper_id?: string;
  paper_title?: string;
  bbox?: number[];
  excerpt?: string;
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

export interface HistoryMessage {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  figures?: FigureThumb[];
}

export interface ChatHistoryResponse {
  session_id: string | null;
  messages: HistoryMessage[];
}
