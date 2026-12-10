"""Read-only questions (M4 tools + M3 intents): overview counts, one-tree lookup,
help phrasings, and a pending question that is not answered."""
import importlib.util
from pathlib import Path

from app.chat.dialogue import handle_message
from app.chat.nlu import detect_intent
from app.contracts import ExecutionStatus
from app.db import repository
from app.tools.registry import run_tool

spec = importlib.util.spec_from_file_location(
    "seed", Path(__file__).resolve().parents[1] / "scripts" / "seed.py")
seed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seed)


def test_overview_counts_on_seed(db):
    seed.main()
    result = run_tool("get_overview", {})
    assert result.status == ExecutionStatus.SUCCESS
    assert "11 active tree inspections (1 more finished)" in result.message
    assert "CRITICAL 3" in result.message and "Fix first: T-001" in result.message


def test_overview_filters(db):
    seed.main()
    critical = run_tool("get_overview", {"severity": "critical"})
    assert critical.data["count"] == 3 and "T-009" in critical.message
    done = run_tool("get_overview", {"status": "COMPLETED"})
    assert done.data["count"] == 1 and "T-008" in done.message


def test_overview_empty_database(db):
    repository.init_db()
    assert "no active inspections" in run_tool("get_overview", {}).message


def test_tree_lookup_active_and_finished(db):
    seed.main()
    active = run_tool("get_tree", {"tree_id": "t-002"})
    assert "number 7 in the queue" in active.message and "Reassigned 1 time" in active.message
    finished = run_tool("get_tree", {"tree_id": "T-008"})
    assert "not in the queue" in finished.message
    missing = run_tool("get_tree", {"tree_id": "T-999"})
    assert missing.data["error"] == "not_found"


def test_detect_new_intents():
    assert detect_intent("how many trees are available", {}) == "overview"
    assert detect_intent("which trees are critical?", {}) == "overview"
    assert detect_intent("list all inspections", {}) == "overview"
    assert detect_intent("tell me about T-001", {}) == "tree_info"
    assert detect_intent("what is the status of T-002", {}) == "tree_info"
    assert detect_intent("who is working on T-005", {}) == "tree_info"
    assert detect_intent("set the status of T-002 to completed", {}) == "update_status"
    assert detect_intent("what is this app?", {}) == "help"
    assert detect_intent("how do I use this", {}) == "help"


def test_chat_answers_how_many_on_real_data(db):
    seed.main()
    reply = handle_message(None, "How many trees are available?")
    assert reply["state"]["last_result"] == "SUCCESS"
    assert "11 active tree inspections" in reply["reply"]


def test_chat_lookup_sets_last_tree(db):
    seed.main()
    first = handle_message(None, "Tell me about T-005")
    assert "Tree T-005" in first["reply"]
    second = handle_message(first["session_id"], "show history for that")
    assert second["state"]["last_tree_id"] == "T-005"


def test_unanswered_question_explains_and_can_switch(db):
    seed.main()
    asked = handle_message(None, "Show history")                  # no tree given
    assert "T-number" in asked["reply"]
    again = handle_message(asked["session_id"], "hmm, not sure")
    assert "I still need a tree id" in again["reply"] and "never mind" in again["reply"]
    switched = handle_message(asked["session_id"], "how many trees are there")
    assert "active tree inspections" in switched["reply"]
