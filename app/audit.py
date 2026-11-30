
import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone

from app.guards import mask_pii


DB_PATH = Path(__file__).resolve().parent.parent / "memory" / "audit.db"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    return conn


def initialize_audit_db():
    """Create the audit log tables."""

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_runs (
                run_id TEXT PRIMARY KEY,
                goal TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'running',
                total_tokens INTEGER NOT NULL DEFAULT 0,
                started_at TEXT NOT NULL,
                completed_at TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_steps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                step INTEGER NOT NULL,
                tool_name TEXT NOT NULL,
                action_input TEXT NOT NULL,
                observation TEXT NOT NULL,
                status TEXT NOT NULL,
                risk_level TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS guard_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                source TEXT NOT NULL,
                reason TEXT NOT NULL,
                content TEXT NOT NULL,
                decision TEXT NOT NULL
            )
        """)


def create_run(run_id, goal):
    """Create a record when an agent run starts."""

    initialize_audit_db()

    timestamp = datetime.now(timezone.utc).isoformat()
    masked_goal = mask_pii(str(goal))

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO agent_runs (
                run_id, goal, status, total_tokens, started_at
            )
            VALUES (?, ?, 'running', 0, ?)
            """,
            (run_id, masked_goal, timestamp),
        )

    return run_id


def update_run(run_id, status=None, total_tokens=None):
    """Update the status and token usage of an agent run."""

    initialize_audit_db()

    updates = []
    values = []

    if status is not None:
        updates.append("status = ?")
        values.append(status)

        if status == "running":
            updates.append("completed_at = NULL")
        else:
            updates.append("completed_at = ?")
            values.append(datetime.now(timezone.utc).isoformat())

    if total_tokens is not None:
        updates.append("total_tokens = ?")
        values.append(total_tokens)

    if not updates:
        return False

    values.append(run_id)

    with get_connection() as conn:
        cursor = conn.execute(
            f"""
            UPDATE agent_runs
            SET {", ".join(updates)}
            WHERE run_id = ?
            """,
            values,
        )

        return cursor.rowcount > 0


def get_run(run_id):
    """Retrieve one agent run."""

    initialize_audit_db()

    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT * FROM agent_runs
            WHERE run_id = ?
            """,
            (run_id,),
        ).fetchone()

        return dict(row) if row else None


def get_all_runs():
    """Retrieve all agent runs."""

    initialize_audit_db()

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM agent_runs
            ORDER BY started_at DESC
            """
        ).fetchall()

        return [dict(row) for row in rows]


def log_step(
    run_id,
    step,
    tool_name,
    action_input,
    observation,
    status,
    risk_level=None,
):
    """Record an agent step with basic PII masking."""

    initialize_audit_db()

    masked_input = mask_pii(json.dumps(action_input))
    masked_observation = mask_pii(str(observation))

    timestamp = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO agent_steps (
                run_id,
                timestamp,
                step,
                tool_name,
                action_input,
                observation,
                status,
                risk_level
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                timestamp,
                step,
                tool_name,
                masked_input,
                masked_observation,
                status,
                risk_level,
            ),
        )

        return cursor.lastrowid


def get_run_steps(run_id):
    """Retrieve audit records for a run."""

    initialize_audit_db()

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM agent_steps
            WHERE run_id = ?
            ORDER BY step, id
            """,
            (run_id,),
        ).fetchall()

        return [dict(row) for row in rows]


def get_all_audit_steps():
    """Retrieve all audit records."""

    initialize_audit_db()

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM agent_steps
            ORDER BY id
            """
        ).fetchall()

        return [dict(row) for row in rows]


def log_guard_decision(source, reason, content, decision="ignored"):
    """Record detected security threats in the audit database."""

    initialize_audit_db()

    timestamp = datetime.now(timezone.utc).isoformat()
    masked_content = mask_pii(str(content))

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO guard_decisions (
                timestamp,
                source,
                reason,
                content,
                decision
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                timestamp,
                source,
                reason,
                masked_content,
                decision,
            ),
        )

        return cursor.lastrowid


def get_guard_decisions():
    """Retrieve recorded security decisions."""

    initialize_audit_db()

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM guard_decisions
            ORDER BY id
            """
        ).fetchall()

        return [dict(row) for row in rows]
