import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate, useParams } from "react-router-dom";
import { downloadScanPdf, getScan, rescan as rescanScan } from "../api/scans";
import { ApiError } from "../api/client";
import { ErrorBanner } from "../components/ErrorBanner";
import { ImpactBadge } from "../components/ImpactBadge";
import { Skeleton } from "../components/Skeleton";
import { StatusBadge } from "../components/StatusBadge";
import { impactCounts } from "../lib/metrics";
import type { Violation } from "../types/api";

export function ScanDetailPage() {
  const { scanId = "" } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [query, setQuery] = useState("");
  const [impactFilter, setImpactFilter] = useState("all");
  const [expanded, setExpanded] = useState<string | null>(null);

  const scanQuery = useQuery({
    queryKey: ["scan", scanId],
    queryFn: () => getScan(scanId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "pending" || status === "running" ? 1500 : false;
    },
  });

  const rescan = useMutation({
    mutationFn: () => rescanScan(scanId),
    onSuccess: (data) => {
      void queryClient.invalidateQueries({ queryKey: ["scans"] });
      void queryClient.invalidateQueries({ queryKey: ["scan-stats"] });
      navigate(`/app/scans/${data.scan.id}`);
    },
  });
  const pdf = useMutation({
    mutationFn: () => downloadScanPdf(scanId),
  });

  if (scanQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-40 w-full" />
      </div>
    );
  }

  if (scanQuery.isError) {
    return <ErrorBanner message={(scanQuery.error as Error).message} />;
  }

  const scan = scanQuery.data;
  if (!scan) return <ErrorBanner message="Scan not found." />;

  const inFlight = scan.status === "pending" || scan.status === "running";
  const counts = impactCounts(scan.violations);
  const impacts = ["all", ...Object.keys(counts)];

  const filtered = scan.violations.filter((v) => {
    if (impactFilter !== "all" && v.impact.toLowerCase() !== impactFilter) return false;
    const hay = `${v.rule_id} ${v.help} ${v.description} ${v.wcag_tags.join(" ")}`.toLowerCase();
    return hay.includes(query.trim().toLowerCase());
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="font-mono text-xs uppercase tracking-wide text-mist-500">Scan report</p>
          <h1 className="mt-1 truncate text-xl font-semibold">{scan.target_url}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-mist-400">
            <StatusBadge status={scan.status} />
            <span>Started {new Date(scan.started_at).toLocaleString()}</span>
            {scan.completed_at ? <span>· Finished {new Date(scan.completed_at).toLocaleString()}</span> : null}
            {scan.scanner_version ? <span className="font-mono">· {scan.scanner_version}</span> : null}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/app/scans" className="rounded-sm border border-ink-600 px-3 py-2 text-sm">
            History
          </Link>
          <Link
            to={`/app/compare?baseline=${scan.id}`}
            className="rounded-sm border border-ink-600 px-3 py-2 text-sm"
          >
            Compare
          </Link>
          <button
            type="button"
            disabled={pdf.isPending || scan.status !== "completed"}
            onClick={() => pdf.mutate()}
            className="rounded-sm border border-ink-600 px-3 py-2 text-sm disabled:opacity-60"
          >
            {pdf.isPending ? "Preparing PDF…" : "Download PDF"}
          </button>
          <button
            type="button"
            disabled={rescan.isPending || inFlight}
            onClick={() => rescan.mutate()}
            className="rounded-sm bg-copper-500 px-3 py-2 text-sm font-medium text-ink-950 disabled:opacity-60"
          >
            {rescan.isPending ? "Queueing…" : "Rescan this URL"}
          </button>
        </div>
      </div>

      {rescan.isError ? <ErrorBanner message={(rescan.error as ApiError).message} /> : null}
      {pdf.isError ? <ErrorBanner message={(pdf.error as ApiError).message} /> : null}

      {inFlight ? (
        <div className="rounded-md border border-copper-400/30 bg-ink-800 px-5 py-6">
          <p className="font-medium text-copper-400">Scan in progress</p>
          <p className="mt-2 text-sm text-mist-400">
            Chromium is loading the page and executing axe-core. This view refreshes automatically until the
            worker finishes.
          </p>
        </div>
      ) : null}

      {scan.status === "failed" ? (
        <ErrorBanner message={scan.error_message || "The scan failed before results could be stored."} />
      ) : null}

      {scan.status === "completed" ? (
        <>
          <section className="grid gap-3 sm:grid-cols-4">
            <Metric label="Violations" value={String(scan.violation_count ?? scan.violations.length)} />
            <Metric label="Passes" value={String(scan.passes_count)} />
            <Metric label="Incomplete" value={String(scan.incomplete_count)} />
            <Metric label="Inapplicable" value={String(scan.inapplicable_count)} />
          </section>
          <p className="text-xs text-mist-500">
            Passes, incomplete, and inapplicable counts come from axe-core. Automated results do not certify WCAG
            conformance.
          </p>

          <div className="flex flex-wrap gap-3">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Filter by rule, help text, or WCAG tag"
              className="min-w-56 flex-1 rounded-sm border border-ink-600 bg-ink-800 px-3 py-2 text-sm"
            />
            <select
              value={impactFilter}
              onChange={(e) => setImpactFilter(e.target.value)}
              className="rounded-sm border border-ink-600 bg-ink-800 px-3 py-2 text-sm"
            >
              {impacts.map((impact) => (
                <option key={impact} value={impact}>
                  {impact === "all" ? "All severities" : impact}
                </option>
              ))}
            </select>
          </div>

          {filtered.length === 0 ? (
            <p className="text-sm text-mist-400">No violations match this filter. Zero matches can also mean axe reported none.</p>
          ) : (
            <ul className="space-y-3">
              {filtered.map((violation) => (
                <ViolationCard
                  key={violation.id}
                  violation={violation}
                  open={expanded === violation.id}
                  onToggle={() => setExpanded(expanded === violation.id ? null : violation.id)}
                />
              ))}
            </ul>
          )}
        </>
      ) : null}
    </div>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-ink-700 bg-ink-800 px-4 py-3">
      <p className="font-mono text-[11px] uppercase text-mist-500">{label}</p>
      <p className="mt-1 text-xl font-semibold">{value}</p>
    </div>
  );
}

