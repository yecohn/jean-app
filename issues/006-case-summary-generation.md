# 006 — Case summary generation on submission

## Parent PRD

`issues/prd.md`

## What to build

When a client submits a case, a background task calls `summarize_case` with the full interview and proof-verdict context and stores the structured summary (incident type, date, location, damage description, evidence assessment, follow-up points) on the case. Add an endpoint to regenerate the summary on demand (used later by the agent UI, but callable/verifiable now via the API). A missing summary (LLM down) leaves the case usable; regeneration can fill it in later.

See PRD sections: Implementation Decisions (Summary), user stories 13–14.

## Acceptance criteria

- [ ] Submission triggers background summary generation; the structured summary is persisted on the case and exposed in the case API
- [ ] Summary includes evidence assessment and explicit follow-up points / red flags
- [ ] A regenerate endpoint recomputes and replaces the stored summary
- [ ] LLM failure leaves the summary empty without breaking submission; regeneration works afterwards
- [ ] pytest (LLM mocked) covers generation on submit, regeneration, and failure tolerance

## Blocked by

- Blocked by `issues/002-client-guided-interview.md`
- Blocked by `issues/004-pluggable-llm-module.md`

## User stories addressed

- User story 13
- User story 14
