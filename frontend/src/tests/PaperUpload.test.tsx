import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import PaperUpload from "../components/PaperUpload";
import "../i18n";

describe("PaperUpload", () => {
  it("calls onUpload with selected PDF file", () => {
    const onUpload = vi.fn();
    render(<PaperUpload onUpload={onUpload} />);
    const input = screen.getByLabelText(/upload/i) as HTMLInputElement;
    const file = new File(["pdf"], "test.pdf", { type: "application/pdf" });
    fireEvent.change(input, { target: { files: [file] } });
    expect(onUpload).toHaveBeenCalledWith(file);
  });
});
