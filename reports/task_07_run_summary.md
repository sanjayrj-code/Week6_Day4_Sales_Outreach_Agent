# Task 1–4 run summary

## Research
- Run ID: `run_2026_001`
- Prospects loaded: 10
- Mock search results: 9
- No result: 1 (`P010`, Cedar & Stone), persisted as `NO_RESEARCH` with notes `no research`
- Concurrency cap: 3 workers
- Every start/completion and workflow milestone is written to `audit_trail`.

## Drafting
- Nine research-backed drafts are created and stored as `DRAFT`.
- Each draft has Pydantic-validated `subject`, `body`, and `personalisation_points`.
- Company-specific statement is copied verbatim from that prospect's research notes; fixed pitch is identical for all.
- Three sample drafts are in `task_06_three_sample_drafts.md`.
- Five drafts are manually rated in `task_05_manual_evaluation.csv`.

## Approval and CRM
- Approval UI lists DRAFT records with company, research summary, subject and body.
- Actions: Approve, Edit and Approve, Reject with required reason.
- Decision records include reviewer, UTC timestamp and reason.
- State flow: DRAFT → APPROVED → SENT; or DRAFT → REJECTED. Sending only occurs after approval.
- CRM `draft_id` is UNIQUE; repeat approval of SENT draft returns `ALREADY_SENT` and does not duplicate a CRM row.
- CRM activities include prospect ID, subject, body, sent timestamp and run ID.
- Mock sender writes to SQLite only; it never sends real email.
