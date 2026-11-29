import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { compareScans, listScans } from "../api/scans";
import { ErrorBanner } from "../components/ErrorBanner";
import { ImpactBadge } from "../components/ImpactBadge";
import type { ComparedRule, ScanSummary } from "../types/api";

export function ComparePage() {
  const scansQuery = useQuery({
    queryKey: ["scans", { limit: 100, status: "completed" }],
    queryFn: () => listScans({ limit: 100, status: "completed" }),
  });
  const [leftId, setLeftId] = useState("");
  const [rightId, setRightId] = useState("");

  const completed = scansQuery.data?.items ?? [];

  const compareQuery = useQuery({
    queryKey: ["scan-compare", leftId, rightId],
    queryFn: () => compareScans(leftId, rightId),
    enabled: Boolean(leftId && rightId),
  });

  const grouped = useMemo(() => {
    const items = compareQuery.data?.items ?? [];
    return {
      persistent: items.filter((i) => i.status === "persistent"),
      resolved: items.filter((i) => i.status === "resolved"),
      added: items.filter((i) => i.status === "new"),
    };
  }, [compareQuery.data]);

  if (scansQuery.isError) return <ErrorBanner message={(scansQuery.error as Error).message} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Compare scans</h1>
        <p className="mt-2 max-w-2xl text-sm text-mist-400">
          Loads two completed reports you own via GET /scans/compare. Original scan rows are not modified. A missing
          rule in a later scan does not prove the website is fully accessible.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <ScanPicker label="Baseline" scans={completed} value={leftId} onChange={setLeftId} exclude={rightId} />
        <ScanPicker label="Current" scans={completed} value={rightId} onChange={setRightId} exclude={leftId} />
      </div>

      {compareQuery.isError ? <ErrorBanner message={(compareQuery.error as Error).message} /> : null}
      {compareQuery.isFetching ? <p className="text-sm text-mist-500">Comparing stored findings…</p> : null}

      {compareQuery.data ? (
        <div className="space-y-4">
          {compareQuery.data.same_url ? null : (
            <ErrorBanner message="These scans target different URLs. The rule diff is still shown, but it is not a like-for-like verification." />
          )}
          <p className="rounded-md border border-ink-600 bg-ink-800 px-4 py-3 text-sm text-mist-300">
            {compareQuery.data.disclaimer}
          </p>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <SummaryCard label="Still present" value={compareQuery.data.persistent_count} />
            <SummaryCard label="No longer detected" value={compareQuery.data.resolved_count} />
            <SummaryCard label="Newly detected" value={compareQuery.data.new_count} />
            <SummaryCard label="Severity changes" value={compareQuery.data.severity_changed_count} />
          </div>
          <p className="text-sm text-mist-400">
            Violation count change: {compareQuery.data.violation_delta > 0 ? "+" : ""}
            {compareQuery.data.violation_delta} (current minus baseline, by distinct rule ID).
          </p>
          <RuleList title="Still present" rules={grouped.persistent} />
          <RuleList title="No longer detected" rules={grouped.resolved} />
          <RuleList title="Newly detected" rules={grouped.added} />
        </div>
      ) : (
        <p className="text-sm text-mist-500">Select two completed scans to load a server-side comparison.</p>
      )}
    </div>
  );
}

function SummaryCard({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-md border border-ink-700 bg-ink-800 p-4">
      <p className="text-xs uppercase text-mist-500">{label}</p>
      <p className="mt-1 text-2xl">{value}</p>
    </div>
  );
}

function ScanPicker({
  label,
  scans,
  value,
  onChange,
  exclude,
}: {
  label: string;
  scans: ScanSummary[];
  value: string;
  onChange: (id: string) => void;
  exclude: string;
}) {
  return (
    <label className="block text-sm">
      {label}
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="mt-1 w-full rounded-sm border border-ink-600 bg-ink-800 px-3 py-2 font-mono text-xs"
      >
        <option value="">Select a completed scan</option>
        {scans
          .filter((s) => s.id !== exclude)
          .map((scan) => (
            <option key={scan.id} value={scan.id}>
              {new Date(scan.started_at).toLocaleString()} · {scan.target_url} · {scan.violation_count ?? "?"} issues
            </option>
          ))}
      </select>
    </label>
  );
}

function RuleList({ title, rules }: { title: string; rules: ComparedRule[] }) {
  if (rules.length === 0) {
    return (
      <section>
        <h2 className="text-sm font-medium">{title}</h2>
        <p className="mt-1 text-sm text-mist-500">None.</p>
      </section>
    );
  }
  return (
    <section>
      <h2 className="text-sm font-medium">{title}</h2>
      <ul className="mt-2 divide-y divide-ink-700 rounded-md border border-ink-700">
        {rules.map((rule) => (
          <li key={rule.rule_id} className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 text-sm">
            <span className="font-mono text-copper-400">{rule.rule_id}</span>
            <span className="flex items-center gap-2 text-xs text-mist-400">
              {rule.status === "persistent" ? (
                <>
                  <ImpactBadge impact={rule.baseline_impact || "unknown"} />
                  <span aria-hidden>→</span>
                  <ImpactBadge impact={rule.current_impact || "unknown"} />
                  {rule.impact_change !== "unchanged" && rule.impact_change !== "n/a" ? (
                    <span>{rule.impact_change}</span>
                  ) : null}
                </>
              ) : (
                <ImpactBadge impact={(rule.current_impact || rule.baseline_impact || "unknown") as string} />
              )}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}