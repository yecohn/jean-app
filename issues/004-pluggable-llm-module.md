# 004 — Pluggable LLM module (OpenAI-compatible)

## Parent PRD

`issues/prd.md`

## What to build

A deep, isolated backend module exposing two functions: `verify_proof(narrative, proof) -> Verdict` and `summarize_case(case) -> Summary`. Internally it calls an OpenAI-compatible chat-completions endpoint configured entirely by environment variables (base URL, model name, API key), builds vision messages with base64-encoded images (extracted text for PDFs), requests JSON-mode output in Spanish, and parses responses into typed results: Verdict = `supports | unclear | contradicts` + one-sentence rationale; Summary = structured fields (incident type, date, location, damage description, evidence assessment, follow-up points). Any failure (network, timeout, unparseable output) returns `pending` / no-summary results — the module never raises to callers. This slice is verifiable on its own via its test suite and a small CLI/demo script against any real endpoint.

See PRD sections: Implementation Decisions (LLM module, Verdicts, Summary), user stories 15–16.

## Acceptance criteria

- [ ] Base URL, model, and API key come from environment variables; no provider-specific code paths
- [ ] `verify_proof` sends the narrative + image (base64) or PDF text and returns a typed verdict with rationale in Spanish
- [ ] `summarize_case` returns the structured summary fields in Spanish
- [ ] All failure modes (HTTP error, timeout, malformed JSON) return `pending`/empty results without raising
- [ ] pytest suite mocks the HTTP boundary (e.g. respx) and covers prompt assembly, JSON parsing, verdict mapping, and every failure mode
- [ ] A small script demonstrates the module against a real OpenAI-compatible endpoint

## Blocked by

- Blocked by `issues/001-walking-skeleton.md`

## User stories addressed

- User story 15
- User story 16
