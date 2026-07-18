# Jean App

## Running locally

**Backend** (FastAPI, port 8000):
```bash
cd backend
uv run uvicorn app.main:app --reload
```

**Frontend** (Vite/React, port 5173):
```bash
cd frontend
npm run dev
```

If the frontend fails with a `rolldown` native binding error, reinstall dependencies:
```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

## URLs

| Service  | URL |
|----------|-----|
| Frontend | http://localhost:5173 |
| Backend  | http://localhost:8000 |
| API docs | http://localhost:8000/docs |
