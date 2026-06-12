import { render, cleanup } from "@testing-library/react";
import { describe, it, expect, vi, afterEach } from "vitest";
import { MemoryRouter } from "react-router-dom";
import PaperCard from "../components/PaperCard";
import type { Paper } from "../types/paper";
import "../i18n";

const basePaper: Paper = {
  id: "p1",
  title: "Test Paper",
  status: "ready",
  tags: [],
  parse_stats: { chunks: 10, tables: 2, figures: 3, indexing_duration_sec: 90, indexing_estimated_sec: 120 },
  parse_warnings: [],
  created_at: "2026-01-01",
};

function renderCard(paper: Paper) {
  return render(
    <MemoryRouter>
      <PaperCard paper={paper} onDelete={vi.fn()} onUpdate={vi.fn()} />
    </MemoryRouter>,
  );
}

describe("PaperCard", () => {
  afterEach(() => {
    cleanup();
  });

  it("shows parse stats without tag input", () => {
    const { getByText, queryByLabelText } = renderCard(basePaper);
    expect(getByText(/10/)).toBeTruthy();
    expect(queryByLabelText(/新标签|New tag/i)).toBeNull();
  });
});
