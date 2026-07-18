# 005 — Background proof verification wired into the claim flow

## Parent PRD

`issues/prd.md`

## What to build

Connect the LLM module to the live flow. When a proof is uploaded (or at latest on submission), a FastAPI background task calls `verify_proof` with the client's narrative and stores the verdict + rationale on the Proof row; upload/submission latency never waits on the LLM. The client UI polls the case and, when a proof comes back `contradicts` or `unclear`, shows a Spanish warning next to it suggesting the client check or replace it — without blocking submission. Verdicts remain `pending` if the model is down, and submission still succeeds (per PRD demo-day note).

See PRD sections: Implementation Decisions (Verification runs in the background, Verdicts).

## Acceptance criteria

- [ ] Proof upload/submission triggers background verification; the HTTP response does not wait for the LLM
- [ ] Verdict + rationale are persisted per proof and exposed in the case API
- [ ] Client UI polls and displays a Spanish mismatch warning for `contradicts`/`unclear` proofs, with the option to remove/re-upload
- [ ] Submission succeeds even when all verdicts are `pending` (LLM down)
- [ ] pytest (with the LLM HTTP boundary mocked) covers verdict persistence, pending-on-failure, and that verification is non-blocking

## Blocked by

- Blocked by `issues/002-client-guided-interview.md`
- Blocked by `issues/003-proof-upload.md`
- Blocked by `issues/004-pluggable-llm-module.md`

## User stories addressed

- User story 6
- User story 11
- User story 12
