# 002 — Client guided interview (Spanish chat-stepper)

## Parent PRD

`issues/prd.md`

## What to build

The structured interview a policyholder completes on `/claim/<token>`. The backend defines a fixed question flow (incident type, date, location, free-text description, damaged items, contact details) and stores each answer individually (InterviewAnswer). The frontend renders it as a mobile-friendly, chat-style stepper entirely in Spanish, with a recap screen where the client can edit answers before submitting. Submitting moves the case from `draft` to `submitted` and shows a confirmation with the case reference. Reopening the link on a `draft` case resumes where the client left off; on a `submitted` case it shows the confirmation.

See PRD sections: Implementation Decisions (Interview, Case lifecycle, Language).

## Acceptance criteria

- [ ] Backend exposes the question flow and persists answers per question; answers survive page reloads (resume works)
- [ ] Chat-style stepper in Spanish walks through all questions, including free-text incident description and contact details
- [ ] Recap screen shows all answers and allows editing before submission
- [ ] Submission transitions the case `draft → submitted` and returns/displays a case reference number
- [ ] Submitted cases show a read-only confirmation instead of the interview
- [ ] pytest covers answer persistence, resume, submission transition, and rejection of answers on non-draft cases

## Blocked by

- Blocked by `issues/001-walking-skeleton.md`

## User stories addressed

- User story 2
- User story 3
- User story 7
- User story 8
- User story 9
- User story 10
