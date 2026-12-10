"""Dialogue tests for Phase 4, using only fake tools and fake sessions."""

import app.chat.dialogue as dialogue
from app.contracts import ExecutionStatus, ToolResult


def _session_fakes(monkeypatch):
    sessions = {}

    def load(session_id):
        return dict(sessions.get(session_id, {}))

    def save(session_id, state):
        sessions[session_id] = dict(state)

    monkeypatch.setattr(dialogue, "load_session", load)
    monkeypatch.setattr(dialogue, "save_session", save)
    return sessions


def test_uc1_log_inspection_in_one_message(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []

    def fake_run(name, args):
        calls.append((name, args))
        return ToolResult(ExecutionStatus.SUCCESS, "Inspection T-014 was saved.", {"inspection": {"tree_id": "T-014"}})

    monkeypatch.setattr(dialogue, "run_tool", fake_run)
    result = dialogue.handle_message(None, "Log a critical cracked branch on tree T014 in Sector 7")

    assert result["reply"] == "Inspection T-014 was saved."
    assert calls == [("create_inspection", {
        "tree_id": "T-014", "severity": "CRITICAL", "finding": "cracked branch", "location": "Sector 7"
    })]


def test_uc1_missing_severity_then_answer(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []

    def fake_run(name, args):
        calls.append((name, args))
        return ToolResult(ExecutionStatus.SUCCESS, "Inspection T-014 was saved.")

    monkeypatch.setattr(dialogue, "run_tool", fake_run)
    first = dialogue.handle_message(None, "Log a cracked branch on tree T014 in Sector 7")
    assert "Which severity" in first["reply"]
    assert calls == []

    session_id = first["session_id"]
    second = dialogue.handle_message(session_id, "critical")
    assert second["reply"] == "Inspection T-014 was saved."
    assert calls[0][0] == "create_inspection"


def test_uc2_show_queue(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []

    def fake_run(name, args):
        calls.append((name, args))
        return ToolResult(ExecutionStatus.SUCCESS, "Queue retrieved.", {"items": []})

    monkeypatch.setattr(dialogue, "run_tool", fake_run)
    result = dialogue.handle_message(None, "What should we fix first?")

    assert result["reply"] == "Queue retrieved."
    assert calls == [("get_queue", {})]


def test_uc3_reassignment_asks_reason_then_calls(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []

    def fake_run(name, args):
        calls.append((name, args))
        return ToolResult(ExecutionStatus.SUCCESS, "T-014 reassigned.")

    monkeypatch.setattr(dialogue, "run_tool", fake_run)
    first = dialogue.handle_message(None, "Reassign T-014 to Priya")
    assert "reason" in first["reply"].lower()
    assert calls == []

    second = dialogue.handle_message(first["session_id"], "Arun moved to storm duty")
    assert calls == [("reassign_inspection", {
        "tree_id": "T-014", "new_owner": "Priya", "reason": "Arun moved to storm duty"
    })]


def test_uc4_reference_uses_last_tree(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []

    def fake_run(name, args):
        calls.append((name, args))
        return ToolResult(ExecutionStatus.SUCCESS, "Status updated.")

    monkeypatch.setattr(dialogue, "run_tool", fake_run)
    first = dialogue.handle_message(None, "Log a high dead branch on tree T014 in Sector 7")
    second = dialogue.handle_message(first["session_id"], "Mark that one in progress")

    assert calls[-1] == ("update_status", {"status": "IN_PROGRESS", "tree_id": "T-014"})


def test_uc5_history(monkeypatch):
    _session_fakes(monkeypatch)

    def fake_run(name, args):
        assert (name, args) == ("get_history", {"tree_id": "T-014"})
        return ToolResult(ExecutionStatus.SUCCESS, "History retrieved.", {"history": []})

    monkeypatch.setattr(dialogue, "run_tool", fake_run)
    result = dialogue.handle_message(None, "Who handled T-014 before?")
    assert result["reply"] == "History retrieved."


def test_uc6_work_order_simulated_and_pending(monkeypatch):
    _session_fakes(monkeypatch)

    monkeypatch.setattr(dialogue, "run_tool", lambda name, args:
        ToolResult(ExecutionStatus.SIMULATED, "This is a simulation and no real work-order system was contacted."))
    simulated = dialogue.handle_message(None, "Create a work order for T-014")
    assert simulated["reply"].lower().count("simulation") == 1
    assert "simulation" in simulated["reply"].lower()

    monkeypatch.setattr(dialogue, "run_tool", lambda name, args:
        ToolResult(ExecutionStatus.PENDING_APPROVAL, "The work order is waiting for supervisor approval; nothing has been sent."))
    pending = dialogue.handle_message(None, "Create a work order for T-014")
    assert pending["reply"].lower().count("approval") == 1
    assert "approval" in pending["reply"].lower()


def test_n1_reassign_it_without_previous_tree(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []
    monkeypatch.setattr(dialogue, "run_tool", lambda name, args: calls.append((name, args)))

    result = dialogue.handle_message(None, "Reassign it")
    assert "Which tree" in result["reply"]
    assert calls == []


def test_n2_invalid_severity(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []
    monkeypatch.setattr(dialogue, "run_tool", lambda name, args: calls.append((name, args)))

    first = dialogue.handle_message(None, "Log a very bad branch on tree T014 in Sector 7")
    result = dialogue.handle_message(first["session_id"], "very bad")
    assert "CRITICAL, HIGH, MEDIUM or LOW" in result["reply"]
    assert calls == []


def test_n4_fallback(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []
    monkeypatch.setattr(dialogue, "run_tool", lambda name, args: calls.append((name, args)))

    result = dialogue.handle_message(None, "Book a crane for T-014")
    assert result["reply"] .startswith("Could not do that:")
    assert calls == []


def test_m1_multi_turn_reference(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []

    def fake_run(name, args):
        calls.append((name, args))
        return ToolResult(ExecutionStatus.SUCCESS, "T-020 reassigned.")

    monkeypatch.setattr(dialogue, "run_tool", fake_run)
    first = dialogue.handle_message(None, "Log T-020 as a medium branch")
    second = dialogue.handle_message(first["session_id"], "Show priorities")
    third = dialogue.handle_message(second["session_id"], "Reassign that one to Ravi because storm duty")

    assert third["reply"] == "T-020 reassigned."
    assert calls[-1] == ("reassign_inspection", {
        "tree_id": "T-020", "new_owner": "Ravi", "reason": "storm duty"
    })


def test_queue_regression_after_location(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []

    def fake_run(name, args):
        calls.append((name, args))
        return ToolResult(ExecutionStatus.SUCCESS, "Queue retrieved.", {"items": []})

    monkeypatch.setattr(dialogue, "run_tool", fake_run)
    first = dialogue.handle_message(None, "The location is Sector 7")
    second = dialogue.handle_message(first["session_id"], "Show highest priorities")

    assert second["reply"] == "Queue retrieved."
    assert calls == [("get_queue", {})]
