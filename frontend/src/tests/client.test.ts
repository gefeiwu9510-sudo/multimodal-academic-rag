import { describe, it, expect, vi } from "vitest";
import { listPapers } from "../api/client";

describe("listPapers", () => {
  it("returns paper array", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => [
          {
            id: "p1",
            title: "Test",
            status: "ready",
            tags: [],
            parse_stats: null,
            parse_warnings: [],
            created_at: "2026-01-01",
          },
        ],
      }),
    );
    const papers = await listPapers();
    expect(papers).toHaveLength(1);
    expect(papers[0].title).toBe("Test");
  });
});
