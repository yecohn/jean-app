# 003 — Proof upload with validation and thumbnails

## Parent PRD

`issues/prd.md`

## What to build

Multi-file proof upload on the client page. The backend accepts multipart uploads (JPEG, PNG, PDF; size limit enforced) for a case in `draft`, stores files on disk under a per-case directory, records Proof rows (filename, content type, size, initial verdict `pending`), and serves the files back. The client UI shows upload progress, thumbnails for images and an icon for PDFs, and lets the client remove a proof before submission. Uploads are rejected for non-draft cases and invalid types/sizes with clear Spanish error messages.

See PRD sections: Implementation Decisions (Uploads, Verdicts).

## Acceptance criteria

- [ ] Upload endpoint validates type (JPEG/PNG/PDF) and size, stores the file per-case on disk, and creates a Proof row with verdict `pending`
- [ ] Files are retrievable via a backend URL scoped to the case token
- [ ] Client UI supports multiple uploads with progress, image thumbnails, PDF icon, and delete-before-submit
- [ ] Invalid type/oversized files and uploads to non-draft cases are rejected with Spanish error messages
- [ ] pytest covers happy path, type/size validation, non-draft rejection, and file retrieval

## Blocked by

- Blocked by `issues/001-walking-skeleton.md`

## User stories addressed

- User story 4
- User story 5
