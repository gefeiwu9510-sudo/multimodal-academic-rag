import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import CitationLink from "../components/CitationLink";

describe("CitationLink", () => {
  it("calls onNavigate with page and bbox", () => {
    const onNavigate = vi.fn();
    render(
      <CitationLink
        citation={{ ref_id: "c1", type: "figure", page: 5, label: "Figure 3" }}
        index={1}
        bbox={[0.1, 0.2, 0.5, 0.6]}
        onNavigate={onNavigate}
      />,
    );
    fireEvent.click(screen.getByRole("button"));
    expect(onNavigate).toHaveBeenCalledWith(5, [0.1, 0.2, 0.5, 0.6]);
  });
});
