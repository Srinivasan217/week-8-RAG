import sqlite3
import json
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent.parent / "memory" / "approvals.db"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_approval_db():
    """Create the pending actions table if it does not exist."""

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pending_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                action_input TEXT NOT NULL,
                risk_level TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def create_pending_action(
    run_id,
    tool_name,
    action_input,
    risk_level,
):
    """Store an action that requires approval."""

    initialize_approval_db()

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO pending_actions
            (run_id, tool_name, action_input, risk_level, status)
            VALUES (?, ?, ?, ?, 'pending')
            """,
            (
                run_id,
                tool_name,
                json.dumps(action_input),
                risk_level,
            ),
        )

        return cursor.lastrowid


def get_pending_actions():
    """Return actions waiting for approval."""

    initialize_approval_db()

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM pending_actions
            WHERE status = 'pending'
            ORDER BY id
            """
        ).fetchall()

        return [dict(row) for row in rows]


def get_action_by_id(action_id):
    """Retrieve a single approval action."""

    initialize_approval_db()

    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM pending_actions WHERE id = ?",
            (action_id,),
        ).fetchone()

        return dict(row) if row else None


def update_action_status(action_id, status):
    """Update the status of an approval action."""

    allowed_statuses = ["approved", "rejected"]

    if status not in allowed_statuses:
        raise ValueError("Invalid approval status.")

    initialize_approval_db()

    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE pending_actions
            SET status = ?
            WHERE id = ? AND status = 'pending'
            """,
            (status, action_id),
        )

        return cursor.rowcount > 0