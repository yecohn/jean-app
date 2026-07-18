# 001 — Walking skeleton: monorepo, case model, token link end-to-end

## Parent PRD

`issues/prd.md`

## What to build

The thinnest possible end-to-end path through every layer, proving the architecture works: a FastAPI backend with SQLite (SQLAlchemy) and a React (Vite) frontend in one repo. An agent can create a case (client name, phone, policy number) via a minimal `/agent` page; the backend persists a Client and a Case with a UUID token and `draft` status, and returns the client link `/claim/<token>`. Opening that link shows a placeholder client page that fetches and displays the case (proving token-based access works); a wrong token yields a not-found page. Include a backend health endpoint, dev setup docs (how to run both servers), and CORS wiring.

See PRD sections: Implementation Decisions (Architecture, Database, Case lifecycle, Auth).

## Acceptance criteria

- [ ] `backend/` (FastAPI + SQLAlchemy + SQLite) and `frontend/` (React + Vite) run locally with documented commands
- [ ] POST case-creation endpoint persists Client + Case with UUID token, status `draft`, and returns the token
- [ ] GET case-by-token endpoint returns case data; unknown token returns 404
- [ ] Minimal agent page creates a case and displays a copyable `/claim/<token>` link
- [ ] `/claim/<token>` client page loads the case via the API; bad token shows a not-found state
- [ ] pytest suite covers case creation and token access (valid + invalid) via FastAPI TestClient

## Blocked by

None - can start immediately.

## User stories addressed

- User story 1
- User story 22
- User story 23
