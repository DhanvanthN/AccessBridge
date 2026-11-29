import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { listScans } from "../api/scans";
import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import { ScanListSkeleton } from "../components/Skeleton";
import { StatusBadge } from "../components/StatusBadge";
import { hostnameOf } from "../lib/url";
import type { ScanStatus } from "../types/api";

const PAGE_SIZE = 20;

export function HistoryPage() {
  const [q, setQ] = useState("");
  const [submittedQ, setSubmittedQ] = useState("");
  const [status, setStatus] = useState<"all" | ScanStatus>("all");
  const [offset, setOffset] = useState(0);

  const scansQuery = useQuery({
    queryKey: ["scans", { limit: PAGE_SIZE, offset, status, q: submittedQ }],
    queryFn: () => listScans({ limit: PAGE_SIZE, offset, status, q: submittedQ || undefined }),
  });

  if (scansQuery.isLoading) return <ScanListSkeleton />;
  if (scansQuery.isError) return <ErrorBanner message={(scansQuery.error as Error).message} />;

  const data = scansQuery.data;
  const rows = data?.items ?? [];
  const total = data?.total ?? 0;
  const page = Math.floor(offset / PAGE_SIZE) + 1;
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Scan history</h1>
          <p className="mt-1 text-sm text-mist-400">
            Paginated from the API ({total} matching record{total === 1 ? "" : "s"}).
          </p>
        </div>
        <Link to="/app/scans/new" className="text-sm text-copper-400">
          New scan
        </Link>
      </div>

      <form
        className="flex flex-wrap gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          setOffset(0);
          setSubmittedQ(q);
        }}
      >
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search URL"
          className="min-w-56 flex-1 rounded-sm border border-ink-600 bg-ink-800 px-3 py-2 text-sm"
        />
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value as "all" | ScanStatus);
            setOffset(0);
          }}
          className="rounded-sm border border-ink-600 bg-ink-800 px-3 py-2 text-sm"
        >
          <option value="all">All statuses</option>
          <option value="completed">Completed</option>
          <option value="failed">Failed</option>
          <option value="running">Scanning</option>
          <option value="pending">Queued</option>
        </select>
        <button type="submit" className="rounded-sm border border-ink-600 px-3 py-2 text-sm">
          Search
        </button>
      </form>

      {rows.length === 0 ? (
        <EmptyState title="No matching scans" body="Adjust the filters or start a scan." />
      ) : (
        <>
          <div className="overflow-x-auto rounded-md border border-ink-700">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-ink-800 font-mono text-[11px] uppercase tracking-wide text-mist-500">
                <tr>
                  <th className="px-4 py-2">Target</th>
                  <th className="px-4 py-2">Status</th>
                  <th className="px-4 py-2">Started</th>
                  <th className="px-4 py-2">Violations</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((scan) => (
                  <tr key={scan.id} className="border-t border-ink-700">
                    <td className="px-4 py-3">
                      <Link to={`/app/scans/${scan.id}`} className="text-mist-100 hover:text-copper-400">
                        <span className="block font-mono">{hostnameOf(scan.target_url)}</span>
                        <span className="block max-w-md truncate text-xs text-mist-500">{scan.target_url}</span>
                      </Link>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={scan.status} />
                    </td>
                    <td className="px-4 py-3 text-mist-400">{new Date(scan.started_at).toLocaleString()}</td>
                    <td className="px-4 py-3 font-mono">{scan.violation_count ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex items-center justify-between text-sm text-mist-400">
            <button
              type="button"
              disabled={offset === 0}
              onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
              className="rounded-sm border border-ink-600 px-3 py-1 disabled:opacity-40"
            >
              Previous
            </button>
            <span>
              Page {page} of {pages}
            </span>
            <button
              type="button"
              disabled={offset + PAGE_SIZE >= total}
              onClick={() => setOffset(offset + PAGE_SIZE)}
              className="rounded-sm border border-ink-600 px-3 py-1 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </>
      )}
    </div>
  );
}