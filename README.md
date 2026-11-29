# AccessBridge

Automated web accessibility testing and remediation platform for developers.

## Status

**Phase 5** — Production-safe scan mode, SSRF hardening, security audit, free-tier deploy docs.

**Phase 4** — Server-side scan comparison, PDF reports, dashboard stats, paginated history, rescan lineage.

**Phase 3** — React SPA (auth, dashboard, scan workflow, history).

**Phase 2** — Playwright + axe-core scanning, SSRF guards, background workers, scan API.

**Phase 1** — Backend foundation, database schema, JWT authentication.

## Quick start (local)

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env   # edit JWT and DATABASE URLs as needed
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

Default dev DB: SQLite file `accessbridge.db` (set `DATABASE_URL` to Supabase for Postgres).

### Migrations (Postgres / production)

```bash
cd backend
export DATABASE_URL_SYNC=postgresql+psycopg://...
alembic upgrade head
```

### Tests

```bash
cd backend
pip install -r requirements.txt
playwright install chromium
pytest -q
```

### Scanner POC (controlled test site)

```bash
# Terminal 1
python test-site/server.py --port 8765

# Terminal 2
cd backend
set SCAN_ALLOW_PRIVATE_TARGETS=true
python scripts/run_scan.py http://127.0.0.1:8765/ --pretty
```

### Scan API (authenticated)

```bash
# POST /api/v1/scans  {"url":"..."}
# GET  /api/v1/scans/{id}
```

## Repository layout

```
AccessBridge/
├── backend/          # FastAPI application
├── frontend/         # React app (Phase 3+)
├── test-site/        # Controlled a11y test pages (Phase 2)
├── docs/             # Architecture notes
├── render.yaml       # Render deployment blueprint
└── .env.example
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

UI: http://localhost:5173 (proxies `/api` to the FastAPI process).

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for full system design.

## Deployment

- **API**: Render (`render.yaml`) — health check `/api/v1/health`
- **DB**: Supabase PostgreSQL — provide `DATABASE_URL` (asyncpg) and `DATABASE_URL_SYNC` (psycopg) for Alembic
- **UI**: Vercel (added in later phases)

Do not commit `.env` or production secrets.