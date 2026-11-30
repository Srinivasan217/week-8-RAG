from app.approval_gate import execute_with_approval
from app.approval_service import approve_action, reject_action
from app.approval import get_action_by_id


def create_email_action():
    return execute_with_approval(
        "run_service_test",
        "draft_email",
        {
            "to": "customer@example.com",
            "subject": "Test",
            "body": "Test body",
        },
    )


def test_approve_executes_action():
    pending = create_email_action()

    result = approve_action(pending["action_id"])

    assert result["status"] == "approved_and_executed"

    action = get_action_by_id(pending["action_id"])
    assert action["status"] == "approved"


def test_reject_does_not_execute_action():
    pending = create_email_action()

    result = reject_action(pending["action_id"])

    assert result["status"] == "rejected"

    action = get_action_by_id(pending["action_id"])
    assert action["status"] == "rejected"


def test_cannot_approve_rejected_action():
    pending = create_email_action()

    reject_action(pending["action_id"])

    result = approve_action(pending["action_id"])

    assert result["status"] == "invalid_state"


def test_cannot_reject_approved_action():
    pending = create_email_action()

    approve_action(pending["action_id"])

    result = reject_action(pending["action_id"])

    assert result["status"] == "invalid_state"


def test_missing_action_approval():
    result = approve_action(999999)

    assert result["status"] == "not_found"


def test_missing_action_rejection():
    result = reject_action(999999)

    assert result["status"] == "not_found"