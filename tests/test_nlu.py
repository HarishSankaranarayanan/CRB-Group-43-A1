"""Tests for intent detection and slot extraction."""

import pytest

from app.chat.nlu import detect_intent, extract_slots


@pytest.mark.parametrize("text, expected", [
    ("Log a new inspection", "log_inspection"),
    ("Show highest priorities", "show_queue"),
    ("What is in the priority queue", "show_queue"),
    ("Fix first urgent cases", "show_queue"),
    ("Reassign T-014 to Priya", "reassign"),
    ("Hand over T-014", "reassign"),
    ("Mark T-014 in progress", "update_status"),
    ("Update status to completed", "update_status"),
    ("Cancel the inspection", "update_status"),
    ("Who handled T-014 before", "show_history"),
    ("Why did it move", "show_history"),
    ("Create a work order", "create_work_order"),
    ("Book a crane for T-014", "fallback"),
    ("very bad", "fallback"),
])
def test_detect_intent(text, expected):
    assert detect_intent(text, {}) == expected


def test_pending_intent_returns_answer_slot():
    state = {"intent": "reassign", "slots": {"tree_id": "T-014", "new_owner": "Priya"}}
    assert detect_intent("Arun moved to storm duty", state) == "answer_slot"


def test_priority_phrase_not_masked_by_location_state():
    state = {"intent": None, "slots": {"location": "Sector 7"}}
    assert detect_intent("Show highest priorities", state) == "show_queue"


@pytest.mark.parametrize("text, key, expected", [
    ("reassign T-014 to Priya", "tree_id", "T-014"),
    ("reassign T014 to Ravi", "tree_id", "T-014"),
    ("critical branch on tree", "severity", "CRITICAL"),
    ("roadside cracked branch", "exposure", "HIGH"),
    ("garden branch damage", "exposure", "MEDIUM"),
    ("Reassign T-014 to Priya", "new_owner", "Priya"),
    ("Reassign T-014 because storm duty", "reason", "storm duty"),
    ("reason: crane unavailable", "reason", "crane unavailable"),
    ("Mark T-014 in progress", "status", "IN_PROGRESS"),
    ("Mark T-014 completed", "status", "COMPLETED"),
    ("Cancel T-014", "status", "CANCELLED"),
    ("finding: cracked branch in Sector 7", "finding", "cracked branch"),
])
def test_extract_slots(text, key, expected):
    assert extract_slots(text).get(key) == expected


def test_complex_log_slot_example():
    slots = extract_slots("Log a critical cracked branch on tree T014 in Sector 7")
    assert slots == {
        "tree_id": "T-014",
        "severity": "CRITICAL",
        "finding": "cracked branch",
        "location": "Sector 7",
    }


def test_very_bad_has_no_severity():
    assert "severity" not in extract_slots("very bad")
