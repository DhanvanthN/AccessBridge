import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router-dom";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { ScanDetailPage } from "./ScanDetailPage";
import { renderWithProviders } from "../test/helpers";
import type { ScanDetail } from "../types/api";

const scan: ScanDetail = {
  id: "scan-1",
  target_url: "https://example.com/",
  status: "completed",
  started_at: "2026-01-01T00:00:00Z",
  completed_at: "2026-01-01T00:01:00Z",
  scanner_version: "axe-core@4.10.2",
  error_message: null,
  passes_count: 6,
  incomplete_count: 0,
  inapplicable_count: 50,
  violation_count: 1,
  violations: [
    {
      id: "v1",
      rule_id: "image-alt",
      impact: "critical",
      description: "Images must have alt text",
      help: "Images must have alternative text",
      help_url: "https://dequeuniversity.com/rules/axe/4.10/image-alt",
      wcag_tags: ["wcag2a", "wcag111"],
      affected_node_count: 1,
      nodes: [
        {
          id: "n1",
          html: "<img>",
          target_selector: "img",
          failure_summary: "Element does not have an alt attribute",
          remediation_guidance: "Add alt text",
        },
      ],
    },
  ],
};

describe("ScanDetailPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders stored axe findings", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/auth/me")) {
        return new Response(JSON.stringify({ id: "u1", email: "dev@example.com", created_at: scan.started_at }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      return new Response(JSON.stringify(scan), { status: 200, headers: { "Content-Type": "application/json" } });
    });

    window.localStorage.setItem("accessbridge.access_token", "test-token");

    const user = userEvent.setup();
    renderWithProviders(
      <Routes>
        <Route path="/app/scans/:scanId" element={<ScanDetailPage />} />
      </Routes>,
      { route: "/app/scans/scan-1" },
    );

    expect(await screen.findByText("https://example.com/")).toBeInTheDocument();
    expect(await screen.findByText("image-alt")).toBeInTheDocument();
    await user.click(screen.getByText("image-alt"));
    expect(await screen.findByText(/Element does not have an alt attribute/)).toBeInTheDocument();
    expect(screen.getByText("Add alt text")).toBeInTheDocument();
  });

  it("shows failure state from backend error_message", async () => {
    const failed = { ...scan, status: "failed" as const, violations: [], error_message: "DNS resolution failed" };
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify(failed), { status: 200, headers: { "Content-Type": "application/json" } }),
    );
    window.localStorage.setItem("accessbridge.access_token", "test-token");
    renderWithProviders(
      <Routes>
        <Route path="/app/scans/:scanId" element={<ScanDetailPage />} />
      </Routes>,
      { route: "/app/scans/scan-1" },
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(/DNS resolution failed/);
  });
});