function ViolationCard({
  violation,
  open,
  onToggle,
}: {
  violation: Violation;
  open: boolean;
  onToggle: () => void;
}) {
  const wcag = useMemo(
    () => violation.wcag_tags.filter((t) => t.toLowerCase().includes("wcag")),
    [violation.wcag_tags],
  );

  return (
    <li className="overflow-hidden rounded-md border border-ink-700 bg-ink-800">
      <button
        type="button"
        onClick={onToggle}
        className="flex w-full items-start justify-between gap-4 px-4 py-3 text-left"
        aria-expanded={open}
      >
        <div>
          <p className="font-mono text-sm text-copper-400">{violation.rule_id}</p>
          <p className="mt-1 text-sm">{violation.help}</p>
          <p className="mt-1 text-xs text-mist-500">
            {violation.affected_node_count} node{violation.affected_node_count === 1 ? "" : "s"}
            {wcag.length ? ` · ${wcag.join(", ")}` : ""}
          </p>
        </div>
        <ImpactBadge impact={violation.impact} />
      </button>
      {open ? (
        <div className="space-y-4 border-t border-ink-700 px-4 py-4 text-sm">
          <p className="text-mist-300">{violation.description}</p>
          {violation.help_url ? (
            <a href={violation.help_url} className="text-copper-400" target="_blank" rel="noreferrer">
              Rule documentation
            </a>
          ) : null}
          {violation.nodes.map((node) => (
            <div key={node.id} className="space-y-2 rounded-sm border border-ink-600 bg-ink-900 p-3">
              <p className="font-mono text-xs text-mist-400">{node.target_selector}</p>
              <pre className="overflow-x-auto whitespace-pre-wrap text-xs text-mist-200">{node.html}</pre>
              <p className="whitespace-pre-wrap text-xs text-mist-400">{node.failure_summary}</p>
              <div className="rounded-sm bg-ink-800 p-3">
                <p className="font-mono text-[11px] uppercase text-mist-500">Suggested correction</p>
                <p className="mt-1 whitespace-pre-wrap text-xs text-mist-200">{node.remediation_guidance}</p>
                <p className="mt-2 text-[11px] text-mist-500">
                  These are templates, not automatically applied fixes.
                </p>
              </div>
            </div>
          ))}
        </div>
      ) : null}
    </li>
  );
}