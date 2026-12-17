"""Task 2 — Draft Personalised Emails."""
import csv, json
from outreach_agent.workflow import create_drafts, RUN_ID
from outreach_agent.db import connect, ROOT

def export_submission():
    with connect() as c:
        rows = c.execute("""SELECT p.company,p.contact_name,p.industry,d.subject,d.body,d.personalisation_points
        FROM drafts d JOIN prospects p ON p.prospect_id=d.prospect_id
        WHERE d.run_id=? ORDER BY d.draft_id LIMIT 3""", (RUN_ID,)).fetchall()
    out = ["# Three sample personalised drafts\n"]
    for i, r in enumerate(rows, 1):
        out += [f"## Sample {i}: {r['company']}", f"**Contact:** {r['contact_name']}  ",
                f"**Industry:** {r['industry']}  ", f"**Subject:** {r['subject']}\n",
                r["body"], f"\n**Personalisation points:** {r['personalisation_points']}\n"]
    (ROOT / "reports/task_06_three_sample_drafts.md").write_text("\n".join(out), encoding="utf-8")

if __name__ == "__main__":
    create_drafts()
    export_submission()
