import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import StatusBadge from "../components/StatusBadge";
import "../i18n";

describe("StatusBadge", () => {
  it("shows ready label", () => {
    render(<StatusBadge status="ready" />);
    expect(screen.getByText(/就绪|Ready/)).toBeInTheDocument();
  });
});
