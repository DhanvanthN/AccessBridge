import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { createScan } from "../api/scans";
import { ApiError } from "../api/client";
import { ErrorBanner } from "../components/ErrorBanner";
import { isHttpUrl } from "../lib/url";

export function NewScanPage() {
  const navigate = useNavigate();
  const [url, setUrl] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    const trimmed = url.trim();
    if (!isHttpUrl(trimmed)) {
      setError("Enter a full http:// or https:// URL.");
      return;
    }
    setSubmitting(true);
    try {
      const created = await createScan(trimmed);
      navigate(`/app/scans/${created.scan.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not start the scan.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="max-w-xl">
      <h1 className="text-2xl font-semibold">New scan</h1>
      <p className="mt-2 text-sm text-mist-400">
        AccessBridge will load this public page in Chromium and run axe-core. Localhost, private networks, and
        metadata endpoints are rejected. Production safe mode only allows hosts on SCAN_ALLOWED_HOSTS.
      </p>
      <form onSubmit={onSubmit} className="mt-6 space-y-4">
        {error ? <ErrorBanner message={error} /> : null}
        <label className="block text-sm">
          Website URL
          <input
            type="text"
            inputMode="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://example.com/"
            className="mt-1 w-full rounded-sm border border-ink-600 bg-ink-800 px-3 py-2 font-mono text-sm"
            required
          />
        </label>
        <button
          type="submit"
          disabled={submitting}
          className="rounded-sm bg-copper-500 px-4 py-2 text-sm font-medium text-ink-950 disabled:opacity-60"
        >
          {submitting ? "Queueing scan…" : "Start scan"}
        </button>
      </form>
    </div>
  );
}