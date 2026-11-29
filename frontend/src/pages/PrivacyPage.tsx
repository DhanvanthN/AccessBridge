import { Link } from "react-router-dom";
import { BrandMark } from "../components/BrandMark";

export function PrivacyPage() {
  return (
    <div className="mx-auto max-w-3xl px-4 py-10">
      <BrandMark />
      <h1 className="mt-8 text-2xl font-semibold">Privacy, scanning, and limitations</h1>
      <div className="mt-6 space-y-4 text-sm leading-relaxed text-mist-300">
        <p>
          AccessBridge stores the email and password hash of registered accounts, plus scan records you create:
          the target URL, timestamps, axe-core metadata, violation text, HTML snippets, and selectors. Reports are
          visible only to the signed-in owner of that account.
        </p>
        <p>
          When you start a scan, the API launches Chromium, loads the URL you submitted, injects axe-core in that
          page, and saves the engine output. The target site will see a request from the AccessBridge server, not
          from your laptop.
        </p>
        <p>
          Automated checks are incomplete. They do not prove WCAG conformance, legal accessibility, or that a
          missing finding means a problem is gone. Manual testing and assistive technology review remain necessary.
        </p>
        <p>
          Production deployments on free-tier hosts cannot isolate scanner traffic at the network layer. AccessBridge
          therefore uses a host allowlist in safe mode so the service is not an open proxy to arbitrary URLs.
        </p>
      </div>
      <Link to="/" className="mt-8 inline-block text-sm text-copper-400">
        Back
      </Link>
    </div>
  );
}