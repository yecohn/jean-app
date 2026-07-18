# PRD — Insurance Claim Intake & Case Folder MVP ("jean-app")

## Problem Statement

When a sinister (siniestro — e.g. a flood, fire, water damage) happens to a policyholder, they currently report it to an insurance agent over WhatsApp: they send photos of the damage plus a free-form text explanation of what happened. The agent then has to manually reconstruct a coherent case from this messy thread — download the pictures, extract the story, check that the story and the pictures are consistent, organize everything into a folder, write a summary, and forward it to the insurance company. Agents waste a large amount of time on this repetitive assembly work, and the quality of the resulting case folder depends entirely on how disciplined each agent is.

## Solution

A web application with one backend and one frontend exposing two interfaces:

1. **Client interface** — a guided, chat-style interview (in Spanish) where the policyholder explains what happened, answers structured follow-up questions, and uploads photo/document proofs. An LLM checks that the uploaded proofs are consistent with the narrative and flags mismatches before the case is submitted.
2. **Agent interface** — a case dashboard where the agent sees every submitted case as a well-organized folder: an LLM-generated summary of the incident, the full structured interview, all proofs with per-proof consistency verdicts, and a status they can advance as they process the case.

The backend (FastAPI + SQLite) registers clients and cases, stores uploads, and talks to an LLM through a single pluggable OpenAI-compatible interface (so the model can be Claude, Qwen, OpenAI, or any self-hosted endpoint via a configurable base URL). Access is link-based: each case has a unique token URL for the client; no login system in the MVP.

## The 3 Main Features

- **F1 — Guided Claim Interview & Proof Upload (client UI):** chat-style structured interview that collects the incident narrative and metadata, plus multi-file upload of proofs, creating a case in the database.
- **F2 — LLM Claim Verification & Case Summary:** for each proof, the LLM (vision-capable, OpenAI-compatible) judges whether it supports the client's narrative and produces a per-proof verdict; on submission it generates a structured case summary for the agent.
- **F3 — Agent Case Folder Dashboard (agent UI):** list of all cases with status, and a case-detail "folder" view showing the summary, the interview transcript, and all proofs with verdicts; the agent can update case status and export the folder.

## User Stories

### Client — reporting a sinister
1. As a policyholder, I want to open a claim via a simple web link, so that I don't need to install anything or create an account.
2. As a policyholder, I want to be interviewed step-by-step in Spanish (what happened, when, where, what was damaged, estimated impact), so that I don't forget to provide information the insurer needs.
3. As a policyholder, I want to describe the incident in my own words in a free-text field, so that the nuance of my situation is captured.
4. As a policyholder, I want to upload multiple photos and documents (JPG/PNG/PDF) as proof, so that my claim is supported by evidence.
5. As a policyholder, I want to see upload progress and thumbnails of what I attached, so that I'm confident my proofs were received.
6. As a policyholder, I want the system to tell me immediately if a proof doesn't seem to match my story (e.g. a photo of a car when I reported a flood), so that I can fix mistakes before submitting.
7. As a policyholder, I want to review a recap of my answers and proofs before submitting, so that I can correct anything wrong.
8. As a policyholder, I want a confirmation with a case reference number after submitting, so that I can follow up with my agent.
9. As a policyholder, I want to provide my contact details (name, phone, policy number) during the interview, so that the agent knows who I am and can reach me.
10. As a policyholder, I want to resume an unfinished claim via my unique link, so that I don't lose my answers if I close the browser.

### LLM verification
11. As a policyholder, I want each uploaded proof checked against my narrative, so that my case is coherent when it reaches the agent.
12. As an agent, I want a per-proof verdict (supports / unclear / contradicts, with a short explanation), so that I can immediately see which evidence is solid and which needs follow-up.
13. As an agent, I want an auto-generated case summary (incident type, date, location, damages, evidence assessment, red flags), so that I understand a case in 30 seconds without reading the whole interview.
14. As an agent, I want the LLM to flag inconsistencies or missing evidence as explicit follow-up points, so that I know what to ask the client next.
15. As an operator, I want the LLM behind a single OpenAI-compatible interface with configurable base URL, model name, and API key, so that I can swap Claude / Qwen / OpenAI / self-hosted vLLM without code changes.
16. As an operator, I want LLM failures handled gracefully (proof marked "pending verification" rather than blocking submission), so that a model outage never blocks a client from filing a claim.

