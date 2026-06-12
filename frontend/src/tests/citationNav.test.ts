import { describe, it, expect } from "vitest";
import { bboxToViewportRect } from "../utils/citationNav";

describe("bboxToViewportRect", () => {
  it("maps top-left normalized bbox through pdf.js viewport", () => {
    const viewport = {
      width: 800,
      height: 1000,
      scale: 1,
      convertToViewportRectangle: (pdfRect: number[]) => {
        const [x0, y0, x1, y1] = pdfRect;
        return [x0, 1000 - y1, x1, 1000 - y0];
      },
    };
    const rect = bboxToViewportRect([0.1, 0.2, 0.5, 0.6], viewport);
    expect(rect).toEqual({ left: 80, top: 200, width: 320, height: 400 });
  });
});
