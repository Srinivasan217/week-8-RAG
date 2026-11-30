from app.risk import get_risk_level
from app.approval import create_pending_action
from app.audit import log_step, get_run_steps
from tools.tool_registry import execute_tool


def record_audit(run_id, tool_name, action_input, observation, status, risk_level):
    """Record each action in the audit log."""

    existing_steps = get_run_steps(run_id)
    step_number = len(existing_steps) + 1

    log_step(
        run_id=run_id,
        step=step_number,
        tool_name=tool_name,
        action_input=action_input,
        observation=observation,
        status=status,
        risk_level=risk_level,
    )


def execute_with_approval(run_id, tool_name, action_input):
    """Enforce risk-based execution rules and record audit logs."""

    risk_level = get_risk_level(tool_name)

    # Unknown tools must not execute.
    if risk_level == "UNKNOWN":
        observation = {"error": "Unknown or unclassified tool."}

        record_audit(
            run_id, tool_name, action_input,
            observation, "blocked", risk_level
        )

        return {
            "status": "blocked",
            "observation": observation,
        }

    # READ tools execute automatically.
    if risk_level == "READ":
        result = execute_tool(tool_name, action_input)

        record_audit(
            run_id, tool_name, action_input,
            result, "executed", risk_level
        )

        return {
            "status": "executed",
            "risk_level": risk_level,
            "observation": result,
        }

    # WRITE tools execute and return a notification-style result.
    if risk_level == "WRITE":
        result = execute_tool(tool_name, action_input)

        record_audit(
            run_id, tool_name, action_input,
            result, "executed_and_notified", risk_level
        )

        return {
            "status": "executed_and_notified",
            "risk_level": risk_level,
            "observation": result,
            "notification": f"WRITE action {tool_name} executed.",
        }

    # SEND_DELETE tools pause until human approval.
    if risk_level == "SEND_DELETE":
        action_id = create_pending_action(
            run_id,
            tool_name,
            action_input,
            risk_level,
        )

        observation = (
            "Action is waiting for human approval. "
            "The tool has not been executed."
        )

        record_audit(
            run_id, tool_name, action_input,
            observation, "paused_for_approval", risk_level
        )

        return {
            "status": "paused_for_approval",
            "risk_level": risk_level,
            "action_id": action_id,
            "observation": observation,
        }

    observation = {"error": "Unsupported risk level."}

    record_audit(
        run_id, tool_name, action_input,
        observation, "blocked", risk_level
    )

    return {
        "status": "blocked",
        "observation": observation,
    }