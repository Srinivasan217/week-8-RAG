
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
            # Add cost-tracking columns to existing databases.
        columns = [
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(agent_runs)"
            ).fetchall()
        ]

        if "input_tokens" not in columns:
            conn.execute("""
                ALTER TABLE agent_runs
                ADD COLUMN input_tokens INTEGER NOT NULL DEFAULT 0
            """)

        if "output_tokens" not in columns:
            conn.execute("""
                ALTER TABLE agent_runs
                ADD COLUMN output_tokens INTEGER NOT NULL DEFAULT 0
            """)

        if "estimated_cost" not in columns:
            conn.execute("""
                ALTER TABLE agent_runs
                ADD COLUMN estimated_cost REAL NOT NULL DEFAULT 0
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



def update_run(
    run_id,
    status=None,
    total_tokens=None,
    input_tokens=None,
    output_tokens=None,
    estimated_cost=None,
):
    """Update run status, token usage, and estimated cost."""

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

    if input_tokens is not None:
        updates.append("input_tokens = ?")
        values.append(input_tokens)

    if output_tokens is not None:
        updates.append("output_tokens = ?")
        values.append(output_tokens)

    if estimated_cost is not None:
        updates.append("estimated_cost = ?")
        values.append(estimated_cost)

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

def get_usage_stats():
    """Retrieve run, token, and estimated cost usage."""

    initialize_audit_db()

    now = datetime.now(timezone.utc)
    one_hour_ago = now.timestamp() - 3600

    today_start = now.replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    ).isoformat()

    with get_connection() as conn:
        runs = conn.execute(
            """
            SELECT
                started_at,
                total_tokens,
                input_tokens,
                output_tokens,
                estimated_cost
            FROM agent_runs
            """
        ).fetchall()

    stats = {
        "hourly_runs": 0,
        "hourly_tokens": 0,
        "hourly_input_tokens": 0,
        "hourly_output_tokens": 0,
        "hourly_estimated_cost": 0.0,
        "daily_runs": 0,
        "daily_tokens": 0,
        "daily_input_tokens": 0,
        "daily_output_tokens": 0,
        "daily_estimated_cost": 0.0,
    }

    for run in runs:
        started_at = run["started_at"]
        run_time = datetime.fromisoformat(started_at)

        tokens = run["total_tokens"] or 0
        input_tokens = run["input_tokens"] or 0
        output_tokens = run["output_tokens"] or 0
        cost = run["estimated_cost"] or 0.0

        if run_time.timestamp() >= one_hour_ago:
            stats["hourly_runs"] += 1
            stats["hourly_tokens"] += tokens
            stats["hourly_input_tokens"] += input_tokens
            stats["hourly_output_tokens"] += output_tokens
            stats["hourly_estimated_cost"] += cost

        if started_at >= today_start:
            stats["daily_runs"] += 1
            stats["daily_tokens"] += tokens
            stats["daily_input_tokens"] += input_tokens
            stats["daily_output_tokens"] += output_tokens
            stats["daily_estimated_cost"] += cost

    stats["hourly_estimated_cost"] = round(
        stats["hourly_estimated_cost"], 10
    )

    stats["daily_estimated_cost"] = round(
        stats["daily_estimated_cost"], 10
    )

    return stats


def check_hourly_run_limit(user_id, max_runs=5):
    """Check and record API runs separately for each user."""

    if not user_id or not str(user_id).strip():
        raise ValueError("A valid user_id is required.")

    user_id = str(user_id).strip()

    initialize_audit_db()

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS api_run_limits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL DEFAULT 'anonymous',
                timestamp TEXT NOT NULL
            )
        """)

        # Add user_id to an older version of the table if needed.
        columns = [
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(api_run_limits)"
            ).fetchall()
        ]

        if "user_id" not in columns:
            conn.execute("""
                ALTER TABLE api_run_limits
                ADD COLUMN user_id TEXT NOT NULL DEFAULT 'anonymous'
            """)

        # Prevent two simultaneous requests from exceeding the limit.
        conn.execute("BEGIN IMMEDIATE")

        now = datetime.now(timezone.utc)
        one_hour_ago = now.timestamp() - 3600

        rows = conn.execute(
            """
            SELECT timestamp
            FROM api_run_limits
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchall()

        recent_runs = [
            row["timestamp"]
            for row in rows
            if datetime.fromisoformat(
                row["timestamp"]
            ).timestamp() >= one_hour_ago
        ]

        if len(recent_runs) >= max_runs:
            return False

        conn.execute(
            """
            INSERT INTO api_run_limits (user_id, timestamp)
            VALUES (?, ?)
            """,
            (user_id, now.isoformat()),
        )

        return True


def get_user_hourly_run_count(user_id):
    """Return the number of API runs by one user in the last hour."""

    if not user_id or not str(user_id).strip():
        raise ValueError("A valid user_id is required.")

    user_id = str(user_id).strip()

    initialize_audit_db()

    one_hour_ago = (
        datetime.now(timezone.utc).timestamp() - 3600
    )

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT timestamp
            FROM api_run_limits
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchall()

    recent_runs = [
        row["timestamp"]
        for row in rows
        if datetime.fromisoformat(
            row["timestamp"]
        ).timestamp() >= one_hour_ago
    ]

    return len(recent_runs)    