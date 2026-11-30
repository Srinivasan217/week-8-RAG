
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

import app.approval as approval_module
import app.audit as audit_module

from app.api import app
from app.approval_gate import execute_with_approval


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        approval_module, "DB_PATH", Path(tmp_path / "approvals.db")
    )
    monkeypatch.setattr(
        audit_module, "DB_PATH", Path(tmp_path / "audit.db")
    )

    return TestClient(app)


def create_test_action(run_id):
    return execute_with_approval(
        run_id,
        "draft_email",
        {
            "to": "sales@example.com",
            "subject": "API Test",
            "body": "Testing the approval API."
        }
    )


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_pending_actions_endpoint(client):
    create_test_action("api_pending_test")

    response = client.get("/pending-actions")

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["pending_actions"][0]["status"] == "pending"


def test_approve_endpoint(client):
    action = create_test_action("api_approve_test")
    action_id = action["action_id"]

    response = client.post(
        f"/pending-actions/{action_id}/approve"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "approved_and_executed"


def test_reject_endpoint(client):
    action = create_test_action("api_reject_test")
    action_id = action["action_id"]

    response = client.post(
        f"/pending-actions/{action_id}/reject"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"


def test_run_audit_endpoint(client):
    run_id = "api_audit_test"
    create_test_action(run_id)

    response = client.get(f"/runs/{run_id}")

    assert response.status_code == 200
    assert response.json()["run_id"] == run_id
    assert response.json()["total_steps"] >= 1
def test_list_all_runs_endpoint(client):
    run_id = "api_runs_list_test"

    audit_module.create_run(
        run_id,
        "Show monthly sales",
    )

    audit_module.update_run(
        run_id,
        status="completed",
        total_tokens=150,
    )

    response = client.get("/runs")

    assert response.status_code == 200
    assert response.json()["count"] == 1

    run = response.json()["runs"][0]

    assert run["run_id"] == run_id
    assert run["status"] == "completed"
    assert run["total_tokens"] == 150