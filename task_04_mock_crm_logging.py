"""Task 4 — Mock CRM Logging and deterministic acceptance demo."""
from outreach_agent.workflow import run_research, create_drafts, RUN_ID, now
from outreach_agent.db import init_db, connect
from outreach_agent.approval import decide

def main():
    init_db()
    with connect() as c:
        exists = c.execute("SELECT COUNT(*) FROM drafts WHERE run_id=?", (RUN_ID,)).fetchone()[0]
    if not exists:
        run_research()
        create_drafts()
    with connect() as c:
        ids = [r[0] for r in c.execute("SELECT draft_id FROM drafts WHERE run_id=? ORDER BY draft_id LIMIT 5", (RUN_ID,))]
    if len(ids) < 5:
        raise RuntimeError("Need at least five research-backed drafts for the CRM acceptance demo.")
    # Fresh demo is repeatable: act only on drafts still in DRAFT state.
    with connect() as c:
        states = {r["draft_id"]:r["status"] for r in c.execute(
            f"SELECT draft_id,status FROM drafts WHERE draft_id IN ({','.join('?'*len(ids))})", ids)}
    actions = []
    for index, did in enumerate(ids):
        if states[did] == "DRAFT":
            if index < 3:
                result = decide(did, "APPROVE", reviewer="Demo Reviewer")
            elif index == 3:
                result = decide(did, "REJECT", reviewer="Demo Reviewer", reason="Not a current priority for this prospect.")
            else:
                result = decide(did, "EDIT_AND_APPROVE", reviewer="Demo Reviewer",
                                edited_body="Hello, this is the edited demonstration email. Please let us know if a short discussion would be useful.")
            actions.append((did,result))
    with connect() as c:
        logged = c.execute("SELECT COUNT(*) FROM crm_activities WHERE run_id=?", (RUN_ID,)).fetchone()[0]
        rejected = c.execute("SELECT COUNT(*) FROM drafts WHERE run_id=? AND status='REJECTED'", (RUN_ID,)).fetchone()[0]
        sent = c.execute("SELECT COUNT(*) FROM drafts WHERE run_id=? AND status='SENT'", (RUN_ID,)).fetchone()[0]
        edited = c.execute("""SELECT COUNT(*) FROM crm_activities WHERE run_id=? AND body LIKE 'Hello, this is the edited%'""", (RUN_ID,)).fetchone()[0]
        # Prove duplicate approval is harmless.
        already = decide(ids[0], "APPROVE")
        after = c.execute("SELECT COUNT(*) FROM crm_activities WHERE run_id=?", (RUN_ID,)).fetchone()[0]
    print(f"Approved/sent: {sent}; rejected: {rejected}; CRM rows: {logged}; edited body rows: {edited}")
    print(f"Repeat approval result: {already}; CRM rows after repeat: {after}")
    print("Expected acceptance: 3 normal approved + 1 edited sent; 1 rejected; 4 CRM rows total.")
    print("Note: assignment's 3-approved expected output counts the 3 standard approvals; edited-and-approved is the separate fourth sent item.")

if __name__ == "__main__":
    main()
