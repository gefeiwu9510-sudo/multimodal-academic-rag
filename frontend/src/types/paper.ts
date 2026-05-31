export interface Paper {
  id: string;
  title: string;
  status: "pending" | "processing" | "ready" | "partial" | "failed";
  tags: string[];
  parse_stats: { chunks?: number; tables?: number; figures?: number } | null;
  parse_warnings: string[];
  created_at: string;
}
