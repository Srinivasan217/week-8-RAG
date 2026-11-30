import json

from app.approval import (
    get_action_by_id,
    update_action_status,
)
from app.audit import log_step, get_run_steps
from tools.tool_registry import execute_tool


def record_approval_audit(action, observation, status):
    """Record approval decisions in the audit database."""

    run_id = action["run_id"]
    existing_steps = get_run_steps(run_id)

    log_step(
        run_id=run_id,
        step=len(existing_steps) + 1,
        tool_name=action["tool_name"],
        action_input=json.loads(action["action_input"]),
        observation=observation,
        status=status,
        risk_level=action["risk_level"],
    )


def approve_action(action_id):
    """Approve and execute a stored pending action."""

    action = get_action_by_id(action_id)

    if action is None:
        return {
            "status": "not_found",
            "observation": "Approval action was not found.",
        }

    if action["status"] != "pending":
        return {
            "status": "invalid_state",
            "observation": f"Action is already {action['status']}.",
        }

    updated = update_action_status(action_id, "approved")

    if not updated:
        return {
            "status": "invalid_state",
            "observation": "Action could not be approved.",
        }

    action_input = json.loads(action["action_input"])

    try:
        result = execute_tool(action["tool_name"], action_input)

        if isinstance(result, dict) and "error" in result:
            record_approval_audit(
                action, result, "approved_execution_failed"
            )
            return {
                "status": "approved_execution_failed",
                "observation": result,
            }

        record_approval_audit(
            action, result, "approved_and_executed"
        )

        return {
            "status": "approved_and_executed",
            "observation": result,
        }

    except Exception as exc:
        error = {"error": str(exc)}

        record_approval_audit(
            action, error, "approved_execution_failed"
        )

        return {
            "status": "approved_execution_failed",
            "observation": error,
        }


def reject_action(action_id):
    """Reject a pending action without executing it."""

    action = get_action_by_id(action_id)

    if action is None:
        return {
            "status": "not_found",
            "observation": "Approval action was not found.",
        }

    if action["status"] != "pending":
        return {
            "status": "invalid_state",
            "observation": f"Action is already {action['status']}.",
        }

    updated = update_action_status(action_id, "rejected")

    if not updated:
        return {
            "status": "invalid_state",
            "observation": "Action could not be rejected.",
        }

    observation = "Action was rejected and not executed."

    record_approval_audit(
        action, observation, "rejected"
    )

    return {
        "status": "rejected",
        "observation": observation,
    }