import json
from fastapi import FastAPI, HTTPException

from app.approval import get_pending_actions
from app.approval_service import approve_action, reject_action
from app.audit import get_run_steps,get_all_runs


app = FastAPI(
    title="Business Operations Agent API",
    description="API for approval management and audit history.",
    version="1.0.0",
)

@app.get("/")
def home():
    return{
        "message":"Business Operations Agent API is running."

    }

@app.get("/health")
def health_check():
    return{
        "status":"healthy"
    }

@app.get("/pending-actions")
def list_pending_actions():
    """Return all actions waiting for human approval."""

    actions = get_pending_actions()

    for action in actions:
        action["action_input"] = json.loads(
            action["action_input"]
        )

    return {
        "count": len(actions),
        "pending_actions": actions,
    }


@app.post("/pending-actions/{action_id}/approve")
def approve_pending_action(action_id: int):
    """Approve and execute a pending action."""

    result = approve_action(action_id)

    if result["status"] == "not_found":
        raise HTTPException(
            status_code=404,
            detail=result["observation"],
        )

    if result["status"] == "invalid_state":
        raise HTTPException(
            status_code=409,
            detail=result["observation"],
        )

    return result


@app.post("/pending-actions/{action_id}/reject")
def reject_pending_action(action_id: int):
    """Reject a pending action without executing it."""

    result = reject_action(action_id)

    if result["status"] == "not_found":
        raise HTTPException(
            status_code=404,
            detail=result["observation"],
        )

    if result["status"] == "invalid_state":
        raise HTTPException(
            status_code=409,
            detail=result["observation"],
        )

    return result


@app.get("/runs/{run_id}")
def get_run_audit_history(run_id: str):
    """Return audit history for a specific run."""

    steps = get_run_steps(run_id)

    return {
        "run_id": run_id,
        "total_steps": len(steps),
        "steps": steps,
    }

@app.get("/runs")
def list_all_runs():
    """Return all recorded agent runs."""

    runs = get_all_runs()

    return {
        "count": len(runs),
        "runs": runs,
    }