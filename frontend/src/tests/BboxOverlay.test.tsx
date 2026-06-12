import { render } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import BboxOverlay from "../components/BboxOverlay";

describe("BboxOverlay", () => {
  it("positions highlight from viewport rect", () => {
    const { container } = render(
      <BboxOverlay rect={{ left: 80, top: 200, width: 320, height: 400 }} />,
    );
    const el = container.firstChild as HTMLElement;
    expect(el.style.left).toBe("80px");
    expect(el.style.top).toBe("200px");
    expect(el.style.width).toBe("320px");
    expect(parseFloat(el.style.height)).toBeCloseTo(400);
  });
});
