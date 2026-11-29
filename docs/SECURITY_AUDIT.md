# AccessBridge security audit (Phase 5)

Scope: FastAPI API, React SPA, JWT auth, SQLAlchemy/Postgres, Playwright scanner, PDF generation, worker queue, Render/Vercel/Supabase deployment files.

## Findings and fixes in this phase

| ID | Severity | Issue | Status |
|----|----------|--------|--------|
| A1 | **Critical** (deployment) | Arbitrary URL fetch via Playwright is SSRF / open proxy if exposed on a shared host | **Mitigated by default production safe mode** (host allowlist). Not eliminated for unrestricted mode. |
| A2 | High | `--disable-web-security` on Chromium | **Removed** |
| A3 | High | `SCAN_ALLOW_PRIVATE_TARGETS` could be set in production | **Rejected** by settings validator + URL layer |
| A4 | Medium | DNS rebinding / TOCTOU between resolve and navigate | **Reduced** (re-resolve after navigation, abort if answers disjoint). **Not eliminated.** |
| A5 | Medium | Unbounded queue (500) | **Capped** (`MAX_QUEUED_SCANS`, global pending cap) |
| A6 | Medium | Login brute force | **Tighter login/register rate limit** (8/min) plus default SlowAPI |
| A7 | Medium | JWT in `localStorage` (XSS) | **Documented**; architecture unchanged (Bearer). CORS credentials disabled. |
| A8 | Medium | Production JWT placeholder | **Rejected** at startup if `ENVIRONMENT=production` |
| A9 | Low | CORS `allow_credentials=True` with Bearer | **Set credentials False**; methods/headers restricted |
| A10 | Low | IPv4-mapped IPv6 loopback | **Unwrapped and blocked** |
| A11 | Low | Internal DNS suffixes (`.local`, `.internal`) | **Blocked** |
| A12 | Low | Non-80/443 ports | **Restricted in production** |
| A13 | Low | Missing security headers | **Added** on API and Vercel |
| A14 | Info | PDF user HTML | Already escaped (Phase 4) |
| A15 | Info | SQL injection | SQLAlchemy bound parameters; no raw user SQL |
| A16 | Info | Secrets | Env vars only; Render generateValue for JWT |

## SSRF — implementation and honest limits

**Implemented (application layer):**

- HTTP/HTTPS only; credentials stripped/rejected
- Loopback, RFC1918, link-local, ULA, multicast, reserved, CGNAT, documentation ranges
- Cloud metadata IPv4/IPv6 literals always blocked (even in local private-target tests)
- DNS resolve-then-check; Playwright route interception; same-host navigation; post-navigation DNS re-check
- Timeouts; worker `wait_for`; Chromium process closed in `finally`
- **Production safe mode:** only `SCAN_ALLOWED_HOSTS`

**Not implemented (free hosting cannot):**

- Dedicated scanner VPC / NAT allowlist / firewall egress
- DNS pinning to a single IP for TLS (would break certificates)
- Kernel-level namespace isolation beyond process `finally`

**DNS rebinding and TOCTOU remain.** Interception and double-resolve reduce the window; they do not close it. **Do not claim production-grade SSRF isolation on Render Hobby.**

**Safe public deployment:** keep `SCAN_SAFE_MODE=true` and a short host allowlist. That is not “scan any website”; it is a demo that is not an open proxy.

**Unrestricted public scanning** requires an isolated worker with egress policy. That typically costs money. Not enabled here.

## Authentication review

- bcrypt hashes; JWT `exp` + `type=access`; `/me` and scan routes require Bearer
- Ownership: `user_id` predicates; cross-user 404
- Passwords never stored in the SPA
- Token XSS: `localStorage`. HttpOnly cookies on split Vercel/Render origins need CSRF + `SameSite=None`. Not switched without a same-origin proxy and a full auth regression
- Production docs disabled unless debug

## Residual risks

1. Shared Render IP visits allowlisted sites (those sites see Render’s address).
2. Chromium `--no-sandbox` is required on many PaaS images (weaker process isolation).
3. Render sleep kills in-flight scans.
4. Playwright may fail to install on Render free; that must be verified in **their** logs, not assumed.
5. XSS in the SPA still yields the JWT.

## Production-readiness

**Not production-grade as an unrestricted URL scanner.**
**Acceptable as a free-tier demo** if: private targets off, safe mode on, allowlist set, secrets set, CORS locked to Vercel, Chromium install confirmed in Render logs.

No paid service was activated. No public URLs are claimed unless a real deploy is completed.