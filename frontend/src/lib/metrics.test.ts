import { describe, expect, it } from "vitest";
import { automatedPassRatio, impactCounts, totalViolations, uniqueUrls } from "./metrics";
import type { ScanSummary, Violation } from "../types/api";

function scan(partial: Partial<ScanSummary>): ScanSummary {
  return {
    id: "1",
    target_url: "https://a.example/",
    status: "completed",
    started_at: "2026-01-01T00:00:00Z",
    completed_at: "2026-01-01T00:01:00Z",
    scanner_version: "axe-core@4.10.2",
    error_message: null,
    passes_count: 0,
    incomplete_count: 0,
    inapplicable_count: 0,
    violation_count: 0,
    ...partial,
  };
}

describe("metrics", () => {
  it("counts unique urls and stored violations", () => {
    const scans = [
      scan({ id: "1", target_url: "https://a.example/", violation_count: 2 }),
      scan({ id: "2", target_url: "https://a.example/", violation_count: 1 }),
      scan({ id: "3", target_url: "https://b.example/", violation_count: 4 }),
    ];
    expect(uniqueUrls(scans)).toBe(2);
    expect(totalViolations(scans)).toBe(7);
  });

  it("computes pass ratio only from completed scans", () => {
    const scans = [
      scan({ passes_count: 9, violation_count: 1 }),
      scan({ status: "failed", passes_count: 0, violation_count: 99 }),
    ];
    expect(automatedPassRatio(scans)).toBe(90);
  });

  it("groups impact from real violation records", () => {
    const violations = [
      { impact: "critical" },
      { impact: "critical" },
      { impact: "serious" },
    ] as Violation[];
    expect(impactCounts(violations)).toEqual({ critical: 2, serious: 1 });
  });
});