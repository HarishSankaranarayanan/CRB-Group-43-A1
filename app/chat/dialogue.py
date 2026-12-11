"""Multi-turn dialogue manager for the urban-tree chatbot."""

import re
import uuid

from app.chat.nlu import detect_intent, extract_slots
from app.chat.responses import format_tool_result
from app.db.repository import load_session, save_session
from app.tools.registry import run_tool


_INTENT_TO_TOOL = {
    "log_inspection": "create_inspection",
    "show_queue": "get_queue",
    "reassign": "reassign_inspection",
    "update_status": "update_status",
    "show_history": "get_history",
    "create_work_order": "create_work_order",
    "overview": "get_overview",
    "tree_info": "get_tree",
}

_REQUIRED_SLOTS = {
    "log_inspection": ("tree_id", "location", "severity", "finding"),
    "reassign": ("tree_id", "new_owner", "reason"),
    "update_status": ("tree_id", "status"),
    "show_history": ("tree_id",),
    "create_work_order": ("tree_id",),
    "tree_info": ("tree_id",),
}

_FREE_TEXT_SLOTS = ("location", "finding", "new_owner", "reason")

HELP_TEXT = (
    "I coordinate tree inspections, to help a city decide which damaged tree to fix "
    "first. Every tree has an id like T-001. You can ask, for example:\n"
    "- How many trees are there? / Which trees are critical?\n"
    "- Tell me about T-001\n"
    "- Show the priority queue\n"
    "- Log CRITICAL inspection for T-014 in Sector 7, finding: cracked branch\n"
    "- Reassign T-014 to Priya because Arun moved to storm duty\n"
    "- Mark it in progress / completed\n"
    "- Show history for that\n"
    "- Create a work order for that\n"
    "'it' and 'that' mean the last tree you named. Say 'never mind' to drop a "
    "half-finished request."
)

SCORE_TEXT = (
    "Each active inspection gets a priority score, and the highest score is fixed first:\n"
    "- Severity: CRITICAL 40, HIGH 30, MEDIUM 20, LOW 10\n"
    "- Public exposure: HIGH 10 (road, footpath, school, playground), MEDIUM 5 (park path, "
    "garden), LOW 0\n"
    "- Waiting time: 1 point for every 2 days open, at most 10\n"
    "Ties go to the older inspection. Ask \"tell me about T-001\" to see one tree's score."
)

_ACTION_WORDS = {
    "log_inspection": "log the inspection",
    "reassign": "reassign it",
    "update_status": "change its status",
    "show_history": "show its history",
    "create_work_order": "request the work order",
    "tree_info": "look it up",
}


def _empty_state() -> dict:
    return {"intent": None, "slots": {}, "last_tree_id": None, "last_result": None}


def _one_missing_detail(intent: str, slots: dict) -> str:
    """Return a short question for the first missing detail, or an empty string."""
    severity = slots.get("severity")
    if severity and severity not in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
        return "Which severity should I use: CRITICAL, HIGH, MEDIUM or LOW?"

    for name in _REQUIRED_SLOTS.get(intent, ()):
        if not slots.get(name):
            questions = {
                "tree_id": "Which tree should I use? Please give its T-number.",
                "location": "What is the inspection location?",
                "finding": "What finding did you inspect?",
                "severity": "Which severity should I use: CRITICAL, HIGH, MEDIUM or LOW?",
                "new_owner": "Who should the inspection be reassigned to?",
                "reason": "What reason should I record for the reassignment?",
                "status": "What status should I set: IN_PROGRESS, COMPLETED or CANCELLED?",
            }
            return questions[name]
    return ""


def _first_missing(intent: str, slots: dict) -> str:
    """Name of the first required slot that is still empty, or ''."""
    for name in _REQUIRED_SLOTS.get(intent, ()):
        if not slots.get(name):
            return name
    return ""


def _reply_without_tool(session_id, state, reply, label):
    """Answer without calling a tool: clear the pending request, keep last_tree_id."""
    state["intent"] = None
    state["slots"] = {}
    state["last_result"] = label
    save_session(session_id, state)
    return {"session_id": session_id, "reply": reply, "state": state}


