
import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent.parent / "memory" / "crm.db"


def normalize_customer_id(customer_id: str) -> str:
    """Normalize IDs such as CUST-001 and CUST001."""
    return str(customer_id).strip().upper().replace("-", "")


def initialize_crm_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                customer_id TEXT PRIMARY KEY,
                customer_name TEXT NOT NULL,
                status TEXT NOT NULL,
                city TEXT NOT NULL,
                follow_up_note TEXT DEFAULT ''
            )
        """)

        # Safely migrate existing databases.
        columns = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(customers)"
            ).fetchall()
        }

        if "follow_up_note" not in columns:
            conn.execute("""
                ALTER TABLE customers
                ADD COLUMN follow_up_note TEXT DEFAULT ''
            """)

        sample_customers = [
            ("CUST001", "Arun Kumar", "Active", "Chennai"),
            ("CUST002", "Priya Sharma", "Active", "Bangalore"),
            ("CUST003", "Rahul Verma", "Inactive", "Mumbai"),
        ]

        conn.executemany(
            """
            INSERT OR IGNORE INTO customers
            (customer_id, customer_name, status, city)
            VALUES (?, ?, ?, ?)
            """,
            sample_customers
        )


def update_crm(
    customer_id: str,
    note: str = "",
    status: str = None
):

    # Support older calls where the second argument was the status.
    if status is None and note in {"Active", "Inactive", "Pending"}:
        status = note
        note = ""
    initialize_crm_db()

    normalized_id = normalize_customer_id(customer_id)

    if not normalized_id:
        return {"error": "Customer ID is required."}

    if status is not None:
        allowed_statuses = {"Active", "Inactive"}

        if status not in allowed_statuses:
            return {
                "error": "Status must be Active or Inactive."
            }

    note = str(note).strip()

    if not note and status is None:
        return {
            "error": "Provide a follow-up note or a new status."
        }

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            SELECT customer_id
            FROM customers
            WHERE customer_id = ?
            """,
            (normalized_id,)
        )

        customer = cursor.fetchone()

        if customer is None:
            return {
                "error": f"Customer {customer_id} was not found."
            }

        if note and status is not None:
            conn.execute(
                """
                UPDATE customers
                SET status = ?,
                    follow_up_note =
                        CASE
                            WHEN follow_up_note IS NULL
                                 OR follow_up_note = ''
                            THEN ?
                            ELSE follow_up_note || char(10) || ?
                        END
                WHERE customer_id = ?
                """,
                (status, note, note, normalized_id)
            )

        elif note:
            conn.execute(
                """
                UPDATE customers
                SET follow_up_note =
                    CASE
                        WHEN follow_up_note IS NULL
                             OR follow_up_note = ''
                        THEN ?
                        ELSE follow_up_note || char(10) || ?
                    END
                WHERE customer_id = ?
                """,
                (note, note, normalized_id)
            )

        else:
            conn.execute(
                """
                UPDATE customers
                SET status = ?
                WHERE customer_id = ?
                """,
                (status, normalized_id)
            )

    return {
        "status": "updated",
        "customer_id": normalized_id,
        "new_status": status,
        "follow_up_note": note,
        "message": "Customer CRM record updated successfully."
    }
