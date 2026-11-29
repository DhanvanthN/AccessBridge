# AccessBridge — Architecture (Phase 1 baseline)

## System overview

```
┌─────────────┐     HTTPS/JWT      ┌──────────────────┐
│ React (Vite)│ ◄────────────────► │ FastAPI (Render) │
│   Vercel    │                    │  + Playwright*   │
└─────────────┘                    └────────┬─────────┘
                                              │
                                              ▼
                                   ┌──────────────────┐
                                   │ Supabase Postgres │
                                   └──────────────────┘
* Playwright scanning arrives in Phase 2.
```

## Backend layers

- `app/api` — HTTP routers and request/response contracts
- `app/schemas` — Pydantic models
- `app/models` — SQLAlchemy ORM
- `app/services` — business logic
- `app/core` — security, dependencies (SSRF helpers in Phase 2)

## API surface (planned)

| Method | Path | Phase | Description |
|--------|------|-------|-------------|
| GET | `/api/v1/health` | 1 | Health check |
| POST | `/api/v1/auth/register` | 1 | Create account |
| POST | `/api/v1/auth/login` | 1 | JWT login |
| POST | `/api/v1/auth/logout` | 1 | Client token discard hint |
| GET | `/api/v1/auth/me` | 1 | Current user |
| POST | `/api/v1/scans` | 2 | Start scan (async job) |
| GET | `/api/v1/scans` | 4 | Paginated list (`limit`, `offset`, `status`, `q`) |
| GET | `/api/v1/scans/stats` | 4 | Dashboard aggregation |
| GET | `/api/v1/scans/compare` | 4 | Compare two completed scans |
| GET | `/api/v1/scans/{id}` | 3 | Scan detail + violations |
| POST | `/api/v1/scans/{id}/rescan` | 4 | Queue a new scan of the same URL |
| GET | `/api/v1/scans/{id}/report.pdf` | 4 | PDF download from stored data |

## Security strategy (summary)

- **Auth**: bcrypt password hashing, short-lived JWT bearer tokens, per-user data isolation.
- **SSRF** (Phase 2): URL parse → allowlist `http`/`https` → block localhost & RFC1918 & metadata IPs → DNS resolve → re-check IPs → follow redirects with same checks → Playwright request interception.
- **Abuse**: SlowAPI rate limits, scan timeouts, concurrent scan caps, no arbitrary JS execution.
- **Ops**: secrets via environment variables; CORS restricted to configured frontend origins.

## Deployment

- **Frontend**: Vercel static SPA + API proxy env `VITE_API_BASE_URL`.
- **Backend**: Render web service; run Alembic on boot; ephemeral disk — all state in Postgres.
- **DB**: Supabase connection pooling for app; direct/sync URL for migrations.