def handle_message(session_id: str, text: str) -> dict:
    """Handle one turn, preserving only the fixed dialogue state keys."""
    session_id = session_id or str(uuid.uuid4())
    saved = load_session(session_id)
    state = _empty_state()
    state.update(saved if isinstance(saved, dict) else {})
    state.setdefault("intent", None)
    state.setdefault("slots", {})
    state.setdefault("last_tree_id", None)
    state.setdefault("last_result", None)

    intent = detect_intent(text, state)

    if intent == "reset":
        return _reply_without_tool(
            session_id, state,
            "Okay, I dropped that request. Nothing was changed.", "reset")
    if intent == "help":
        return _reply_without_tool(session_id, state, HELP_TEXT, "help")
    if intent == "explain_score":
        return _reply_without_tool(session_id, state, SCORE_TEXT, "help")
    if intent == "smalltalk":
        if re.search(r"\bbye\b|\bsee\s+you\b", text, re.IGNORECASE):
            reply = "Goodbye. Come back any time to check the queue."
        else:
            reply = "You're welcome. Ask me about any tree, or type 'help' for examples."
        return _reply_without_tool(session_id, state, reply, "help")

    if intent == "answer_slot":
        intent = state.get("intent") or "fallback"
        slots = dict(state.get("slots", {}))
        asked = _first_missing(intent, slots)
        slots.update(extract_slots(text))
        if asked in _FREE_TEXT_SLOTS and not slots.get(asked):
            slots[asked] = text.strip()
        if intent == "reassign" and asked == "reason" and not slots.get("reason"):
            slots["reason"] = text.strip()
        if asked and not slots.get(asked) and asked not in _FREE_TEXT_SLOTS:
            # The answer did not fill the question: say what we wait for, keep it pending.
            wanted = {"tree_id": "a tree id such as T-001",
                      "severity": "a severity: CRITICAL, HIGH, MEDIUM or LOW",
                      "status": "a status: IN_PROGRESS, COMPLETED or CANCELLED"}.get(asked, asked)
            reply = (f"I still need {wanted} to {_ACTION_WORDS.get(intent, 'continue')}. "
                     "Give it, or say 'never mind' to cancel; type 'help' to see what I can do.")
            state["intent"], state["slots"] = intent, slots
            state["last_result"] = "clarification"
            save_session(session_id, state)
            return {"session_id": session_id, "reply": reply, "state": state}
    else:
        slots = extract_slots(text)

    state["intent"] = intent
    state["slots"] = slots

    if slots.get("tree_id"):
        state["last_tree_id"] = slots["tree_id"]

    if intent == "fallback":
        reply = (
            "Could not do that: I did not understand. I can answer \"how many trees are "
            "there?\" or \"tell me about T-001\", log inspections, show the queue, reassign, "
            "update status, show history and create work orders. Type 'help' for examples. "
            "Nothing was changed."
        )
        state["intent"] = None
        state["slots"] = {}
        state["last_result"] = "fallback"
        save_session(session_id, state)
        return {"session_id": session_id, "reply": reply, "state": state}

    reference_used = bool(re.search(r"\b(?:that|it|same)\b", text, re.IGNORECASE))
    if not slots.get("tree_id") and reference_used:
        if state.get("last_tree_id"):
            slots["tree_id"] = state["last_tree_id"]
        else:
            reply = "Which tree should I use? Please give its T-number."
            state["last_result"] = "asked_for_tree"
            save_session(session_id, state)
            return {"session_id": session_id, "reply": reply, "state": state}

    question = _one_missing_detail(intent, slots)
    if question:
        state["intent"] = intent
        state["slots"] = slots
        state["last_result"] = "clarification"
        save_session(session_id, state)
        return {"session_id": session_id, "reply": question, "state": state}

    tool_name = _INTENT_TO_TOOL[intent]
    tool_args = dict(slots)
    result = run_tool(tool_name, tool_args)

    if slots.get("tree_id"):
        state["last_tree_id"] = slots["tree_id"]
    state["intent"] = None
    state["slots"] = {}
    state["last_result"] = result.status.value
    reply = format_tool_result(result)

    save_session(session_id, state)
    return {"session_id": session_id, "reply": reply, "state": state}
