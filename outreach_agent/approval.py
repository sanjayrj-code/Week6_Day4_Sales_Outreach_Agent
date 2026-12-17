
from .db import connect
from .workflow import now


def decide(
    draft_id,
    decision,
    reviewer="Demo Reviewer",
    reason=None,
    edited_body=None
):
    decision = decision.upper()

    if decision not in {"APPROVE", "EDIT_AND_APPROVE", "REJECT"}:
        raise ValueError("Invalid decision")

    if decision == "REJECT" and not (reason and reason.strip()):
        raise ValueError("A rejection reason is required")

    with connect() as c:

        draft = c.execute(
            "SELECT * FROM drafts WHERE draft_id=?",
            (draft_id,)
        ).fetchone()

        if not draft:
            raise ValueError("Draft not found")

        if draft["status"] == "SENT":
            return "ALREADY_SENT"

        if draft["status"] != "DRAFT":
            raise ValueError(
                f"Draft is {draft['status']} and cannot be actioned"
            )

        # Reject draft
        if decision == "REJECT":

            c.execute(
                "UPDATE drafts SET status='REJECTED' WHERE draft_id=?",
                (draft_id,)
            )

        else:

            # Edit email before approval
            if decision == "EDIT_AND_APPROVE":

                if not edited_body or not edited_body.strip():
                    raise ValueError("Edited body is required")

                c.execute(
                    "UPDATE drafts SET body=? WHERE draft_id=?",
                    (edited_body, draft_id)
                )

            # Approve draft
            c.execute(
                "UPDATE drafts SET status='APPROVED' WHERE draft_id=?",
                (draft_id,)
            )

        # Record reviewer decision
        c.execute(
            """
            INSERT INTO decisions
            (draft_id, decision, reviewer, decided_at, reason)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                draft_id,
                decision,
                reviewer,
                now(),
                reason
            )
        )

        # IMPORTANT: Write audit using the SAME connection.
        c.execute(
            """
            INSERT INTO audit_trail
            (run_id, prospect_id, step, details, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                draft["run_id"],
                draft["prospect_id"],
                "approval_decision",
                f"{decision}; reviewer={reviewer}; reason={reason or ''}",
                now()
            )
        )

        # Rejected emails must never enter CRM.
        if decision == "REJECT":
            return "REJECTED"

        # Only approved emails can be sent.
        current = c.execute(
            "SELECT * FROM drafts WHERE draft_id=?",
            (draft_id,)
        ).fetchone()

        sent_at = now()

        # Idempotent CRM logging.
        c.execute(
            """
            INSERT OR IGNORE INTO crm_activities
            (prospect_id, email_subject, body, sent_at, run_id, draft_id)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                current["prospect_id"],
                current["subject"],
                current["body"],
                sent_at,
                current["run_id"],
                draft_id
            )
        )

        # Update final status.
        c.execute(
            """
            UPDATE drafts
            SET status='SENT', sent_at=?
            WHERE draft_id=?
            """,
            (sent_at, draft_id)
        )

        # Log sending in the same transaction.
        c.execute(
            """
            INSERT INTO audit_trail
            (run_id, prospect_id, step, details, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                draft["run_id"],
                draft["prospect_id"],
                "mock_email_sent_and_crm_logged",
                "Mock sender: email saved in CRM; no real email sent",
                sent_at
            )
        )

        return "SENT"
