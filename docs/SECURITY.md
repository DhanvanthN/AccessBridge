# AccessBridge security notes (Phase 4)

## Authentication

- Passwords are hashed with bcrypt on the server. They are never stored in the browser.
- Access tokens are JWTs (`Authorization: Bearer`). The SPA currently persists the token in `localStorage`.
- `localStorage` is readable by any script running on the frontend origin. XSS would expose the token. Mitigations: tight CSP in production (not yet enforced), no `dangerouslySetInnerHTML` on untrusted HTML (snippets are text/pre), dependency hygiene.
- **HttpOnly cookies:** Possible, but the SPA and API are expected to live on different free-tier hosts (Vercel + Render). Cross-site cookies need `Secure`, `SameSite=None`, CORS `allow_credentials`, and CSRF protection. Introducing cookies now would either couple origins or add CSRF tokens without removing XSS risk for a cookie-authenticated SPA. Bearer tokens in `localStorage` remain the supported mode. A same-origin reverse proxy would make HttpOnly cookies a better next step.

## Authorization

- Scan list, detail, stats, compare, rescan, and PDF routes load rows with `user_id == current user`.
- Missing or cross-user IDs return **404**, not 403, to avoid ID enumeration.
- Comparison refuses two identical IDs and non-completed scans.

## PDF generation

- Built in memory from stored rows (no Render disk).
- User HTML is escaped before ReportLab paragraphs. User content is not executed.
- Reports are not certifications; the PDF states that explicitly.

## URL scanning / SSRF

Application-layer controls exist: scheme allowlist, credential rejection, DNS resolution, blocking of loopback/private/link-local/reserved/CGNAT/metadata IPs, Playwright request interception, host allowlist, timeouts, concurrency caps.

**This is not production-grade SSRF isolation.** There is no mandatory egress firewall, dedicated scanner VPC, or DNS pinning beyond a resolve-then-connect check (TOCTOU / DNS rebinding remains a residual risk). Treat SSRF hardening as defense-in-depth at the application layer only unless network-level restrictions are added in the hosting environment.

## Other

- Rate limiting via SlowAPI (disabled in the `test` environment).
- Secrets only from environment variables.
- CORS is origin-restricted.
- JWT secret must be unique in production (`JWT_SECRET_KEY`).