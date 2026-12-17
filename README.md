# Week 6 Day 4 — Sales Outreach Agent

A complete, local, mock implementation of both uploaded assignment sheets:
- Part 1: prospect research with concurrency limit 3, missing-result handling, SQLite persistence, audit trail, grounded Pydantic email drafts, and five-draft evaluation.
- Part 2: draft approval UI, edit/reject decisions, mock sending, idempotent CRM logging, and audit linkage.

## Requirements
- Python 3.10+
- `pip install -r requirements.txt`

## Run (Windows PowerShell)
```powershell
cd Week6_Day4_Sales_Outreach_Agent
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python task_01_research_step.py
python task_02_personalised_email_drafts.py
python task_04_mock_crm_logging.py
python task_03_approval_ui.py
```
Open http://127.0.0.1:8000 in your browser. The approval UI shows pending drafts and provides Approve, Edit & Approve, and Reject actions. Reviewer defaults to `Demo Reviewer`; rejection reason is required.

If PowerShell blocks activation, run:
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`

## Expected demo
- 10 prospects processed; 9 researched and 1 marked `no research`.
- Research tasks run with at most 3 concurrent workers.
- 10 grounded drafts stored as `DRAFT`; five are rated in `reports/task_05_manual_evaluation.csv`.
- Demo CRM test: 3 approved/sent/logged, 1 rejected/no CRM row, 1 edited/sent/logged with edited body.
- Re-approving an already sent draft does not create a duplicate CRM row.

## Assignment deliverables
- `task_01_research_step.py` — Task 1, Research Step
- `task_02_personalised_email_drafts.py` — Task 2, Draft Personalised Emails
- `task_03_approval_ui.py` — Task 3, Approval UI
- `task_04_mock_crm_logging.py` — Task 4, Mock CRM Logging
- `reports/` — sample drafts, manual ratings, and run summary
- `tests/` — automated checks

All research is deterministic mock data; no real websites are contacted and no real emails are sent.
