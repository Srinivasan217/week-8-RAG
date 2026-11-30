
import json
from threading import Lock

from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware


from app.agent import run_agent, resume_agent
from app.approval import get_pending_actions, get_action_by_id
from app.approval_service import approve_action, reject_action
from app.audit import (
    get_run,
    get_run_steps,
    get_all_runs,
    get_usage_stats,
    check_hourly_run_limit,
    get_user_hourly_run_count,
)

app = FastAPI(
    title="Business Operations Agent API",
    description="API for agent runs, approvals and audit history.",
    version="2.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
     ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

RUN_STATES = {}
RUN_STATES_LOCK = Lock()


class RunRequest(BaseModel):
    user_goal: str


def save_state(state):
    run_id = state.get("run_id")

    if run_id:
        with RUN_STATES_LOCK:
            RUN_STATES[run_id] = state


def get_state(run_id):
    with RUN_STATES_LOCK:
        state = RUN_STATES.get(run_id)

        if state is not None:
            return state

    run = get_run(run_id)

    if run is None:
        return None

    steps = get_run_steps(run_id)

    return {
        "run_id": run_id,
        "user_goal": run.get("goal"),
        "status": run.get("status"),
        "total_tokens": run.get("total_tokens", 0),
        "steps": steps,
        "final_answer": None,
        "pending_action": None,
    }


@app.get("/")
def home():
    return {
        "message": "Business Operations Agent API is running."
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.post("/runs")
def start_run(
    request: RunRequest,
    x_user_id: str = Header(default="demo-user"),
):
    try:
        allowed = check_hourly_run_limit(
            user_id=x_user_id,
            max_runs=5,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={
                "message": "Hourly run limit reached. Maximum 5 runs per hour.",
                "limit": 5,
                "user_id": x_user_id,
            },
        )

    result = run_agent(request.user_goal)
    save_state(result)

    return {
        "run_id": result.get("run_id"),
        "status": result.get("status"),
        "state": result,
    }


@app.get("/runs")
def list_all_runs(limit: int = 20):
    runs = get_all_runs()
    limit = max(1, min(limit, 100))
    runs = runs[:limit]

    return {
        "count": len(runs),
        "runs": runs,
    }


@app.get("/runs/{run_id}")
def get_run_details(run_id: str):
    steps = get_run_steps(run_id)
    run = get_run(run_id)

    if run is None and not steps:
        raise HTTPException(
            status_code=404,
            detail="Run not found.",
        )

    state = get_state(run_id)

    if state is None:
        state = {
            "run_id": run_id,
            "user_goal": run.get("goal") if run else None,
            "status": run.get("status") if run else None,
            "total_tokens": run.get("total_tokens", 0) if run else 0,
            "steps": steps,
            "final_answer": None,
            "pending_action": None,
        }

    return {
        "run_id": run_id,
        "run": run,
        "state": state,
        "total_steps": len(steps),
        "steps": steps,
        "approvals": [],
        "guard_decisions": [],
    }


@app.get("/pending-actions")
def list_pending_actions():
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


@app.post("/approvals/{action_id}/{decision}")
def resolve_ui_approval(action_id: int, decision: str):
    if decision not in ("approve", "reject"):
        raise HTTPException(
            status_code=400,
            detail="Decision must be approve or reject.",
        )

    action = get_action_by_id(action_id)

    if action is None:
        raise HTTPException(
            status_code=404,
            detail="Approval action was not found.",
        )

    if decision == "approve":
        result = approve_action(action_id)
    else:
        result = reject_action(action_id)

    if result["status"] in ("not_found", "invalid_state"):
        raise HTTPException(
            status_code=409,
            detail=result["observation"],
        )

    state = get_state(action["run_id"])

    if state is not None:
        if decision == "approve":
            if state.get("status") == "paused_for_approval":
                state = resume_agent(
                    state,
                    result["observation"],
                )
            else:
                state["status"] = "approved_and_executed"
                state["final_answer"] = (
                    "The action was approved and executed."
                )

        else:
            state["pending_action"] = None
            state["status"] = "rejected"
            state["final_answer"] = (
                "The requested action was rejected and not executed."
            )

        save_state(state)

    return {
        "decision": decision,
        "result": result,
        "state": state,
    }


@app.get("/usage")
def usage(
    x_user_id: str = Header(default="demo-user"),
):
    stats = get_usage_stats()

    user_hourly_runs = get_user_hourly_run_count(x_user_id)

    return {
        "user_id": x_user_id,
        "hourly_limit": 5,
        "hourly_runs": stats["hourly_runs"],
        "user_hourly_runs": user_hourly_runs,
        "remaining_runs_this_hour": max(
            0, 5 - user_hourly_runs
        ),
        "hourly_tokens": stats["hourly_tokens"],
        "hourly_input_tokens": stats["hourly_input_tokens"],
        "hourly_output_tokens": stats["hourly_output_tokens"],
        "hourly_estimated_cost": stats["hourly_estimated_cost"],
        "daily_runs": stats["daily_runs"],
        "daily_tokens": stats["daily_tokens"],
        "daily_input_tokens": stats["daily_input_tokens"],
        "daily_output_tokens": stats["daily_output_tokens"],
        "daily_estimated_cost": stats["daily_estimated_cost"],
    }
