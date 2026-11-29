import { Link } from "react-router-dom";
import { BrandMark } from "../components/BrandMark";

export function LandingPage() {
  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5">
        <BrandMark />
        <div className="flex gap-3 text-sm">
          <Link to="/login" className="rounded-sm px-3 py-1.5 text-mist-300 hover:text-mist-100">
            Sign in
          </Link>
          <Link to="/register" className="rounded-sm bg-copper-500 px-3 py-1.5 font-medium text-ink-950">
            Create account
          </Link>
        </div>
      </header>

      <section className="mx-auto max-w-6xl px-4 pb-20 pt-10">
        <p className="font-mono text-xs uppercase tracking-[0.2em] text-copper-400">Accessibility inspection</p>
        <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-tight tracking-tight sm:text-5xl">
          Find real accessibility issues on public websites. Fix them with evidence, not guesswork.
        </h1>
        <p className="mt-5 max-w-2xl text-base leading-relaxed text-mist-400">
          AccessBridge opens a real Chromium browser, runs axe-core against the live page, and stores every
          violation with selectors, HTML snippets, and WCAG tags. Automated scanning is not a certification.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link to="/register" className="rounded-sm bg-mist-100 px-4 py-2 text-sm font-medium text-ink-950">
            Start scanning
          </Link>
          <Link to="/login" className="rounded-sm border border-ink-600 px-4 py-2 text-sm text-mist-200">
            Sign in
          </Link>
        </div>

        <dl className="mt-16 grid gap-6 border-t border-ink-700 pt-10 sm:grid-cols-3">
          <div>
            <dt className="font-mono text-xs uppercase tracking-wide text-mist-500">Engine</dt>
            <dd className="mt-2 text-sm text-mist-200">Playwright Chromium + axe-core WCAG 2.1/2.2 AA tags</dd>
          </div>
          <div>
            <dt className="font-mono text-xs uppercase tracking-wide text-mist-500">Evidence</dt>
            <dd className="mt-2 text-sm text-mist-200">Impact, CSS selectors, HTML, failure summaries, remediation templates</dd>
          </div>
          <div>
            <dt className="font-mono text-xs uppercase tracking-wide text-mist-500">Safety</dt>
            <dd className="mt-2 text-sm text-mist-200">SSRF controls, private-network blocking, bounded scan workers</dd>
          </div>
        </dl>
        <p className="mt-12 text-xs text-mist-500">
          <Link to="/privacy" className="text-copper-400">
            Privacy and testing limitations
          </Link>
          . AccessBridge does not issue WCAG certificates.
        </p>
      </section>
    </div>
  );
}