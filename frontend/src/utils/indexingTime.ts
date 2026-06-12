import type { TFunction } from "i18next";

export function formatDuration(sec: number, t: TFunction): string {
  const total = Math.max(0, Math.round(sec));
  const mins = Math.floor(total / 60);
  const secs = total % 60;
  if (mins > 0) {
    return t("common.durationMinSec", { mins, secs });
  }
  return t("common.durationSec", { secs });
}
