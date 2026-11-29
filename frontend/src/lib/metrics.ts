import type { ScanDetail, ScanSummary, Violation } from "../types/api";

export function uniqueUrls(scans: ScanSummary[]): number {
  return new Set(scans.map((s) => s.target_url)).size;
}

export function totalViolations(scans: ScanSummary[]): number {
  return scans.reduce((sum, scan) => sum + (scan.violation_count ?? 0), 0);
}

export function impactCounts(violations: Violation[]): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const v of violations) {
    const key = (v.impact || "unknown").toLowerCase();
    counts[key] = (counts[key] ?? 0) + 1;
  }
  return counts;
}

export function automatedPassRatio(scans: ScanSummary[]): number | null {
  const completed = scans.filter((s) => s.status === "completed");
  if (completed.length === 0) return null;
  const passes = completed.reduce((sum, s) => sum + s.passes_count, 0);
  const findings = completed.reduce((sum, s) => sum + (s.violation_count ?? 0), 0);
  const denom = passes + findings;
  if (denom === 0) return null;
  return Math.round((passes / denom) * 100);
}

export function severityBreakdownFromDetails(details: ScanDetail[]): Record<string, number> {
  const merged: Record<string, number> = {};
  for (const d of details) {
    const counts = impactCounts(d.violations);
    for (const [k, v] of Object.entries(counts)) {
      merged[k] = (merged[k] ?? 0) + v;
    }
  }
  return merged;
}