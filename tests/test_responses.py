"""Tests for conversation response wording."""

import pytest

from app.chat.responses import format_tool_result
from app.contracts import ExecutionStatus, ToolResult


@pytest.mark.parametrize("status, prefix", [
    (ExecutionStatus.SUCCESS, None),
    (ExecutionStatus.SIMULATED, "Simulation:"),
    (ExecutionStatus.FAILED, "Could not do that:"),
    (ExecutionStatus.PENDING_APPROVAL, "Waiting for approval:"),
])
def test_status_wording(status, prefix):
    reply = format_tool_result(ToolResult(status, "The action result."))
    if prefix:
        assert reply.startswith(prefix)
    else:
        assert reply == "The action result."


def test_queue_listing():
    result = ToolResult(ExecutionStatus.SUCCESS, "Queue retrieved.", {"items": [{
        "tree_id": "T-014", "severity": "CRITICAL", "location": "Sector 7",
        "assigned_to": "Arun", "priority_score": 53, "explanation": "critical high"
    }]})
    reply = format_tool_result(result)
    assert "T-014, CRITICAL, Sector 7, owner Arun, score 53 (critical high)" in reply


def test_history_listing():
    result = ToolResult(ExecutionStatus.SUCCESS, "History retrieved.", {"history": [{
        "previous_owner": "Arun", "new_owner": "Priya", "reason": "storm duty"
    }]})
    assert "Arun to Priya: storm duty" in format_tool_result(result)
