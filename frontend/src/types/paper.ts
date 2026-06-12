export interface Paper {
  id: string;
  title: string;
  status: "pending" | "processing" | "ready" | "partial" | "failed";
  tags: string[];
  parse_stats: {
    chunks?: number;
    tables?: number;
    figures?: number;
    indexing_started_at?: string;
    indexing_completed_at?: string;
    indexing_duration_sec?: number;
    indexing_estimated_sec?: number;
    indexing_parser?: "docling" | "mineru" | "stub";
  } | null;
  parse_warnings: string[];
  created_at: string;
}
