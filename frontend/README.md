# AccessBridge web client

React + TypeScript + Vite SPA. Talks only to the FastAPI `/api/v1` routes.

## Local development

```bash
# Terminal 1 — API
cd backend
.\.venv\Scripts\uvicorn app.main:app --reload --port 8000

# Terminal 2 — UI
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Vite proxies `/api` to `http://127.0.0.1:8000` unless `VITE_API_BASE_URL` is set.

```bash
npm test
npm run build
```

## Environment

See `.env.example`. Production builds should set `VITE_API_BASE_URL` to the public API origin.