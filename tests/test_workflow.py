
import pytest

import outreach_agent.db as db
from outreach_agent.workflow import (
    run_research,
    create_drafts,
    RUN_ID
)
from outreach_agent.approval import decide


def test_full_workflow_and_state_machine(tmp_path, monkeypatch):

    # Use a separate temporary database for every test.
    monkeypatch.setattr(
        db,
        "DB_PATH",
        tmp_path / "test_sales_outreach.db"
    )

    db.init_db()

    run_research()

    created = create_drafts()

    assert created == 9

    with db.connect() as c:

        research = c.execute(
            """
            SELECT status, COUNT(*) AS n
            FROM research
            WHERE run_id = ?
            GROUP BY status
            """,
            (RUN_ID,)
        ).fetchall()

        counts = {
            r["status"]: r["n"]
            for r in research
        }

        assert counts["RESEARCHED"] == 9
        assert counts["NO_RESEARCH"] == 1

        draft_count = c.execute(
            "SELECT COUNT(*) FROM drafts WHERE run_id=?",
            (RUN_ID,)
        ).fetchone()[0]

        assert draft_count == 9

        ids = [
            r[0] for r in c.execute(
                """
                SELECT draft_id
                FROM drafts
                WHERE run_id=?
                ORDER BY draft_id
                LIMIT 5
                """,
                (RUN_ID,)
            )
        ]

    # Repeat creation must not create duplicate drafts.
    assert create_drafts() == 0

    with db.connect() as c:
        assert c.execute(
            "SELECT COUNT(*) FROM drafts WHERE run_id=?",
            (RUN_ID,)
        ).fetchone()[0] == 9

    # Approve and send.
    assert decide(ids[0], "APPROVE") == "SENT"

    # Duplicate approval must not duplicate CRM records.
    assert decide(ids[0], "APPROVE") == "ALREADY_SENT"

    # Reject with reason.
    assert decide(
        ids[1],
        "REJECT",
        reason="Not relevant"
    ) == "REJECTED"

    # Edit and approve.
    assert decide(
        ids[2],
        "EDIT_AND_APPROVE",
        edited_body="Edited, grounded demo body."
    ) == "SENT"

    with db.connect() as c:

        assert c.execute(
            "SELECT COUNT(*) FROM crm_activities WHERE draft_id=?",
            (ids[0],)
        ).fetchone()[0] == 1

        assert c.execute(
            "SELECT status FROM drafts WHERE draft_id=?",
            (ids[1],)
        ).fetchone()[0] == "REJECTED"

        assert c.execute(
            "SELECT body FROM crm_activities WHERE draft_id=?",
            (ids[2],)
        ).fetchone()[0] == "Edited, grounded demo body."

        assert c.execute(
            "SELECT COUNT(*) FROM crm_activities WHERE run_id=?",
            (RUN_ID,)
        ).fetchone()[0] == 2
