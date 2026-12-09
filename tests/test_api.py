"""API tests (M4): real routes -> run_tool -> services -> temporary SQLite.

Uses FastAPI's TestClient with the db fixture, so no server needs to run.
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(db):
    """A TestClient on a fresh temporary database (the db fixture)."""
    with TestClient(app) as test_client:   # 'with' runs the lifespan (init_db)
        yield test_client


def create(client, tree_id="T-200", severity="CRITICAL", exposure="HIGH", owner="Arun"):
    body = {"tree_id": tree_id, "location": "Lake View Road",
            "finding": "split trunk", "severity": severity, "exposure": exposure}
    if owner:
        body["assigned_to"] = owner
    return client.post("/inspections", json=body)


def test_root_health(client):
    assert client.get("/").json() == {
        "service": "urban-tree coordinator", "status": "running", "docs": "/docs"}


def test_create_inspection_201(client):
    response = create(client)
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "SUCCESS"
    assert body["data"]["priority_score"] == 50
    assert body["data"]["inspection"]["tree_id"] == "T-200"
    assert set(body) == {"status", "message", "data"}


def test_duplicate_active_inspection_409(client):
    create(client)
    response = create(client)
    assert response.status_code == 409
    assert response.json()["data"]["error"] == "rule_violation"
    assert response.json()["message"].endswith("Nothing was changed.")


def test_invalid_severity_409(client):
    response = create(client, severity="very bad")
    assert response.status_code == 409
    assert response.json()["data"]["error"] == "rule_violation"


def test_missing_field_422_in_our_shape(client):
    response = client.post("/inspections", json={"tree_id": "T-201"})
    assert response.status_code == 422
    body = response.json()
    assert body["status"] == "FAILED"
    assert body["data"]["missing"] == ["location", "finding", "severity"]


def test_queue_order_and_limit(client):
    create(client, "T-201", "LOW", "LOW")
    create(client, "T-202", "CRITICAL", "HIGH")
    create(client, "T-203", "MEDIUM", "LOW")
    response = client.get("/queue")
    assert response.status_code == 200
    assert [i["tree_id"] for i in response.json()["data"]["items"]] == ["T-202", "T-203", "T-201"]
    assert len(client.get("/queue?limit=1").json()["data"]["items"]) == 1


def test_reassign_success(client):
    create(client)
    response = client.patch("/inspections/T-200/reassign",
                            json={"new_owner": "Priya", "reason": "Arun moved to storm duty"})
    assert response.status_code == 200
    assert response.json()["data"]["inspection"]["assigned_to"] == "Priya"


def test_reassign_completed_409(client):
    create(client)
    client.patch("/inspections/T-200/status", json={"status": "IN_PROGRESS"})
    client.patch("/inspections/T-200/status", json={"status": "COMPLETED"})
    response = client.patch("/inspections/T-200/reassign",
                            json={"new_owner": "Priya", "reason": "storm duty"})
    assert response.status_code == 409
    assert "COMPLETED" in response.json()["message"]


def test_unknown_tree_404(client):
    response = client.patch("/inspections/T-999/status", json={"status": "COMPLETED"})
    assert response.status_code == 404
    assert response.json()["data"]["error"] == "not_found"


def test_status_update(client):
    create(client)
    response = client.patch("/inspections/T-200/status", json={"status": "in progress"})
    assert response.status_code == 200
    assert response.json()["data"]["inspection"]["status"] == "IN_PROGRESS"


def test_history(client):
    create(client)
    client.patch("/inspections/T-200/reassign", json={"new_owner": "Priya", "reason": "storm duty"})
    response = client.get("/inspections/T-200/history")
    assert response.status_code == 200
    history = response.json()["data"]["history"]
    assert len(history) == 1 and history[0]["reason"] == "storm duty"


def test_work_order_critical_pending_approval_200(client):
    create(client)
    response = client.post("/work-orders", json={"tree_id": "T-200"})
    assert response.status_code == 200
    assert response.json()["status"] == "PENDING_APPROVAL"


def test_work_order_medium_simulated_200(client):
    create(client, severity="MEDIUM")
    response = client.post("/work-orders", json={"tree_id": "T-200"})
    assert response.status_code == 200
    assert response.json()["status"] == "SIMULATED"


def test_chat_keeps_session_across_two_calls(client):
    first = client.post("/chat", json={
        "message": "Log CRITICAL inspection for T-300 at Sector 7: cracked branch"})
    assert first.status_code == 200
    session_id = first.json()["session_id"]
    assert session_id
    assert set(first.json()) == {"session_id", "reply", "state"}

    second = client.post("/chat", json={"session_id": session_id,
                                        "message": "show history for that"})
    assert second.json()["session_id"] == session_id
    assert second.json()["state"]["last_tree_id"] == "T-300"
