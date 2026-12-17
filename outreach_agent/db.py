from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "sales_outreach.db"

def connect():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY, started_at TEXT NOT NULL, status TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS prospects (
            prospect_id TEXT PRIMARY KEY, company TEXT NOT NULL,
            contact_name TEXT NOT NULL, industry TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS research (
            id INTEGER PRIMARY KEY AUTOINCREMENT, prospect_id TEXT NOT NULL,
            run_id TEXT NOT NULL, notes TEXT NOT NULL, status TEXT NOT NULL,
            created_at TEXT NOT NULL, UNIQUE(prospect_id, run_id),
            FOREIGN KEY(prospect_id) REFERENCES prospects(prospect_id),
            FOREIGN KEY(run_id) REFERENCES runs(run_id)
        );
        CREATE TABLE IF NOT EXISTS drafts (
            draft_id INTEGER PRIMARY KEY AUTOINCREMENT, prospect_id TEXT NOT NULL,
            run_id TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL,
            personalisation_points TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'DRAFT',
            created_at TEXT NOT NULL, sent_at TEXT,
            FOREIGN KEY(prospect_id) REFERENCES prospects(prospect_id),
            FOREIGN KEY(run_id) REFERENCES runs(run_id)
        );
        CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, draft_id INTEGER NOT NULL,
            decision TEXT NOT NULL, reviewer TEXT NOT NULL, decided_at TEXT NOT NULL,
            reason TEXT, FOREIGN KEY(draft_id) REFERENCES drafts(draft_id)
        );
        CREATE TABLE IF NOT EXISTS crm_activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT, prospect_id TEXT NOT NULL,
            email_subject TEXT NOT NULL, body TEXT NOT NULL, sent_at TEXT NOT NULL,
            run_id TEXT NOT NULL, draft_id INTEGER NOT NULL UNIQUE,
            FOREIGN KEY(draft_id) REFERENCES drafts(draft_id)
        );
        CREATE TABLE IF NOT EXISTS audit_trail (
            id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT NOT NULL,
            prospect_id TEXT, step TEXT NOT NULL, details TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY(run_id) REFERENCES runs(run_id)
        );
        """)
