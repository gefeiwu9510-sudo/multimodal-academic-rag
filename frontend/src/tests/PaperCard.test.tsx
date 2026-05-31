import { render, fireEvent, waitFor, cleanup } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { MemoryRouter } from "react-router-dom";
import PaperCard from "../components/PaperCard";
import * as client from "../api/client";
import type { Paper } from "../types/paper";
import "../i18n";

const basePaper: Paper = {
  id: "p1",
  title: "Test Paper",
  status: "ready",
  tags: ["NLP"],
  parse_stats: null,
  parse_warnings: [],
  created_at: "2026-01-01",
};

function renderCard(paper: Paper, onUpdate = vi.fn(), onDelete = vi.fn()) {
  return render(
    <MemoryRouter>
      <PaperCard paper={paper} onDelete={onDelete} onUpdate={onUpdate} />
    </MemoryRouter>,
  );
}

describe("PaperCard", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    cleanup();
  });

  it("adds a tag", async () => {
    const onUpdate = vi.fn();
    vi.spyOn(client, "addTag").mockResolvedValue({ ...basePaper, tags: ["NLP", "待读"] });

    const { getByLabelText, getByRole } = renderCard(basePaper, onUpdate);

    fireEvent.change(getByLabelText(/新标签|New tag/i), { target: { value: "待读" } });
    fireEvent.click(getByRole("button", { name: /添加|Add/i }));

    await waitFor(() => {
      expect(client.addTag).toHaveBeenCalledWith("p1", "待读");
      expect(onUpdate).toHaveBeenCalledWith(expect.objectContaining({ tags: ["NLP", "待读"] }));
    });
  });

  it("removes a tag", async () => {
    const onUpdate = vi.fn();
    vi.spyOn(client, "removeTag").mockResolvedValue({ ...basePaper, tags: [] });

    const { getByRole } = renderCard(basePaper, onUpdate);

    fireEvent.click(getByRole("button", { name: /移除标签 NLP|Remove tag NLP/i }));

    await waitFor(() => {
      expect(client.removeTag).toHaveBeenCalledWith("p1", "NLP");
      expect(onUpdate).toHaveBeenCalledWith(expect.objectContaining({ tags: [] }));
    });
  });
});
