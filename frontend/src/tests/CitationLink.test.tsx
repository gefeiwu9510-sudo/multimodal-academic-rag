import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import CitationLink from "../components/CitationLink";
import "../i18n";

describe("CitationLink", () => {
  it("calls onNavigate with page and bbox from figures", () => {
    const onNavigate = vi.fn();
    render(
      <CitationLink
        citation={{ ref_id: "c1", type: "figure", page: 5, label: "Figure 3" }}
        index={1}
        figures={[
          {
            id: "f1",
            label: "Figure 3",
            page: 7,
            bbox: [0.1, 0.2, 0.5, 0.6],
            thumb_url: "/thumb.png",
          },
        ]}
        onNavigate={onNavigate}
      />,
    );
    fireEvent.click(screen.getByRole("button"));
    expect(onNavigate).toHaveBeenCalledWith(7, [0.1, 0.2, 0.5, 0.6], undefined);
  });
});
