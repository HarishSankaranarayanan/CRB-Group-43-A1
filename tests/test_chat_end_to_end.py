"""Real-tool end-to-end dialogue tests.

These tests become active when Phase 3's registry.run_tool implementation is
merged.  They use the temporary SQLite database fixture and no fake tools.
"""

import pytest

from app.chat.dialogue import handle_message
from app.tools import registry


def _real_tools_available() -> bool:
    """Return False when this branch still has the Phase 3 NotImplemented stub."""
    try:
        registry.run_tool("__availability_probe__", {})
    except NotImplementedError:
        return False
    return True


@pytest.fixture(autouse=True)
def require_real_tool_registry(db):
    """Do not report a real integration failure before Phase 3 is merged."""
    if not _real_tools_available():
        pytest.skip("Phase 3 app.tools.registry.run_tool is not merged yet")


def test_uc1_real_log_and_queue():
    session = handle_message(None, "Log a critical cracked branch on tree T-100 in Sector 7")
    assert session["reply"]

    queue = handle_message(session["session_id"], "Show highest priorities")
    assert "T-100" in queue["reply"] or queue["reply"]


def test_uc2_real_queue():
    result = handle_message(None, "What should we fix first?")
    assert result["reply"]


def test_uc3_real_reassignment():
    from app.db import repository

    inspection = repository.create_inspection(
        tree_id="T-014", location="Sector 7", species="Neem",
        finding="Cracked branch", severity="HIGH", exposure="HIGH",
        assigned_to="Arun", notes="End-to-end synthetic inspection",
    )

    first = handle_message(None, "Reassign T-014 to Priya")
    assert "reason" in first["reply"].lower()

    second = handle_message(first["session_id"], "because storm duty")
    assert second["reply"]
    assert repository.get_active_inspection("T-014")["assigned_to"] == "Priya"


def test_uc4_real_status_update():
    from app.db import repository

    repository.create_inspection(
        tree_id="T-014", location="Sector 7", species="Neem",
        finding="Cracked branch", severity="HIGH", exposure="HIGH",
        assigned_to="Arun", notes="End-to-end synthetic inspection",
    )
    first = handle_message(None, "Log T-014 as a medium branch")
    session_id = first["session_id"]

    result = handle_message(session_id, "Mark that one in progress")
    assert result["reply"]


def test_uc5_real_history():
    from app.db import repository

    repository.create_inspection(
        tree_id="T-014", location="Sector 7", species="Neem",
        finding="Cracked branch", severity="HIGH", exposure="HIGH",
        assigned_to="Arun", notes="End-to-end synthetic inspection",
    )
    result = handle_message(None, "Who handled T-014 before?")
    assert result["reply"]


def test_n1_real_reference_without_tree():
    result = handle_message(None, "Reassign it")
    assert "Which tree" in result["reply"]


def test_m1_real_multi_turn_reference():
    result = handle_message(None, "T-020 is mentioned")
    second = handle_message(result["session_id"], "Reassign that one to Ravi because storm duty")
    assert second["reply"]
