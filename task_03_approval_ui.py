
"""Task 3 — Approval UI."""

from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs
from html import escape

from outreach_agent.db import init_db, connect
from outreach_agent.approval import decide


PAGE = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>Sales Outreach Approval</title>

<style>
body {
    font: 15px Arial;
    max-width: 1000px;
    margin: 35px auto;
    padding: 0 16px;
    background: #f6f8fb;
}

article {
    background: white;
    padding: 18px;
    margin: 16px 0;
    border: 1px solid #dce2ea;
    border-radius: 9px;
}

textarea, input {
    width: 100%;
    padding: 9px;
    margin: 6px 0;
    box-sizing: border-box;
}

button {
    padding: 9px 14px;
    margin: 5px 5px 5px 0;
    cursor: pointer;
}

small {
    color: #555;
}

.status {
    font-weight: bold;
    color: #087443;
}

h1 {
    color: #19324d;
}
</style>
</head>

<body>

<h1>Sales Outreach Agent — Draft Approval</h1>

<p>
Review personalised email drafts before mock sending.
No real emails are sent.
</p>

{cards}

</body>
</html>
"""


def render():

    with connect() as c:

        rows = c.execute("""
            SELECT
                d.*,
                p.company,
                p.contact_name,
                r.notes
            FROM drafts d
            JOIN prospects p
                ON p.prospect_id = d.prospect_id
            LEFT JOIN research r
                ON r.prospect_id = d.prospect_id
                AND r.run_id = d.run_id
            WHERE d.status = 'DRAFT'
            ORDER BY d.draft_id
        """).fetchall()

    cards = []

    for draft in rows:

        draft_id = draft["draft_id"]

        company = escape(draft["company"])
        contact = escape(draft["contact_name"])
        notes = escape(draft["notes"] or "No research available")

        subject = escape(draft["subject"], quote=True)
        body = escape(draft["body"])

        card = f"""
        <article>

            <h2>{company}</h2>

            <small>
                Draft #{draft_id} |
                Contact: {contact} |
                <span class="status">DRAFT</span>
            </small>

            <h3>Research Summary</h3>

            <p>{notes}</p>

            <form method="post" action="/decision">

                <input
                    type="hidden"
                    name="draft_id"
                    value="{draft_id}"
                >

                <label><b>Email Subject</b></label>

                <input
                    type="text"
                    name="subject"
                    value="{subject}"
                >

                <label><b>Email Body</b></label>

                <textarea
                    name="body"
                    rows="9"
                >{body}</textarea>

                <label><b>Reviewer</b></label>

                <input
                    type="text"
                    name="reviewer"
                    value="Demo Reviewer"
                    required
                >

                <button
                    type="submit"
                    name="decision"
                    value="approve"
                >
                    Approve
                </button>

                <button
                    type="submit"
                    name="decision"
                    value="edit"
                >
                    Edit and Approve
                </button>

                <label><b>Rejection Reason</b></label>

                <input
                    type="text"
                    name="reason"
                    placeholder="Enter reason for rejection"
                >

                <button
                    type="submit"
                    name="decision"
                    value="reject"
                >
                    Reject
                </button>

            </form>

        </article>
        """

        cards.append(card)

    if not cards:

        cards.append("""
        <article>
            <h2>No Pending Drafts</h2>
            <p>There are currently no drafts with DRAFT status.</p>
        </article>
        """)

    # IMPORTANT:
    # Use replace instead of format.
    # This prevents CSS braces from causing KeyError.
    return PAGE.replace("{cards}", "".join(cards))


class Handler(BaseHTTPRequestHandler):

    def do_GET(self):

        if self.path.split("?")[0] == "/":

            page = render()

            self.send_response(200)

            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8"
            )

            self.end_headers()

            self.wfile.write(page.encode("utf-8"))

        else:

            self.send_error(404)

    def do_POST(self):

        if self.path != "/decision":

            self.send_error(404)
            return

        length = int(self.headers.get("Content-Length", 0))

        form = parse_qs(
            self.rfile.read(length).decode("utf-8")
        )

        def get_value(key):
            return form.get(key, [""])[0].strip()

        try:

            draft_id = int(get_value("draft_id"))

            action = get_value("decision")

            reviewer = get_value("reviewer") or "Demo Reviewer"

            reason = get_value("reason")

            body = get_value("body")

            mapping = {
                "approve": "APPROVE",
                "edit": "EDIT_AND_APPROVE",
                "reject": "REJECT"
            }

            if action not in mapping:
                raise ValueError("Invalid decision")

            result = decide(
                draft_id=draft_id,
                decision=mapping[action],
                reviewer=reviewer,
                reason=reason or None,
                edited_body=body if action == "edit" else None
            )

            message = f"Decision result: {result}"

        except Exception as error:

            message = f"Could not apply decision: {error}"

        response = f"""
        <!doctype html>
        <html>
        <head>
            <title>Approval Result</title>
        </head>
        <body style="font-family:Arial; padding:30px;">

            <h2>{escape(message)}</h2>

            <p>
                <a href="/">Return to Pending Drafts</a>
            </p>

        </body>
        </html>
        """

        self.send_response(200)

        self.send_header(
            "Content-Type",
            "text/html; charset=utf-8"
        )

        self.end_headers()

        self.wfile.write(response.encode("utf-8"))

    def log_message(self, fmt, *args):

        print("UI:", fmt % args)


if __name__ == "__main__":

    init_db()

    print("Approval UI: http://127.0.0.1:8000")

    server = HTTPServer(
        ("127.0.0.1", 8000),
        Handler
    )

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        print("\nApproval UI stopped.")

        server.server_close()
