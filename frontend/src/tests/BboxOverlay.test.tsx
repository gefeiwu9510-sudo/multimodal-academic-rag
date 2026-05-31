import { render } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import BboxOverlay from "../components/BboxOverlay";

describe("BboxOverlay", () => {
  it("positions highlight from normalized bbox", () => {
    const { container } = render(
      <BboxOverlay bbox={[0.1, 0.2, 0.5, 0.6]} pageWidth={800} pageHeight={1000} />,
    );
    const el = container.firstChild as HTMLElement;
    expect(el.style.left).toBe("80px");
    expect(el.style.top).toBe("200px");
    expect(el.style.width).toBe("320px");
    expect(parseFloat(el.style.height)).toBeCloseTo(400);
  });
});
