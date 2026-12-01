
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


def test_crm_update_pauses_for_approval():
    result = execute_with_approval(
        "run_write_crm",
        "update_crm",
        {
            "customer_id": "CUST001",
            "status": "Inactive",
        },
    )

    assert result["status"] == "paused_for_approval"
    assert result["risk_level"] == "SEND_DELETE"

    action = get_action_by_id(result["action_id"])

    assert action is not None
    assert action["status"] == "pending"


def test_crm_update_does_not_execute_before_approval():
    result = execute_with_approval(
        "run_write_missing",
        "update_crm",
        {
            "customer_id": "CUST999",
            "status": "Inactive",
        },
    )

    assert result["status"] == "paused_for_approval"
    assert result["risk_level"] == "SEND_DELETE"

    action = get_action_by_id(result["action_id"])

    assert action is not None
    assert action["status"] == "pending"
