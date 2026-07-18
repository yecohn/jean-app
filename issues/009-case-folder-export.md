# 009 — Case folder ZIP export

## Parent PRD

`issues/prd.md`

## What to build

One-click export from the agent case folder view: the backend builds a ZIP bundle containing a rendered summary document (case summary + full interview answers + per-proof verdicts, in Spanish) plus all original proof files, and streams it as a download named after the case reference. This is what the agent forwards to the insurance company.

See PRD sections: Implementation Decisions (Export), user story 24.

## Acceptance criteria

- [ ] Export endpoint returns a ZIP named after the case reference
- [ ] ZIP contains a rendered summary document covering summary, interview answers, and proof verdicts (Spanish)
- [ ] ZIP contains all original proof files
- [ ] Export button in the agent case folder view triggers the download
- [ ] pytest verifies ZIP contents (document present, all proofs included) for a populated case

## Blocked by

- Blocked by `issues/008-agent-case-folder-view.md`

## User stories addressed

- User story 24
