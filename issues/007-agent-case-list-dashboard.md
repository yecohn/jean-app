# 007 — Agent case list dashboard

## Parent PRD

`issues/prd.md`

## What to build

Replace the minimal agent page from the walking skeleton with a real dashboard at `/agent` (Spanish UI): a table of all cases showing reference, client name, incident type, submission date, verification status (aggregate of proof verdicts), and case status; filterable by status and sortable by date. The "create case" flow becomes a proper form (client name, phone, policy number) that ends with a one-click-copy client link — this is the first thing an agent sees, per the PRD's WhatsApp-bridge note.

See PRD sections: Solution (agent interface), Implementation Decisions (Case lifecycle), Further Notes.

## Acceptance criteria

- [ ] `/agent` lists all cases with reference, client name, incident type, submission date, aggregate verification status, and case status
- [ ] List can be filtered by case status and sorted by date
- [ ] Create-case form collects client details and shows the `/claim/<token>` link with a copy button
- [ ] Backend list endpoint supports the filter/sort parameters
- [ ] pytest covers the list endpoint including filtering and sorting

## Blocked by

- Blocked by `issues/001-walking-skeleton.md`

## User stories addressed

- User story 17
- User story 18
- User story 22
- User story 23
