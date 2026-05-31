import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import FigurePanel from "../components/FigurePanel";
import "../i18n";

const figures = [
  { id: "f1", label: "Figure 3", page: 5, bbox: [0, 0, 1, 1], thumb_url: "http://x/thumb.png" },
];

describe("FigurePanel", () => {
  it("renders thumbnails and handles click", () => {
    const onFigureClick = vi.fn();
    render(<FigurePanel figures={figures} onFigureClick={onFigureClick} />);
    fireEvent.click(screen.getByAltText("Figure 3"));
    expect(onFigureClick).toHaveBeenCalledWith(5, [0, 0, 1, 1]);
  });
});
