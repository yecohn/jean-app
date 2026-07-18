# 008 — Agent case folder detail view

## Parent PRD

`issues/prd.md`

## What to build

The "folder" view an agent opens from the dashboard: LLM summary on top (with a regenerate button), then the full interview transcript (question/answer pairs), then a proofs gallery where each proof shows its thumbnail, verdict badge (supports / unclear / contradicts / pending) and rationale, and can be opened full-size and downloaded. The agent can advance the case through its lifecycle (`submitted → in_review → sent → closed`) with the transition reflected immediately in the list view. All in Spanish.

See PRD sections: Solution (agent interface), Implementation Decisions (Case lifecycle, Verdicts, Summary).

## Acceptance criteria

- [ ] Case detail page shows summary, interview transcript, and proofs gallery with verdict badges and rationales
- [ ] Each proof opens full-size and is downloadable
- [ ] Regenerate-summary button calls the regeneration endpoint and refreshes the summary
- [ ] Status can be advanced through `submitted → in_review → sent → closed`; invalid transitions are rejected
- [ ] pytest covers the status-transition endpoint (valid and invalid transitions)

## Blocked by

- Blocked by `issues/005-background-proof-verification.md`
- Blocked by `issues/006-case-summary-generation.md`
- Blocked by `issues/007-agent-case-list-dashboard.md`

## User stories addressed

- User story 19
- User story 20
- User story 21
