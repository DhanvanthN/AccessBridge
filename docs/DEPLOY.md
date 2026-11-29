# AccessBridge deployment (free tier)

Do **not** enable `SCAN_ALLOW_PRIVATE_TARGETS` in production.

Do **not** disable `SCAN_SAFE_MODE` on Render unless the scanner has **network-level** egress isolation (not available on Render free). Unrestricted public scanning from a shared host is an SSRF/open-proxy risk.

## Required environment variables

### Backend (Render)

| Variable | Production value |
|----------|------------------|
| `ENVIRONMENT` | `production` |
| `DEBUG` | `false` |
| `JWT_SECRET_KEY` | Random ≥32 chars (Render `generateValue`) |
| `DATABASE_URL` | Supabase **transaction pooler** URI with `postgresql+asyncpg://` |
| `DATABASE_URL_SYNC` | Same host with `postgresql+psycopg://` for Alembic |
| `CORS_ORIGINS` | Exact Vercel origin, e.g. `https://your-app.vercel.app` |
| `SCAN_ALLOW_PRIVATE_TARGETS` | `false` |
| `SCAN_SAFE_MODE` | `true` |
| `SCAN_ALLOWED_HOSTS` | Comma-separated public hosts you intend to demo |
| `SCAN_TIMEOUT_SECONDS` | `90` |
| `MAX_CONCURRENT_SCANS_GLOBAL` | `2` |

Supabase: use the pooled port (typically `6543`) for the app URL and disable prepared statements if the pooler requires it (`?sslmode=require`).

### Frontend (Vercel)

| Variable | Production value |
|----------|------------------|
| `VITE_API_BASE_URL` | Public Render URL, no trailing slash, e.g. `https://accessbridge-api.onrender.com` |

## Steps (₹0 Hobby/Free)

1. Create a **Supabase** free project. Copy the URI. Run `alembic upgrade head` (also runs on Render start).
2. Create a **Render** Web Service from this repo, root `backend`, using `render.yaml`. Set `DATABASE_*` and `CORS_ORIGINS`. Confirm `/api/v1/health`.
3. Confirm Chromium: Render build must log `playwright install chromium --with-deps`. If Chromium is missing, scans fail — that is an environment issue, not a fake success.
4. Create a **Vercel** Hobby project at the repo root (or `frontend/`). Set `VITE_API_BASE_URL`. Redeploy after env changes.
5. Sign up in the UI, scan **only allowlisted hosts**.

Render free instances sleep. The first request after idle can take a minute. Background scan jobs die if the instance sleeps mid-scan.

## If Playwright is not viable on Render free

Use the Dockerfile on a free container host that allows Chromium, or keep the API on Render and accept that scanning will fail until Chromium is present. Do not claim the scanner works in production without a successful Chromium launch log.

## Paid services

None are required. Do not upgrade Render, Vercel, or Supabase without explicit approval.