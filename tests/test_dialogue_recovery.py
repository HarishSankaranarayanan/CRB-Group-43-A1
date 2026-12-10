"""Recovery and multi-turn regression tests for the chat dialogue manager."""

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


def test_bare_answer_fills_asked_location(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []

    def fake_run(name, args):
        calls.append((name, args))
        return ToolResult(ExecutionStatus.SUCCESS, "Inspection saved.")

    monkeypatch.setattr(dialogue, "run_tool", fake_run)
    first = dialogue.handle_message(None, "Log CRITICAL inspection for T-014")
    assert "location" in first["reply"].lower()

    second = dialogue.handle_message(first["session_id"], "Lake View Road")
    assert second["state"]["slots"]["location"] == "Lake View Road"
    assert "finding" in second["reply"].lower()


def test_never_mind_drops_pending_request(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []
    monkeypatch.setattr(dialogue, "run_tool", lambda name, args: calls.append((name, args)))

    first = dialogue.handle_message(None, "Reassign T-014 to Priya")
    result = dialogue.handle_message(first["session_id"], "never mind")

    assert "dropped that request" in result["reply"]
    assert "Nothing was changed" in result["reply"]
    assert calls == []


def test_hi_gets_help_not_failed(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []
    monkeypatch.setattr(dialogue, "run_tool", lambda name, args: calls.append((name, args)))

    result = dialogue.handle_message(None, "hi")

    assert "I coordinate tree inspections" in result["reply"]
    assert "Could not do that" not in result["reply"]
    assert calls == []


def test_no_silent_reuse_without_reference(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []

    def fake_run(name, args):
        calls.append((name, args))
        return ToolResult(ExecutionStatus.SUCCESS, "Saved.")

    monkeypatch.setattr(dialogue, "run_tool", fake_run)
    first = dialogue.handle_message(None, "Log T-014 as a high cracked branch in Sector 7")
    result = dialogue.handle_message(first["session_id"], "Create a work order for SEED-003")

    assert "Which tree" in result["reply"]
    assert ("create_work_order", {"tree_id": "T-014"}) not in calls


def test_that_reuses_last_tree(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []

    def fake_run(name, args):
        calls.append((name, args))
        return ToolResult(ExecutionStatus.SUCCESS, "Status updated.")

    monkeypatch.setattr(dialogue, "run_tool", fake_run)
    first = dialogue.handle_message(None, "Log T-014 as a high cracked branch in Sector 7")
    result = dialogue.handle_message(first["session_id"], "Mark that in progress")

    assert calls[-1] == ("update_status", {"tree_id": "T-014", "status": "IN_PROGRESS"})
    assert result["reply"] == "Status updated."


def test_bus_stop_in_finding_is_not_reset(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []

    def fake_run(name, args):
        calls.append((name, args))
        return ToolResult(ExecutionStatus.SUCCESS, "Inspection saved.")

    monkeypatch.setattr(dialogue, "run_tool", fake_run)
    first = dialogue.handle_message(None, "Log T-014 as a critical branch in Sector 7")
    assert "finding" in first["reply"].lower()

    result = dialogue.handle_message(first["session_id"], "bus stop")

    assert "dropped that request" not in result["reply"]
    assert calls[-1][1]["finding"] == "bus stop"


def test_stop_alone_resets(monkeypatch):
    _session_fakes(monkeypatch)
    calls = []
    monkeypatch.setattr(dialogue, "run_tool", lambda name, args: calls.append((name, args)))

    first = dialogue.handle_message(None, "Reassign T-014 to Priya")
    result = dialogue.handle_message(first["session_id"], "stop")

    assert "dropped that request" in result["reply"]
    assert calls == []
