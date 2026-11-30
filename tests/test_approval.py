import pytest

from app.approval import (
    create_pending_action,
    get_pending_actions,
    get_action_by_id,
    update_action_status,
)


def test_create_pending_action():
    action_id = create_pending_action(
        "run001",
        "draft_email",
        {"to": "customer@example.com", "subject": "Test"},
        "SEND_DELETE",
    )

    action = get_action_by_id(action_id)

    assert action is not None
    assert action["run_id"] == "run001"
    assert action["tool_name"] == "draft_email"
    assert action["risk_level"] == "SEND_DELETE"
    assert action["status"] == "pending"


def test_list_pending_actions():
    create_pending_action(
        "run002",
        "draft_email",
        {"to": "customer@example.com"},
        "SEND_DELETE",
    )

    actions = get_pending_actions()

    assert len(actions) >= 1
    assert all(action["status"] == "pending" for action in actions)


def test_approve_pending_action():
    action_id = create_pending_action(
        "run003",
        "draft_email",
        {"subject": "Approval test"},
        "SEND_DELETE",
    )

    result = update_action_status(action_id, "approved")

    assert result is True
    assert get_action_by_id(action_id)["status"] == "approved"


def test_reject_pending_action():
    action_id = create_pending_action(
        "run004",
        "draft_email",
        {"subject": "Reject test"},
        "SEND_DELETE",
    )

    result = update_action_status(action_id, "rejected")

    assert result is True
    assert get_action_by_id(action_id)["status"] == "rejected"


def test_cannot_update_action_twice():
    action_id = create_pending_action(
        "run005",
        "draft_email",
        {"subject": "Double approval"},
        "SEND_DELETE",
    )

    assert update_action_status(action_id, "approved") is True
    assert update_action_status(action_id, "rejected") is False


def test_invalid_status_raises_error():
    action_id = create_pending_action(
        "run006",
        "draft_email",
        {},
        "SEND_DELETE",
    )

    with pytest.raises(ValueError):
        update_action_status(action_id, "executed")


def test_missing_action_returns_none():
    assert get_action_by_id(999999) is None