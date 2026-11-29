import type { ReactNode } from "react";

export function EmptyState({
  title,
  body,
  action,
}: {
  title: string;
  body: string;
  action?: ReactNode;
}) {
  return (
    <div className="rounded-md border border-dashed border-ink-600 bg-ink-800/40 px-6 py-10 text-center">
      <h2 className="text-base font-medium text-mist-100">{title}</h2>
      <p className="mx-auto mt-2 max-w-md text-sm text-mist-400">{body}</p>
      {action ? <div className="mt-5">{action}</div> : null}
    </div>
  );
}