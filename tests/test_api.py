import pytest
from fastapi.testclient import TestClient

from app.database import DB_PATH, init_db, get_connection
from app.main import app

@pytest.fixture(autouse=True)
def clean_database():
    if DB_PATH.exists():
        DB_PATH.unlink()
    init_db()
    yield
    if DB_PATH.exists():
        DB_PATH.unlink()

client = TestClient(app)

def create(tree_id="T-001", severity="HIGH", owner=None):
    response = client.post("/inspections", json={
        "tree_id": tree_id,
        "location": "Sector 7, roadside",
        "species": "Neem",
        "finding": "Dead branch over pedestrian path",
        "severity": severity,
        "assigned_to": owner,
        "notes": "Inspect within the next shift",
    })
    assert response.status_code == 201
    return response.json()

def test_create_and_priority_queue():
    low = create("T-LOW", "LOW")
    critical = create("T-CRIT", "CRITICAL")
    medium = create("T-MED", "MEDIUM")
    response = client.get("/queue")
    assert response.status_code == 200
    queue = response.json()
    assert [item["tree_id"] for item in queue][:3] == ["T-CRIT", "T-MED", "T-LOW"]

def test_reassignment_preserves_reason_and_previous_owner():
    item = create(owner="Arun")
    response = client.patch(f"/inspections/{item['id']}/reassign", json={
        "new_owner": "Priya",
        "reason": "Arun transferred to emergency storm response",
        "reassigned_by": "Coordinator",
    })
    assert response.status_code == 200
    assert response.json()["assigned_to"] == "Priya"
    history = client.get(f"/inspections/{item['id']}/history").json()
    assert history[0]["previous_owner"] == "Arun"
    assert history[0]["reason"] == "Arun transferred to emergency storm response"

def test_status_filter_and_status_update():
    item = create()
    updated = client.patch(f"/inspections/{item['id']}/status", json={"status": "in_progress"})
    assert updated.status_code == 200
    assert updated.json()["status"] == "IN_PROGRESS"
    filtered = client.get("/inspections?status=IN_PROGRESS")
    assert len(filtered.json()) == 1

def test_duplicate_tree_id_is_rejected():
    create("T-DUP")
    duplicate = client.post("/inspections", json={
        "tree_id": "T-DUP", "location": "Sector 8", "finding": "Root decay", "severity": "HIGH"
    })
    assert duplicate.status_code == 409

def test_invalid_severity_is_rejected():
    response = client.post("/inspections", json={
        "tree_id": "T-X", "location": "Sector 1", "finding": "Broken limb", "severity": "URGENT"
    })
    assert response.status_code == 422

def test_unknown_inspection_returns_not_found():
    assert client.get("/inspections/999").status_code == 404

def test_chat_retains_session_and_reports_queue():
    create("T-Q", "CRITICAL", "Priya")
    first = client.post("/chat", json={"message": "Show highest priorities"})
    assert first.status_code == 200
    session_id = first.json()["session_id"]
    assert "T-Q" in first.json()["response"]
    second = client.post("/chat", json={"session_id": session_id, "message": "status summary"})
    assert second.status_code == 200
    assert second.json()["session_id"] == session_id

def test_chat_retains_location_across_turns():
    first = client.post("/chat", json={"message": "Inspection location: Sector 7 roadside"})
    assert first.status_code == 200
    session_id = first.json()["session_id"]
    assert "sector 7 roadside" in first.json()["response"]

    second = client.post("/chat", json={"session_id": session_id, "message": "Use that location for the follow-up"})
    assert second.status_code == 200
    assert "sector 7 roadside" in second.json()["response"]

def test_unknown_tool_is_graceful_and_does_not_claim_success():
    response = client.post("/chat", json={"message": "unknown tool for work order"})
    assert "FAILED" in response.json()["response"]
    assert "No inspection or work-order operation was changed" in response.json()["response"]
