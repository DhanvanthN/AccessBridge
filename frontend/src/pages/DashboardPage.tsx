import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { getScanStats } from "../api/scans";
import { EmptyState } from "../components/EmptyState";
import { ErrorBanner } from "../components/ErrorBanner";
import { ScanListSkeleton, Skeleton } from "../components/Skeleton";
import { StatusBadge } from "../components/StatusBadge";
import { hostnameOf } from "../lib/url";

const IMPACT_COLORS: Record<string, string> = {
  critical: "#fb7185",
  serious: "#fbbf24",
  moderate: "#7dd3fc",
  minor: "#94a3b8",
};

export function DashboardPage() {
  const statsQuery = useQuery({ queryKey: ["scan-stats"], queryFn: getScanStats });

  if (statsQuery.isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <div className="grid gap-4 sm:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <ScanListSkeleton />
      </div>
    );
  }

  if (statsQuery.isError) {
    return <ErrorBanner message={(statsQuery.error as Error).message} />;
  }

  const stats = statsQuery.data;
  if (!stats) return <ErrorBanner message="No dashboard data." />;

  const chartData = Object.entries(stats.impacts)
    .filter(([, value]) => value > 0)
    .map(([name, value]) => ({ name, value }));
  const critical = stats.impacts.critical ?? 0;
  const serious = stats.impacts.serious ?? 0;
  const latest = stats.latest;
  const ratio = stats.automated_pass_ratio;

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Overview</h1>
          <p className="mt-1 text-sm text-mist-400">
            Aggregated from your database records via GET /dashboard. Nothing here is sampled or invented.
          </p>
        </div>
        <Link to="/app/scans/new" className="rounded-sm bg-copper-500 px-4 py-2 text-sm font-medium text-ink-950">
          New scan
        </Link>
      </div>

      {stats.total_scans === 0 ? (
        <EmptyState
          title="No scans yet"
          body="Run your first scan against a public HTTP or HTTPS page. Results appear here after axe-core finishes."
          action={
            <Link to="/app/scans/new" className="text-sm text-copper-400">
              Open the scanner
            </Link>
          }
        />
      ) : (
        <>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Stat label="Scans" value={String(stats.total_scans)} hint={`Completed ${stats.by_status.completed ?? 0}, failed ${stats.by_status.failed ?? 0}`} />
            <Stat label="Distinct URLs" value={String(stats.distinct_urls)} hint="Unique target_url values" />
            <Stat label="Violations stored" value={String(stats.total_violations)} hint="Completed scans only" />
            <Stat
              label="Automated pass ratio"
              value={ratio === null ? "—" : `${ratio}%`}
              hint="passes / (passes + violations) across completed scans. Not a WCAG score."
            />
          </section>

          <section className="grid gap-6 lg:grid-cols-3">
            <div className="rounded-md border border-ink-700 bg-ink-800 p-5 lg:col-span-1">
              <h2 className="text-sm font-medium">Severity mix</h2>
              <p className="mt-1 text-xs text-mist-400">
                Stored violation rules (critical {critical}, serious {serious}).
              </p>
              {chartData.length === 0 ? (
                <p className="mt-8 text-sm text-mist-500">No completed violation data yet.</p>
              ) : (
                <div className="mt-4 h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie data={chartData} dataKey="value" nameKey="name" innerRadius={48} outerRadius={72}>
                        {chartData.map((entry) => (
                          <Cell key={entry.name} fill={IMPACT_COLORS[entry.name] ?? "#64748b"} />
                        ))}
                      </Pie>
                      <Tooltip
                        contentStyle={{ background: "#131b25", border: "1px solid #2a394c" }}
                        formatter={(value: number, name: string) => [`${value} rules`, name]}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>
            <div className="rounded-md border border-ink-700 bg-ink-800 p-5 lg:col-span-2">
              <h2 className="text-sm font-medium">Latest scan</h2>
              {latest ? (
                <div className="mt-3 space-y-2 text-sm">
                  <div className="flex items-center justify-between gap-3">
                    <a href={latest.target_url} className="truncate text-copper-400" target="_blank" rel="noreferrer">
                      {latest.target_url}
                    </a>
                    <StatusBadge status={latest.status} />
                  </div>
                  <p className="text-mist-400">
                    Started {new Date(latest.started_at).toLocaleString()}
                    {latest.violation_count != null ? ` · ${latest.violation_count} violations` : null}
                  </p>
                  <Link to={`/app/scans/${latest.id}`} className="inline-block text-sm text-mist-200 underline">
                    Open report
                  </Link>
                </div>
              ) : null}
            </div>
          </section>

          <section>
            <h2 className="mb-3 text-sm font-medium">Recent activity</h2>
            <ul className="divide-y divide-ink-700 overflow-hidden rounded-md border border-ink-700">
              {stats.recent.map((scan) => (
                <li key={scan.id}>
                  <Link to={`/app/scans/${scan.id}`} className="flex items-center justify-between gap-4 px-4 py-3 hover:bg-ink-800">
                    <div className="min-w-0">
                      <p className="truncate font-mono text-sm">{hostnameOf(scan.target_url)}</p>
                      <p className="text-xs text-mist-500">{new Date(scan.started_at).toLocaleString()}</p>
                    </div>
                    <div className="flex items-center gap-3 text-sm">
                      <span className="font-mono text-mist-300">{scan.violation_count ?? "—"}</span>
                      <StatusBadge status={scan.status} />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </div>
  );
}

function Stat({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="rounded-md border border-ink-700 bg-ink-800 p-4">
      <p className="font-mono text-[11px] uppercase tracking-wide text-mist-500">{label}</p>
      <p className="mt-2 text-2xl font-semibold">{value}</p>
      <p className="mt-1 text-xs text-mist-500">{hint}</p>
    </div>
  );
}