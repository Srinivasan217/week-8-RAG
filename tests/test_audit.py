import uuid

from app.audit import log_step, get_run_steps


def test_audit_log_saves_step_and_masks_pii():
    run_id = f"test_audit_{uuid.uuid4()}"

    log_step(
        run_id=run_id,
        step=1,
        tool_name="draft_email",
        action_input={
            "to": "john@example.com",
            "body": "Contact me at 9876543210",
        },
        observation="Email drafted for john@example.com",
        status="pending_approval",
        risk_level="SEND_DELETE",
    )

    steps = get_run_steps(run_id)

    assert len(steps) == 1

    step = steps[0]

    assert step["run_id"] == run_id
    assert step["tool_name"] == "draft_email"
    assert step["status"] == "pending_approval"
    assert step["risk_level"] == "SEND_DELETE"

    assert "john@example.com" not in step["action_input"]
    assert "9876543210" not in step["action_input"]
    assert "john@example.com" not in step["observation"]