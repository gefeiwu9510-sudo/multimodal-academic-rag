import type { TFunction } from "i18next";
import type { Paper } from "../types/paper";

const WARNING_KEYS = [
  "no_tables_detected",
  "no_figures_detected",
  "low_chunk_count",
  "mineru_md_fallback",
] as const;

const REDUNDANT_WITH_STATS = new Set(["no_tables_detected", "no_figures_detected"]);

export function filterDisplayWarnings(
  warnings: string[],
  parseStats: Paper["parse_stats"],
): string[] {
  if (parseStats) {
    return warnings.filter((w) => !REDUNDANT_WITH_STATS.has(w));
  }
  return warnings;
}

export function formatParseWarnings(warnings: string[], t: TFunction): string {
  return warnings
    .map((w) => (WARNING_KEYS.includes(w as (typeof WARNING_KEYS)[number]) ? t(`warning.${w}`) : w))
    .join(t("common.listSeparator"));
}
