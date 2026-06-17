import type { Citation, FigureThumb } from "../types/chat";

function normLabel(label: string): string {
  return label.toLowerCase().replace(/[^a-z0-9]/g, "");
}

export function isFullPageBbox(bbox?: number[]): boolean {
  if (!bbox || bbox.length !== 4) return true;
  const [x0, y0, x1, y1] = bbox;
  if (x1 <= x0 || y1 <= y0) return true;
  return (x1 - x0) * (y1 - y0) >= 0.92;
}

function findFigure(citation: Citation, figures: FigureThumb[]): FigureThumb | undefined {
  const byId = figures.find((f) => f.id === citation.ref_id);
  if (byId) return byId;
  if (!citation.label) return undefined;
  const target = normLabel(citation.label);
  return figures.find((f) => normLabel(f.label) === target);
}

export interface ViewportLike {
  width: number;
  height: number;
  scale: number;
  convertToViewportRectangle: (pdfRect: number[]) => number[];
}

export function bboxToViewportRect(
  bbox: number[],
  viewport: ViewportLike,
): { left: number; top: number; width: number; height: number } | null {
  const normalized = normalizeBbox(bbox);
  if (!normalized) return null;
  const [nx0, ny0, nx1, ny1] = normalized;
  return {
    left: nx0 * viewport.width,
    top: ny0 * viewport.height,
    width: (nx1 - nx0) * viewport.width,
    height: (ny1 - ny0) * viewport.height,
  };
}

export function normalizeBbox(bbox?: number[]): number[] | undefined {
  if (!bbox || bbox.length !== 4) return undefined;
  let [x0, y0, x1, y1] = bbox.map((v) => Number(v));
  if (![x0, y0, x1, y1].every((v) => Number.isFinite(v))) return undefined;
  if (x1 < x0) [x0, x1] = [x1, x0];
  if (y1 < y0) [y0, y1] = [y1, y0];
  if (x1 <= x0) x1 = Math.min(1, x0 + 0.02);
  if (y1 <= y0) y1 = Math.min(1, y0 + 0.02);
  if (isFullPageBbox([x0, y0, x1, y1])) return undefined;
  return [x0, y0, x1, y1];
}

export function resolveCitationNav(
  citation: Citation,
  figures: FigureThumb[],
): { page: number; bbox?: number[]; excerpt?: string } {
  let page = Math.max(1, Math.round(Number(citation.page) || 1));
  let bbox = normalizeBbox(citation.bbox);

  if (citation.type === "figure") {
    const figure = findFigure(citation, figures);
    if (figure) {
      page = figure.page;
      bbox = normalizeBbox(figure.bbox) ?? bbox;
    }
  }

  return { page, bbox, excerpt: citation.excerpt };
}
