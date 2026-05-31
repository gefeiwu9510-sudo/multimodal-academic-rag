import { useEffect, useRef, useState } from "react";
import * as pdfjsLib from "pdfjs-dist";
import pdfjsWorker from "pdfjs-dist/build/pdf.worker?url";
import BboxOverlay from "./BboxOverlay";
import type { NavTarget } from "../hooks/usePdfNavigation";

pdfjsLib.GlobalWorkerOptions.workerSrc = pdfjsWorker;

interface Props {
  url: string;
  navTarget: NavTarget | null;
  onNavComplete?: () => void;
}

export default function PdfViewer({ url, navTarget, onNavComplete }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [pdf, setPdf] = useState<pdfjsLib.PDFDocumentProxy | null>(null);
  const [pageNum, setPageNum] = useState(1);
  const [pageSize, setPageSize] = useState({ width: 0, height: 0 });

  useEffect(() => {
    pdfjsLib.getDocument({ url }).promise.then(setPdf);
  }, [url]);

  useEffect(() => {
    if (navTarget) setPageNum(navTarget.page);
  }, [navTarget]);

  useEffect(() => {
    if (!pdf || !canvasRef.current) return;
    let cancelled = false;
    pdf.getPage(pageNum).then((page) => {
      if (cancelled) return;
      const viewport = page.getViewport({ scale: 1.5 });
      const canvas = canvasRef.current!;
      canvas.width = viewport.width;
      canvas.height = viewport.height;
      setPageSize({ width: viewport.width, height: viewport.height });
      const ctx = canvas.getContext("2d");
      if (!ctx) return;
      page.render({ canvasContext: ctx, viewport, canvas }).promise.then(() => {
        onNavComplete?.();
      });
    });
    return () => {
      cancelled = true;
    };
  }, [pdf, pageNum, onNavComplete]);

  return (
    <div ref={containerRef} className="relative overflow-auto border rounded bg-gray-100 flex-1">
      <canvas ref={canvasRef} className="mx-auto block" />
      {navTarget?.bbox && pageSize.width > 0 && (
        <BboxOverlay
          bbox={navTarget.bbox}
          pageWidth={pageSize.width}
          pageHeight={pageSize.height}
        />
      )}
      <div className="sticky bottom-0 bg-white border-t p-2 flex justify-center gap-4">
        <button type="button" disabled={pageNum <= 1} onClick={() => setPageNum((p) => p - 1)}>
          ◀
        </button>
        <span>
          {pageNum} / {pdf?.numPages ?? "?"}
        </span>
        <button
          type="button"
          disabled={!pdf || pageNum >= pdf.numPages}
          onClick={() => setPageNum((p) => p + 1)}
        >
          ▶
        </button>
      </div>
    </div>
  );
}
