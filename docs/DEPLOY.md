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
| `DATABASE_URL` | Supabase **Session Pooler** URI with `postgresql+asyncpg://` (port **5432**, `ssl=require`) |
| `DATABASE_URL_SYNC` | Same Session Pooler host/user/password with `postgresql+psycopg://` and `sslmode=require` |
| `CORS_ORIGINS` | Exact Vercel origin, e.g. `https://your-app.vercel.app` (required in production) |
| `SCAN_ALLOW_PRIVATE_TARGETS` | `false` |
| `SCAN_SAFE_MODE` | `true` |
| `SCAN_ALLOWED_HOSTS` | Comma-separated public hosts you intend to demo |
| `SCAN_TIMEOUT_SECONDS` | `90` |
| `MAX_CONCURRENT_SCANS_GLOBAL` | `1` on Render free (512 MB) |

Supabase: use the **Session Pooler** (port **5432**, username `postgres.<project-ref>`). Do **not** use the Transaction Pooler (port `6543`) with this SQLAlchemy ORM. URL-encode special characters in the password. Direct `db.*.supabase.co` hostnames may fail DNS on some networks; Session Pooler is the supported path.

### Frontend (Vercel)

| Variable | Production value |
|----------|------------------|
| `VITE_API_BASE_URL` | Public Render URL, no trailing slash, e.g. `https://accessbridge-api.onrender.com` |

## Steps (₹0 Hobby/Free)

1. Create a **Supabase** free project. Copy the URI. Run `alembic upgrade head` (also runs on Render start).
2. Create a **Render** Web Service from this repo using `render.yaml` (**Docker** runtime, context `backend/`). Set `DATABASE_*` and `CORS_ORIGINS`. Confirm `/api/v1/health`.
3. Confirm Chromium: the Docker build must log `playwright install --with-deps chromium`. If Chromium is missing, scans fail — that is an environment issue, not a fake success.
4. Create a **Vercel** Hobby project at the repo root (or `frontend/`). Set `VITE_API_BASE_URL`. Redeploy after env changes.
5. Sign up in the UI, scan **only allowlisted hosts**.

Render free instances sleep. The first request after idle can take a minute. Background scan jobs die if the instance sleeps mid-scan.

## Playwright / Chromium

The API image installs Chromium in `backend/Dockerfile`. Do not claim scans work on Render until a container (or Render) log shows Chromium actually launching.

## Paid services

None are required. Do not upgrade Render, Vercel, or Supabase without explicit approval.