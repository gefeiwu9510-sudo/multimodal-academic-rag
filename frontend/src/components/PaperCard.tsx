import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { reindexPaper } from "../api/client";
import StatusBadge from "./StatusBadge";
import ConfirmDialog from "./ConfirmDialog";
import { formatDuration } from "../utils/indexingTime";
import { filterDisplayWarnings, formatParseWarnings } from "../utils/parseWarnings";
import type { Paper } from "../types/paper";

export default function PaperCard({
  paper,
  onDelete,
  onReindex,
}: {
  paper: Paper;
  onDelete: (id: string) => void | Promise<void>;
  onUpdate: (paper: Paper) => void;
  onReindex?: (paper: Paper) => void;
}) {
  const { t } = useTranslation();
  const [busy, setBusy] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [now, setNow] = useState(Date.now());
  const canRead = paper.status === "ready" || paper.status === "partial";
  const displayWarnings = filterDisplayWarnings(paper.parse_warnings, paper.parse_stats);
  const stats = paper.parse_stats;
  const parserLabel =
    stats?.indexing_parser === "mineru"
      ? t("library.parserMineru")
      : stats?.indexing_parser === "docling"
        ? t("library.parserDocling")
        : null;
  const estimatedSec = stats?.indexing_estimated_sec;
  const startedAt = stats?.indexing_started_at
    ? new Date(stats.indexing_started_at).getTime()
    : null;
  const elapsedSec =
    startedAt && (paper.status === "processing" || paper.status === "pending")
      ? Math.floor((now - startedAt) / 1000)
      : null;

  useEffect(() => {
    if (paper.status !== "processing" && paper.status !== "pending") return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [paper.status]);

  return (
    <>
      <div className="border rounded-lg p-4 flex justify-between items-start">
        <div className="flex-1 min-w-0">
          <h3 className="font-medium">{paper.title}</h3>
          <div className="mt-1 flex gap-2 items-center flex-wrap">
            <StatusBadge status={paper.status} />
          </div>
          {(paper.status === "pending" || paper.status === "processing") && (
            <>
              {parserLabel && (
                <p className="text-xs text-gray-500 mt-2">
                  {t("library.indexingParser", { parser: parserLabel })}
                </p>
              )}
              {estimatedSec != null && (
                <p className="text-xs text-gray-600 mt-1">
                  {elapsedSec != null && paper.status === "processing"
                    ? elapsedSec >= estimatedSec
                      ? t("library.indexingProgressLong", {
                          elapsed: formatDuration(elapsedSec, t),
                        })
                      : t("library.indexingProgress", {
                          elapsed: formatDuration(elapsedSec, t),
                          remaining: formatDuration(
                            Math.max(0, estimatedSec - elapsedSec),
                            t,
                          ),
                        })
                    : t("library.indexingPending", {
                        estimated: formatDuration(estimatedSec, t),
                      })}
                </p>
              )}
            </>
          )}
          {(paper.status === "ready" || paper.status === "partial") && stats && (
            <>
              <p className="text-xs text-gray-600 mt-2">
                {t("library.parseStats", {
                  chunks: stats.chunks ?? 0,
                  tables: stats.tables ?? 0,
                  figures: stats.figures ?? 0,
                })}
              </p>
              {parserLabel && (
                <p className="text-xs text-gray-500 mt-1">
                  {t("library.indexingParser", { parser: parserLabel })}
                </p>
              )}
              {stats.indexing_duration_sec != null && estimatedSec != null && (
                <p className="text-xs text-gray-500 mt-1">
                  {t("library.indexingDone", {
                    actual: formatDuration(stats.indexing_duration_sec, t),
                    estimated: formatDuration(estimatedSec, t),
                  })}
                </p>
              )}
            </>
          )}
          {deleteError && (
            <p className="text-xs mt-2 text-red-600">{deleteError}</p>
          )}
          {displayWarnings.length > 0 && (
            <p
              className={`text-xs mt-2 ${paper.status === "partial" ? "text-orange-600" : "text-gray-500"}`}
            >
              {formatParseWarnings(displayWarnings, t)}
            </p>
          )}
        </div>
        <div className="flex gap-2 shrink-0 ml-4">
          {canRead && (
            <Link to={`/papers/${paper.id}`} className="text-sm text-blue-600">
              {t("library.read")}
            </Link>
          )}
          {(paper.status === "ready" || paper.status === "partial") && onReindex && (
            <button
              type="button"
              disabled={busy}
              onClick={async () => {
                setBusy(true);
                try {
                  await reindexPaper(paper.id);
                  onReindex(paper);
                } finally {
                  setBusy(false);
                }
              }}
              className="text-sm text-gray-600 disabled:opacity-50"
            >
              {t("library.reindex")}
            </button>
          )}
          <button
            type="button"
            onClick={() => setConfirmDelete(true)}
            className="text-sm text-red-500"
          >
            {t("library.delete")}
          </button>
        </div>
      </div>
      <ConfirmDialog
        open={confirmDelete}
        title={t("library.deleteConfirmTitle")}
        message={t("library.deleteConfirmMessage")}
        confirmLabel={t("library.delete")}
        cancelLabel={t("common.cancel")}
        onCancel={() => setConfirmDelete(false)}
        onConfirm={async () => {
          setConfirmDelete(false);
          setDeleteError(null);
          setBusy(true);
          try {
            await onDelete(paper.id);
          } catch (err) {
            setDeleteError(
              err instanceof Error ? err.message : t("library.deleteFailed"),
            );
          } finally {
            setBusy(false);
          }
        }}
      />
    </>
  );
}
