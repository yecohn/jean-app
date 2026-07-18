# jean-app

MVP para intake de siniestros y carpeta de caso para agentes.

## Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Variables útiles:

- `DATABASE_URL` (por defecto `sqlite:///./jean.db`)
- `UPLOAD_DIR` (por defecto `./uploads`)
- `FRONTEND_BASE_URL` (por defecto `http://localhost:5173`)
- `MAX_UPLOAD_BYTES` (por defecto 10MB)
- `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` para endpoint OpenAI-compatible

Tests:

```bash
cd backend
source .venv/bin/activate
pytest
```

Demo del módulo LLM:

```bash
cd backend
source .venv/bin/activate
LLM_BASE_URL=https://tu-endpoint/v1 LLM_MODEL=tu-modelo LLM_API_KEY=... \
  python demo_llm.py --proof /ruta/a/foto.jpg --content-type image/jpeg
```

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Variables:

- `VITE_API_BASE_URL` (por defecto `http://localhost:8000`)

Rutas principales:

- Agente: `http://localhost:5173/agent`
- Cliente: `http://localhost:5173/claim/<token>`
