import type { ScanStatus } from "../types/api";

const LABELS: Record<ScanStatus, string> = {
  pending: "Queued",
  running: "Scanning",
  completed: "Completed",
  failed: "Failed",
};

const STYLES: Record<ScanStatus, string> = {
  pending: "border-mist-500/40 text-mist-300",
  running: "border-copper-400/50 text-copper-400",
  completed: "border-emerald-500/40 text-emerald-300",
  failed: "border-rose-500/40 text-rose-300",
};

export function StatusBadge({ status }: { status: ScanStatus }) {
  return (
    <span className={`inline-flex rounded-sm border px-2 py-0.5 font-mono text-[11px] uppercase tracking-wide ${STYLES[status]}`}>
      {LABELS[status]}
    </span>
  );
}