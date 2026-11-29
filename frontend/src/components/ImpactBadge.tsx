const STYLES: Record<string, string> = {
  critical: "bg-rose-500/15 text-rose-300 border-rose-500/30",
  serious: "bg-amber-500/15 text-amber-200 border-amber-500/30",
  moderate: "bg-sky-500/15 text-sky-200 border-sky-500/30",
  minor: "bg-slate-500/15 text-slate-300 border-slate-500/30",
};

export function ImpactBadge({ impact }: { impact: string }) {
  const key = impact.toLowerCase();
  const style = STYLES[key] ?? "bg-ink-700 text-mist-300 border-ink-600";
  return (
    <span className={`inline-flex rounded-sm border px-2 py-0.5 font-mono text-[11px] uppercase tracking-wide ${style}`}>
      {impact}
    </span>
  );
}