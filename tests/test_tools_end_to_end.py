"""End-to-end test of the tool layer on the real repository and services.

No fakes: every call goes run_tool -> services -> repository -> a temporary
SQLite database created by the db fixture in tests/conftest.py.
"""
from app.contracts import ExecutionStatus
from app.db import repository
from app.tools.registry import run_tool


def test_full_inspection_lifecycle_for_one_tree(db):
    # 1. Log a CRITICAL, high-exposure inspection owned by Arun.
    created = run_tool("create_inspection", {
        "tree_id": "T-100", "location": "MG Road junction", "species": "Rain tree",
        "finding": "Large cracked limb over footpath", "severity": "CRITICAL",
        "exposure": "HIGH", "assigned_to": "Arun"})
    assert created.status == ExecutionStatus.SUCCESS, created.message
    assert created.data["inspection"]["status"] == "ASSIGNED"
    assert created.data["priority_score"] == 50
    assert created.data["rank"] == 1

    # A lower-priority tree so the queue has something to rank against.
    low = run_tool("create_inspection", {
        "tree_id": "T-200", "location": "Side lane", "finding": "Dead twigs",
        "severity": "LOW"})
    assert low.status == ExecutionStatus.SUCCESS and low.data["rank"] == 2

    # 2. The queue lists T-100 first.
    queue = run_tool("get_queue", {})
    assert queue.status == ExecutionStatus.SUCCESS
    assert queue.data["items"][0]["tree_id"] == "T-100"

    # 3. Reassign to Priya with a reason.
    moved = run_tool("reassign_inspection", {
        "tree_id": "T-100", "new_owner": "Priya", "reason": "Arun is on leave"})
    assert moved.status == ExecutionStatus.SUCCESS, moved.message
    assert moved.data["inspection"]["assigned_to"] == "Priya"
    assert "Arun" in moved.message and "Priya" in moved.message

    # 4. Start the work.
    started = run_tool("update_status", {"tree_id": "T-100", "status": "IN_PROGRESS"})
    assert started.status == ExecutionStatus.SUCCESS, started.message

    # 5. History shows exactly one reassignment.
    history = run_tool("get_history", {"tree_id": "T-100"})
    assert history.status == ExecutionStatus.SUCCESS
    assert len(history.data["history"]) == 1
    entry = history.data["history"][0]
    assert (entry["previous_owner"], entry["new_owner"]) == ("Arun", "Priya")
    assert entry["reassigned_by"] == "chat user"

    # 6. A CRITICAL work order waits for approval, and is stored that way.
    order = run_tool("create_work_order", {"tree_id": "T-100"})
    assert order.status == ExecutionStatus.PENDING_APPROVAL
    assert order.data["work_order"]["status"] == "PENDING_APPROVAL"

    # 7. Finish the job.
    done = run_tool("update_status", {"tree_id": "T-100", "status": "COMPLETED"})
    assert done.status == ExecutionStatus.SUCCESS, done.message
    assert repository.get_active_inspection("T-100") is None

    # 8. A finished inspection cannot be reassigned.
    late = run_tool("reassign_inspection", {
        "tree_id": "T-100", "new_owner": "Ravi", "reason": "Too late to move"})
    assert late.status == ExecutionStatus.FAILED
    assert late.data["error"] == "rule_violation"
    assert "nothing was changed" in late.message.lower()
    assert len(repository.get_history(created.data["inspection"]["id"])) == 1

    # 9. The same tree can get a new inspection now the old one is closed.
    again = run_tool("create_inspection", {
        "tree_id": "T-100", "location": "MG Road junction",
        "finding": "Regrowth check", "severity": "LOW"})
    assert again.status == ExecutionStatus.SUCCESS, again.message
    assert again.data["inspection"]["id"] != created.data["inspection"]["id"]


def test_simulated_work_order_on_real_database(db):
    run_tool("create_inspection", {"tree_id": "T-300", "location": "Park",
                                   "finding": "Leaning", "severity": "MEDIUM"})
    result = run_tool("create_work_order", {"tree_id": "T-300"})
    assert result.status == ExecutionStatus.SIMULATED
    assert result.data["work_order"]["status"] == "SIMULATED"


def test_duplicate_active_inspection_fails_on_real_database(db):
    args = {"tree_id": "T-400", "location": "Park", "finding": "Rot", "severity": "HIGH"}
    assert run_tool("create_inspection", args).status == ExecutionStatus.SUCCESS
    second = run_tool("create_inspection", args)
    assert second.data["error"] == "rule_violation"
    assert len(repository.list_inspections()) == 1
