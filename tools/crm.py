
import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent.parent / "memory" / "crm.db"


def initialize_crm_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                customer_id TEXT PRIMARY KEY,
                customer_name TEXT NOT NULL,
                status TEXT NOT NULL,
                city TEXT NOT NULL
            )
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


def update_crm(customer_id: str, status: str):
    initialize_crm_db()

    allowed_statuses = {"Active", "Inactive"}

    if status not in allowed_statuses:
        return {"error": "Status must be Active or Inactive."}

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            UPDATE customers
            SET status = ?
            WHERE customer_id = ?
            """,
            (status, customer_id)
        )

        if cursor.rowcount == 0:
            return {"error": f"Customer {customer_id} was not found."}

    return {
        "status": "updated",
        "customer_id": customer_id,
        "new_status": status,
        "message": "Customer record updated successfully."
    }
