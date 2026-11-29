export function BrandMark({ className = "" }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2 ${className}`}>
      <span className="flex h-8 w-8 items-center justify-center rounded-sm border border-copper-400/40 bg-ink-800 font-mono text-xs tracking-widest text-copper-400">
        AB
      </span>
      <span className="font-semibold tracking-tight">
        Access<span className="text-copper-400">Bridge</span>
      </span>
    </span>
  );
}