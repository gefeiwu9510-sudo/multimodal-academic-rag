import * as pdfjsLib from "pdfjs-dist/legacy/build/pdf.mjs";
import { normalizeBbox } from "./citationNav";

type TextItem = {
  str: string;
  transform: number[];
  width: number;
  height: number;
};

export interface ViewportRect {
  left: number;
  top: number;
  width: number;
  height: number;
}

function normalizeText(value: string): string {
  return value.replace(/\s+/g, " ").trim().toLowerCase();
}

function textItemToViewportRect(
  item: TextItem,
  viewport: pdfjsLib.PageViewport,
): ViewportRect | null {
  if (!item.str.trim()) return null;
  const tx = pdfjsLib.Util.transform(viewport.transform, item.transform);
  const fontHeight = Math.hypot(tx[2], tx[3]);
  const left = tx[4];
  const top = tx[5] - fontHeight;
  const width = item.width * viewport.scale;
  const height = fontHeight;
  if (width <= 0 || height <= 0) return null;
  return { left, top, width, height };
}

function rectToNormalized(rect: ViewportRect, viewport: pdfjsLib.PageViewport) {
  return {
    x0: rect.left / viewport.width,
    y0: rect.top / viewport.height,
    x1: (rect.left + rect.width) / viewport.width,
    y1: (rect.top + rect.height) / viewport.height,
  };
}

function overlapsY(
  a: { y0: number; y1: number },
  b: { y0: number; y1: number },
  pad: number,
): boolean {
  return a.y0 <= b.y1 + pad && a.y1 >= b.y0 - pad;
}

function excerptMatches(itemText: string, excerpt?: string): boolean {
  if (!excerpt) return true;
  const item = normalizeText(itemText);
  const sample = normalizeText(excerpt).slice(0, 80);
  if (!item || !sample) return true;
  return sample.includes(item) || item.includes(sample.slice(0, Math.min(24, sample.length)));
}

/** Tighten MinerU bbox using pdf.js text positions (fixes full-width single-column drift). */
export async function refineBboxFromTextLayer(
  page: pdfjsLib.PDFPageProxy,
  viewport: pdfjsLib.PageViewport,
  seedBbox: number[],
  excerpt?: string,
): Promise<number[] | null> {
  const seed = normalizeBbox(seedBbox);
  if (!seed) return null;

  const [sx0, sy0, sx1, sy1] = seed;
  const yPad = Math.max(0.01, (sy1 - sy0) * 0.15);
  const seedY = { y0: sy0 - yPad, y1: sy1 + yPad };

  const content = await page.getTextContent();
  let left = Number.POSITIVE_INFINITY;
  let top = Number.POSITIVE_INFINITY;
  let right = Number.NEGATIVE_INFINITY;
  let bottom = Number.NEGATIVE_INFINITY;
  let matched = 0;

  for (const raw of content.items) {
    if (!("str" in raw)) continue;
    const item = raw as TextItem;
    if (!excerptMatches(item.str, excerpt)) continue;

    const rect = textItemToViewportRect(item, viewport);
    if (!rect) continue;

    const norm = rectToNormalized(rect, viewport);
    if (!overlapsY(seedY, norm, 0)) continue;

    matched += 1;
    left = Math.min(left, rect.left);
    top = Math.min(top, rect.top);
    right = Math.max(right, rect.left + rect.width);
    bottom = Math.max(bottom, rect.top + rect.height);
  }

  if (matched === 0 || !Number.isFinite(left)) return null;

  const refined = normalizeBbox([
    left / viewport.width,
    top / viewport.height,
    right / viewport.width,
    bottom / viewport.height,
  ]);
  if (!refined) return null;

  const seedArea = (sx1 - sx0) * (sy1 - sy0);
  const refinedArea = (refined[2] - refined[0]) * (refined[3] - refined[1]);
  if (refinedArea <= 0 || refinedArea >= 0.92) return null;

  const seedWidth = sx1 - sx0;
  const refinedWidth = refined[2] - refined[0];
  const improved =
    refinedWidth < seedWidth * 0.95 ||
    refined[0] < sx0 - 0.01 ||
    refined[2] < sx1 - 0.01;
  if (!improved && refinedArea >= seedArea) return null;

  return refined;
}