### Agent — case folder dashboard
17. As an agent, I want a list of all cases with reference, client name, incident type, submission date, verification status, and case status, so that I can triage my workload at a glance.
18. As an agent, I want to filter/sort the case list by status and date, so that I can find what needs attention first.
19. As an agent, I want a case-detail view organized like a folder (summary on top, then interview answers, then proofs gallery with verdicts), so that everything is in one place instead of a WhatsApp thread.
20. As an agent, I want to view each proof full-size and download it, so that I can inspect evidence closely.
21. As an agent, I want to advance a case through statuses (new → in review → sent to insurer → closed), so that the team knows where each case stands.
22. As an agent, I want to create a new case and get its unique client link, so that I can send it to a policyholder over WhatsApp when they first contact me.
23. As an agent, I want to copy the client link with one click, so that dispatching a new claim takes seconds.
24. As an agent, I want an export of the case folder (summary + answers + proofs) as a single downloadable bundle, so that I can forward it to the insurance company.

## Implementation Decisions

- **Architecture:** one FastAPI backend, one React (Vite) frontend with client routes (`/claim/<token>`) and agent routes (`/agent`), talking over a JSON REST API. Uploads served by the backend.
- **Database:** SQLite via SQLAlchemy (models: Client, Case, InterviewAnswer, Proof). Schema designed so a later move to Postgres is a connection-string change.
- **Case lifecycle:** a case is created by an agent (or a public "new claim" entry point), gets a UUID token; client fills it via the token link; statuses: `draft` (client filling) → `submitted` → `in_review` → `sent` → `closed`.
- **Interview:** fixed structured question flow defined in the backend (incident type, date, location, description, damaged items, contact info) rendered as a chat-style stepper; answers stored individually so the flow can evolve.
- **Uploads:** multipart upload to the backend, files stored on local disk under a per-case directory, metadata in DB. Accepted types: JPEG, PNG, PDF; size limit enforced.
- **LLM module (deep module #1):** a single `verify_proof(narrative, proof) -> Verdict` and `summarize_case(case) -> Summary` interface. Internally builds vision messages (base64 images) and calls an OpenAI-compatible chat-completions endpoint (base URL, model, key from environment). Returns typed results parsed from JSON-mode responses; failures return `pending` verdicts, never exceptions to callers.
- **Verdicts:** enum `supports | unclear | contradicts | pending` + one-sentence rationale, stored per proof.
- **Summary:** structured JSON (incident type, date, location, damage description, evidence assessment, follow-up points) generated at submission time and stored on the case; regenerable on demand from the agent UI.
- **Verification runs in the background** (FastAPI background tasks) so upload/submission latency doesn't depend on the LLM; frontend polls case state.
- **Auth:** none in MVP. Client access is by unguessable case token; agent routes unprotected (deployment assumed internal/demo).
- **Language:** all client-facing UI copy in Spanish; agent UI in Spanish; LLM prompts instruct Spanish-language outputs.
- **Export:** ZIP bundle containing a rendered summary document plus original proof files.

## Testing Decisions

- Good tests exercise external behavior through public interfaces (API endpoints, module functions), not implementation internals; LLM calls are faked at the HTTP boundary (mock OpenAI-compatible server / respx) so tests are deterministic and offline.
- **Modules to test:**
  - LLM module: prompt assembly, JSON-response parsing, verdict mapping, failure → `pending` behavior (with mocked HTTP).
  - Case API: create case, answer interview, upload proof (type/size validation), submit, status transitions, token-based access (wrong token → 404).
  - Summary/verdict persistence: submission triggers verification and summary storage.
- Frontend tested manually for the MVP (no automated UI tests).
- No prior art in the repo (greenfield); backend tests use pytest + FastAPI TestClient.

## Out of Scope

- WhatsApp integration (Twilio/Meta API) — the link is *sent over* WhatsApp manually by the agent, but the app does not connect to WhatsApp.
- Authentication, user management, roles, multi-tenancy.
- Payments, policy validation against a real insurer system, fraud scoring beyond the consistency verdicts.
- Email/SMS notifications.
- Mobile apps (the web UI must simply be mobile-friendly, since clients will open the link from WhatsApp on a phone).
- Internationalization framework — Spanish copy is hardcoded for the MVP.
- Production hardening: rate limiting, virus scanning of uploads, object storage (S3), Postgres.

## Further Notes

- The LLM base URL/model/key come from environment variables; a vision-capable model is required for image verdicts (e.g. Claude, GPT-4o, Qwen-VL behind vLLM). PDFs are verified from extracted text in the MVP.
- The agent-side "create case + copy link" flow is the bridge to today's WhatsApp workflow and should be the first thing an agent sees.
- Feature cut for demo day: F1 and F3 work end-to-end even if F2's model is down (verdicts show as "pending"), by design.
