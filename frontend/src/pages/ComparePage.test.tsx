import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { ComparePage } from "./ComparePage";
import { renderWithProviders } from "../test/helpers";

const scans = {
  items: [
    {
      id: "s1",
      target_url: "https://example.com/",
      status: "completed",
      started_at: "2026-01-01T00:00:00Z",
      completed_at: "2026-01-01T00:01:00Z",
      scanner_version: "axe-core@4.10.2",
      error_message: null,
      passes_count: 4,
      incomplete_count: 0,
      inapplicable_count: 10,
      violation_count: 1,
    },
    {
      id: "s2",
      target_url: "https://example.com/",
      status: "completed",
      started_at: "2026-01-02T00:00:00Z",
      completed_at: "2026-01-02T00:01:00Z",
      scanner_version: "axe-core@4.10.2",
      error_message: null,
      passes_count: 4,
      incomplete_count: 0,
      inapplicable_count: 10,
      violation_count: 2,
    },
  ],
  total: 2,
  limit: 100,
  offset: 0,
};

const comparison = {
  baseline: scans.items[0],
  current: scans.items[1],
  same_url: true,
  disclaimer: "This comparison only reflects differences between two automated axe-core scans.",
  new_count: 1,
  resolved_count: 0,
  persistent_count: 1,
  severity_changed_count: 0,
  violation_delta: 1,
  items: [
    {
      rule_id: "image-alt",
      status: "persistent",
      baseline_impact: "critical",
      current_impact: "critical",
      impact_change: "unchanged",
      baseline_node_count: 1,
      current_node_count: 1,
      help: "Images must have alternative text",
      description: "desc",
      wcag_tags: ["wcag2a"],
    },
    {
      rule_id: "label",
      status: "new",
      baseline_impact: null,
      current_impact: "critical",
      impact_change: "n/a",
      baseline_node_count: 0,
      current_node_count: 1,
      help: "Form elements must have labels",
      description: "desc",
      wcag_tags: ["wcag2a"],
    },
  ],
};

describe("ComparePage", () => {
  beforeEach(() => {
    window.localStorage.setItem("accessbridge.access_token", "test-token");
  });

  it("renders server comparison after two scans are selected", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/auth/me")) {
        return new Response(JSON.stringify({ id: "u1", email: "dev@example.com", created_at: scans.items[0].started_at }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (url.includes("/scans/compare")) {
        return new Response(JSON.stringify(comparison), { status: 200, headers: { "Content-Type": "application/json" } });
      }
      return new Response(JSON.stringify(scans), { status: 200, headers: { "Content-Type": "application/json" } });
    });

    const user = userEvent.setup();
    renderWithProviders(<ComparePage />);
    await screen.findAllByRole("option", { name: /1 issue/i });
    const selects = screen.getAllByRole("combobox");
    await user.selectOptions(selects[0], "s1");
    await user.selectOptions(selects[1], "s2");
    expect(await screen.findByText(/only reflects differences/i)).toBeInTheDocument();
    expect(await screen.findByText("image-alt")).toBeInTheDocument();
    expect(screen.getByText("label")).toBeInTheDocument();
  });
});