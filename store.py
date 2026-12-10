"""SQLite queue and review decisions."""
import json
import sqlite3
from contextlib import closing

from workflow import fingerprint


class Queue:
    def __init__(self, path):
        self.path = path
        with closing(self.connect()) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS handoffs (
                    id INTEGER PRIMARY KEY,
                    fingerprint TEXT UNIQUE NOT NULL,
                    request TEXT NOT NULL,
                    draft TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('needs_details', 'pending', 'approved', 'returned'))
                )
            """)

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    @staticmethod
    def item(row):
        return {
            "id": row["id"],
            "request": json.loads(row["request"]),
            "draft": json.loads(row["draft"]),
            "status": row["status"],
        }

    def submit(self, fields, draft_request):
        key = fingerprint(fields)
        query = "SELECT * FROM handoffs WHERE fingerprint = ?"
        with closing(self.connect()) as db:
            existing = db.execute(query, (key,)).fetchone()
            if existing:
                return self.item(existing)
            draft = draft_request(fields)
            status = "needs_details" if draft["questions"] else "pending"
            with db:
                db.execute(
                    "INSERT OR IGNORE INTO handoffs (fingerprint, request, draft, status) VALUES (?, ?, ?, ?)",
                    (key, json.dumps(fields), json.dumps(draft), status),
                )
                return self.item(db.execute(query, (key,)).fetchone())

    def list(self):
        with closing(self.connect()) as db:
            return [self.item(row) for row in db.execute("SELECT * FROM handoffs ORDER BY id DESC LIMIT 100")]

    def review(self, item_id, decision):
        if decision not in ("approved", "returned"):
            raise ValueError("Choose approved or returned.")
        with closing(self.connect()) as db, db:
            result = db.execute(
                "UPDATE handoffs SET status = ? WHERE id = ? AND status = 'pending'",
                (decision, item_id),
            )
            row = db.execute("SELECT * FROM handoffs WHERE id = ?", (item_id,)).fetchone()
            if row is None:
                raise KeyError(item_id)
            if not result.rowcount and row["status"] != decision:
                raise ValueError("Only a pending handoff can be reviewed.")
            return self.item(row)
