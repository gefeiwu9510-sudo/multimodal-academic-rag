import { describe, it, expect } from "vitest";
import { bboxToViewportRect } from "../utils/citationNav";

describe("bboxToViewportRect", () => {
  it("maps top-left normalized bbox to viewport pixels", () => {
    const viewport = {
      width: 800,
      height: 1000,
      scale: 1.5,
      convertToViewportRectangle: () => {
        throw new Error("not used");
      },
    };
    const rect = bboxToViewportRect([0.1, 0.2, 0.5, 0.6], viewport);
    expect(rect?.left).toBe(80);
    expect(rect?.top).toBe(200);
    expect(rect?.width).toBe(320);
    expect(rect?.height).toBeCloseTo(400, 5);
  });
});
