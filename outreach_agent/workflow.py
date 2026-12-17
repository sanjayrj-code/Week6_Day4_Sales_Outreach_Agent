
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json

from .db import connect, init_db, ROOT

RUN_ID = "run_2026_001"

MOCK_RESEARCH = {
    "P001": "Northstar Analytics publishes analytics dashboards for mid-sized businesses and highlights faster operational reporting.",
    "P002": "GreenField Logistics provides regional freight coordination and warehouse visibility services.",
    "P003": "BrightPath Health focuses on patient appointment coordination and digital care operations.",
    "P004": "Summit Retail Group operates multi-location retail stores and is investing in inventory visibility.",
    "P005": "BluePeak Finance provides financial planning services for growing businesses.",
    "P006": "UrbanNest Properties manages residential property portfolios and tenant service workflows.",
    "P007": "NovaLearn Education offers online learning programs and course administration tools.",
    "P008": "AeroForge Manufacturing produces precision components and promotes production quality controls.",
    "P009": "Coastal Energy Works provides energy-efficiency consulting for commercial facilities."
}

FIXED_PITCH = (
    "Our team helps organisations streamline repetitive workflows "
    "with practical AI-assisted automation, while keeping people in control."
)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def audit(run_id, step, details, prospect_id=None):
    with connect() as c:
        c.execute(
            """
            INSERT INTO audit_trail
            (run_id, prospect_id, step, details, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (run_id, prospect_id, step, details, now())
        )


def mock_web_search(prospect):
    return MOCK_RESEARCH.get(prospect["prospect_id"])


def _research_one(prospect, run_id):
    audit(
        run_id,
        "research_started",
        "Mock search started",
        prospect["prospect_id"]
    )

    notes = mock_web_search(prospect)
    status = "RESEARCHED" if notes else "NO_RESEARCH"

    with connect() as c:
        c.execute(
            """
            INSERT OR REPLACE INTO research
            (prospect_id, run_id, notes, status, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                prospect["prospect_id"],
                run_id,
                notes or "no research",
                status,
                now()
            )
        )

    audit(
        run_id,
        "research_completed",
        status,
        prospect["prospect_id"]
    )

    return status


def run_research():
    init_db()

    prospects = json.loads(
        (ROOT / "data/prospects.json").read_text(encoding="utf-8")
    )

    with connect() as c:
        c.execute(
            """
            INSERT OR IGNORE INTO runs
            (run_id, started_at, status)
            VALUES (?, ?, ?)
            """,
            (RUN_ID, now(), "RUNNING")
        )

        for p in prospects:
            c.execute(
                """
                INSERT OR REPLACE INTO prospects
                VALUES (?, ?, ?, ?)
                """,
                (
                    p["prospect_id"],
                    p["company"],
                    p["contact_name"],
                    p["industry"]
                )
            )

    audit(
        RUN_ID,
        "run_started",
        "Research workflow started; concurrency_limit=3"
    )

    statuses = []

    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [
            pool.submit(_research_one, p, RUN_ID)
            for p in prospects
        ]

        for future in as_completed(futures):
            statuses.append(future.result())

    researched = statuses.count("RESEARCHED")

    with connect() as c:
        c.execute(
            "UPDATE runs SET status=? WHERE run_id=?",
            ("RESEARCH_COMPLETE", RUN_ID)
        )

    audit(
        RUN_ID,
        "run_completed",
        f"Researched {researched}/{len(prospects)} prospects"
    )

    print(
        f"Researched {researched}/{len(prospects)} prospects "
        f"({len(prospects) - researched} no result)"
    )
    print(f"Run id: {RUN_ID}")

    return RUN_ID


def create_drafts():
    from .models import EmailDraft

    init_db()

    with connect() as c:
        rows = c.execute(
            """
            SELECT
                p.*,
                r.notes,
                r.status AS research_status,
                r.run_id
            FROM prospects p
            JOIN research r
                ON p.prospect_id = r.prospect_id
            WHERE r.run_id = ?
            ORDER BY p.prospect_id
            """,
            (RUN_ID,)
        ).fetchall()

    created = 0
    skipped = 0

    for r in rows:

        # Do not generate an email without research.
        if r["research_status"] != "RESEARCHED":
            audit(
                RUN_ID,
                "draft_skipped",
                "No research available",
                r["prospect_id"]
            )
            continue

        # IDEMPOTENCY FIX:
        # Skip a prospect if a draft already exists for this run.
        with connect() as c:
            existing = c.execute(
                """
                SELECT draft_id
                FROM drafts
                WHERE prospect_id = ? AND run_id = ?
                LIMIT 1
                """,
                (r["prospect_id"], RUN_ID)
            ).fetchone()

        if existing:
            skipped += 1
            continue

        notes = r["notes"]

        subject = f"Workflow ideas for {r['company']}"

        body = (
            f"Hi {r['contact_name'].split()[0]},\n\n"
            f"I came across this note about {r['company']}: "
            f"{notes}\n\n"
            f"{FIXED_PITCH}\n\n"
            "Would you be open to a brief conversation about "
            "whether this could be useful for your team?\n\n"
            "Best,\nSales Team"
        )

        points = [
            notes,
            f"Contact name: {r['contact_name']}",
            f"Industry: {r['industry']}"
        ]

        draft = EmailDraft(
            subject=subject,
            body=body,
            personalisation_points=points
        )

        if notes not in draft.body:
            raise ValueError(
                f"Grounding check failed for {r['company']}"
            )

        with connect() as c:
            c.execute(
                """
                INSERT INTO drafts
                (
                    prospect_id,
                    run_id,
                    subject,
                    body,
                    personalisation_points,
                    status,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, 'DRAFT', ?)
                """,
                (
                    r["prospect_id"],
                    RUN_ID,
                    draft.subject,
                    draft.body,
                    json.dumps(draft.personalisation_points),
                    now()
                )
            )

        audit(
            RUN_ID,
            "draft_created",
            "Grounded Pydantic draft stored as DRAFT",
            r["prospect_id"]
        )

        created += 1

    print(f"Created {created} new grounded drafts")
    print(f"Skipped {skipped} existing drafts")

    return created
