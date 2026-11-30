
import sqlite3
from pathlib import Path
from datetime import datetime, timezone


DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "memory"
    / "long_term_memory.db"
)


def initialize_memory_db():
    """Create the long-term memory database and facts table."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fact TEXT NOT NULL,
                category TEXT DEFAULT 'general',
                created_at TEXT NOT NULL
            )
        """)


def save_fact(fact, category="general"):
    """Save a fact permanently in the memory database."""

    if not isinstance(fact, str) or not fact.strip():
        return {"error": "Fact cannot be empty."}

    initialize_memory_db()

    created_at = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            INSERT INTO facts (fact, category, created_at)
            VALUES (?, ?, ?)
            """,
            (fact.strip(), category, created_at),
        )

        fact_id = cursor.lastrowid

    return {
        "status": "saved",
        "id": fact_id,
        "fact": fact.strip(),
        "category": category,
    }


def search_facts(keyword):
    """Find saved facts containing a keyword."""

    if not isinstance(keyword, str) or not keyword.strip():
        return []

    initialize_memory_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute(
            """
            SELECT id, fact, category, created_at
            FROM facts
            WHERE fact LIKE ? OR category LIKE ?
            ORDER BY id DESC
            """,
            (
                f"%{keyword.strip()}%",
                f"%{keyword.strip()}%",
            ),
        ).fetchall()

    return [dict(row) for row in rows]


def get_all_facts():
    """Return all saved facts."""

    initialize_memory_db()

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute(
            """
            SELECT id, fact, category, created_at
            FROM facts
            ORDER BY id DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]
