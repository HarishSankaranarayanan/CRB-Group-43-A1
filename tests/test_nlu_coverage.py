"""Wider phrasing coverage for the conversation manager.

The labelled set in tests/data/nlu_eval.jsonl is the same one that
scripts/nlu_eval.py reports on; these tests keep it from regressing.
"""

import importlib.util
import json
from pathlib import Path

import pytest

from app.chat.dialogue import handle_message
from app.chat.nlu import detect_intent, extract_slots

_spec = importlib.util.spec_from_file_location(
    "seed", Path(__file__).resolve().parents[1] / "scripts" / "seed.py")
seed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(seed)

DATA = Path(__file__).parent / "data" / "nlu_eval.jsonl"
EXAMPLES = [json.loads(line) for line in DATA.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.mark.parametrize("example", EXAMPLES, ids=[ex["text"][:40] for ex in EXAMPLES])
def test_labelled_message_gets_expected_intent_and_slots(example):
    assert detect_intent(example["text"], {}) == example["intent"]
    slots = extract_slots(example["text"])
    for name, value in example.get("slots", {}).items():
        assert slots.get(name) == value, name


def test_short_tree_numbers_are_padded():
    assert extract_slots("mark t1 in progress")["tree_id"] == "T-001"
    assert extract_slots("tell me about tree 14")["tree_id"] == "T-014"
    assert extract_slots("history of T-0123")["tree_id"] == "T-0123"


def test_reason_with_a_status_word_is_still_a_reassignment():
    text = "Reassign T-009 to Priya because Ravi finished his shift"
    assert detect_intent(text, {}) == "reassign"


def test_thanks_inside_a_request_is_not_small_talk():
    assert detect_intent("great, now show the queue", {}) == "show_queue"


def test_top_n_reaches_the_queue_tool(db):
    seed.main()
    reply = handle_message("cov-top", "top 5 priorities")["reply"]
    assert reply.startswith("Top 5 in the queue")


def test_score_question_and_small_talk_change_nothing(db):
    reply = handle_message("cov-score", "how is the score calculated?")["reply"]
    assert "CRITICAL 40" in reply and "1 point for every 2 days" in reply
    assert "welcome" in handle_message("cov-thanks", "thanks")["reply"]
    assert handle_message("cov-bye", "bye")["state"]["intent"] is None


def test_small_talk_drops_nothing_silently(db):
    handle_message("cov-pending", "Log inspection T-050")
    state = handle_message("cov-pending", "thanks")["state"]
    assert state["intent"] is None


def test_everyday_words_do_not_interrupt_a_pending_question():
    pending = {"intent": "log_inspection", "slots": {"tree_id": "T-050"}}
    assert detect_intent("the branch is done for, it may fall", pending) == "answer_slot"
    assert detect_intent("near the gate where I found it", pending) == "answer_slot"
    # A new command with its own tree id still starts a new request.
    assert detect_intent("T-003 is done", pending) == "update_status"
