# AccessBridge scanning engine

## Flow

1. **Pre-flight** — `normalize_scan_url()` validates scheme, blocks credentials, resolves DNS, rejects private/metadata/reserved IPs (metadata is always blocked).
2. **Browser** — Playwright Chromium launches headless; every request passes `validate_request_url()` against the original host allowlist.
3. **Navigation** — `domcontentloaded`, final URL host must match the initial host (no cross-host redirect escape).
4. **axe-core** — vendored `axe.min.js` injected locally (no CDN during scan).
   Licensed under MPL-2.0 by Deque Systems, Inc. See `docs/third-party/NOTICE.md`.
5. **Parsing** — violations, nodes, WCAG tags, remediation templates persisted via worker.

## Worker

- `asyncio.Queue` (max 500 jobs)
- Global semaphore `MAX_CONCURRENT_SCANS_GLOBAL`
- Per-user semaphore `MAX_CONCURRENT_SCANS_PER_USER`
- Status: `pending` → `running` → `completed` | `failed`

## CLI POC

```bash
cd backend
set SCAN_ALLOW_PRIVATE_TARGETS=true
python scripts/run_scan.py http://127.0.0.1:8765/ --pretty
```