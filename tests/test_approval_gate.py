
import sqlite3
from pathlib import Path

import tools.crm as crm_module

from app.approval_gate import execute_with_approval
from app.approval import get_action_by_id


def test_read_tool_executes_automatically():
    result = execute_with_approval(
        "run_read",
        "query_sales",
        {"month": "March"},
    )

    assert result["status"] == "executed"
    assert result["risk_level"] == "READ"


def test_unknown_tool_is_blocked():
    result = execute_with_approval(
        "run_unknown",
        "unknown_tool",
        {},
    )

    assert result["status"] == "blocked"


def test_send_delete_pauses_for_approval():
    result = execute_with_approval(
        "run_email",
        "draft_email",
        {
            "to": "customer@example.com",
            "subject": "Test",
            "body": "Test body",
        },
    )

    assert result["status"] == "paused_for_approval"
    assert result["risk_level"] == "SEND_DELETE"

    action = get_action_by_id(result["action_id"])

    assert action is not None
    assert action["status"] == "pending"


def test_send_delete_does_not_execute_tool():
    result = execute_with_approval(
        "run_email_block",
        "draft_email",
        {
            "to": "customer@example.com",
            "subject": "Test",
            "body": "Test body",
        },
    )

    assert result["status"] == "paused_for_approval"
    assert "not been executed" in result["observation"]


def test_write_tool_executes_and_notifies(tmp_path, monkeypatch):
    test_db = Path(tmp_path / "test_crm.db")
    monkeypatch.setattr(crm_module, "DB_PATH", test_db)

    result = execute_with_approval(
        "run_write_crm",
        "update_crm",
        {
            "customer_id": "CUST001",
            "status": "Inactive",
        },
    )

    assert result["status"] == "executed_and_notified"
    assert result["risk_level"] == "WRITE"
    assert "WRITE action" in result["notification"]
    assert result["observation"]["status"] == "updated"

    with sqlite3.connect(test_db) as conn:
        record = conn.execute(
            "SELECT status FROM customers WHERE customer_id = ?",
            ("CUST001",),
        ).fetchone()

    assert record[0] == "Inactive"


def test_write_tool_rejects_invalid_customer(tmp_path, monkeypatch):
    test_db = Path(tmp_path / "test_crm.db")
    monkeypatch.setattr(crm_module, "DB_PATH", test_db)

    result = execute_with_approval(
        "run_write_missing",
        "update_crm",
        {
            "customer_id": "CUST999",
            "status": "Inactive",
        },
    )

    assert result["status"] == "executed_and_notified"
    assert "error" in result["observation"]
