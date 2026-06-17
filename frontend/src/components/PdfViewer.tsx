import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import * as pdfjsLib from "pdfjs-dist/legacy/build/pdf.mjs";
import pdfjsWorker from "pdfjs-dist/legacy/build/pdf.worker.mjs?url";
import BboxOverlay from "./BboxOverlay";
import { bboxToViewportRect, normalizeBbox } from "../utils/citationNav";
import { refineBboxFromTextLayer } from "../utils/pdfTextBbox";
import type { NavTarget } from "../hooks/usePdfNavigation";

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfjsWorker;

interface Props {
  url: string;
  navTarget: NavTarget | null;
}

function clampPage(page: number, total: number | undefined): number {
  const n = Math.max(1, Math.round(Number(page) || 1));
  if (!total) return n;
  return Math.min(n, total);
}

export default function PdfViewer({ url, navTarget }: Props) {
  const { t } = useTranslation();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const pageWrapRef = useRef<HTMLDivElement>(null);
  const [pdf, setPdf] = useState<pdfjsLib.PDFDocumentProxy | null>(null);
  const [pageNum, setPageNum] = useState(1);
  const [pageSize, setPageSize] = useState({ width: 0, height: 0 });
  const [viewport, setViewport] = useState<pdfjsLib.PageViewport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [highlight, setHighlight] = useState<{
    bbox: number[];
    page: number;
    seq: number;
    excerpt?: string;
  } | null>(null);
  const [refinedBbox, setRefinedBbox] = useState<number[] | null>(null);

  const clearHighlight = () => {
    setHighlight(null);
    setRefinedBbox(null);
  };

  const goToPage = (next: number) => {
    clearHighlight();
    setPageNum(next);
  };

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    setPdf(null);

    fetch(url)
      .then((res) => {
        if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
        return res.arrayBuffer();
      })
      .then((data) => pdfjsLib.getDocument({ data: new Uint8Array(data) }).promise)
      .then((doc) => {
        if (!cancelled) {
          setPdf(doc);
          setPageNum(1);
          setLoading(false);
        }
      })
      .catch((err: Error) => {
        if (!cancelled) {
          setError(err.message || "unknown");
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [url]);

  useLayoutEffect(() => {
    if (!navTarget) return;
    const page = clampPage(navTarget.page, pdf?.numPages);
    setPageNum(page);
    const bbox = normalizeBbox(navTarget.bbox);
    setRefinedBbox(null);
    setHighlight(bbox ? { bbox, page, seq: navTarget.seq, excerpt: navTarget.excerpt } : null);
    pageWrapRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    containerRef.current?.scrollTo({ top: 0, behavior: "smooth" });
  }, [navTarget, pdf?.numPages]);

  useEffect(() => {
    if (loading || error || !pdf || !canvasRef.current) return;

    let cancelled = false;
    const targetPage = clampPage(pageNum, pdf.numPages);
    setPageSize({ width: 0, height: 0 });
    setViewport(null);

    pdf
      .getPage(targetPage)
      .then((page) => {
        if (cancelled || !canvasRef.current) return;
        const vp = page.getViewport({ scale: 1.5 });
        const canvas = canvasRef.current;
        canvas.width = vp.width;
        canvas.height = vp.height;
        setPageSize({ width: vp.width, height: vp.height });
        setViewport(vp);
        const ctx = canvas.getContext("2d");
        if (!ctx) throw new Error("canvas 2d context unavailable");
        return page.render({ canvasContext: ctx, viewport: vp, canvas }).promise;
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message || "render failed");
      });

    return () => {
      cancelled = true;
    };
  }, [pdf, pageNum, loading, error, navTarget?.seq]);

  useEffect(() => {
    if (!pdf || !highlight || !viewport || highlight.page !== pageNum) return;
    let cancelled = false;
    const seed = highlight.bbox;
    pdf
      .getPage(pageNum)
      .then((page) => refineBboxFromTextLayer(page, viewport, seed, highlight.excerpt))
      .then((refined) => {
        if (!cancelled) setRefinedBbox(refined);
      })
      .catch(() => {
        if (!cancelled) setRefinedBbox(null);
      });
    return () => {
      cancelled = true;
    };
  }, [pdf, pageNum, viewport, highlight]);

  const activeHighlight =
    highlight && pageNum === highlight.page ? highlight : null;
  const displayBbox = activeHighlight
    ? (refinedBbox ?? activeHighlight.bbox)
    : null;
  const highlightRect =
    displayBbox && viewport ? bboxToViewportRect(displayBbox, viewport) : null;

  return (
    <div ref={containerRef} className="relative overflow-auto border rounded bg-gray-100 flex-1 min-h-0">
      <div
        ref={pageWrapRef}
        className="relative mx-auto"
        style={
          pageSize.width > 0
            ? { width: pageSize.width, height: pageSize.height }
            : undefined
        }
      >
        <canvas
          ref={canvasRef}
          className={`block ${loading || error ? "invisible" : ""}`}
        />
        {highlightRect && pageSize.width > 0 && !loading && !error && (
          <BboxOverlay rect={highlightRect} />
        )}
      </div>
      {loading && (
        <div className="absolute inset-0 flex items-center justify-center text-gray-500">
          {t("reader.pdfLoading")}
        </div>
      )}
      {error && (
        <div className="absolute inset-0 flex items-center justify-center bg-red-50 text-red-600 p-4 text-sm text-center">
          {t("reader.pdfError", { message: error })}
        </div>
      )}
      <div className="sticky bottom-0 bg-white border-t p-2 flex justify-center gap-4 items-center">
        <button
          type="button"
          aria-label={t("reader.prevPage")}
          disabled={pageNum <= 1 || loading || !!error}
          onClick={() => goToPage(pageNum - 1)}
        >
          ◀
        </button>
        <span>
          {t("reader.pageNav", { current: pageNum, total: pdf?.numPages ?? "?" })}
        </span>
        <button
          type="button"
          aria-label={t("reader.nextPage")}
          disabled={!pdf || pageNum >= pdf.numPages || loading || !!error}
          onClick={() => goToPage(pageNum + 1)}
        >
          ▶
        </button>
      </div>
    </div>
  );
}
