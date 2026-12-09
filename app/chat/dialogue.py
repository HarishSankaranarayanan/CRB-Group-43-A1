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
}

_REQUIRED_SLOTS = {
    "log_inspection": ("tree_id", "location", "severity", "finding"),
    "reassign": ("tree_id", "new_owner", "reason"),
    "update_status": ("tree_id", "status"),
    "show_history": ("tree_id",),
    "create_work_order": ("tree_id",),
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

    if intent == "answer_slot":
        intent = state.get("intent") or "fallback"
        slots = dict(state.get("slots", {}))
        slots.update(extract_slots(text))
        if intent == "reassign" and not slots.get("reason"):
            slots["reason"] = text.strip()
    else:
        slots = extract_slots(text)

    state["intent"] = intent
    state["slots"] = slots

    if slots.get("tree_id"):
        state["last_tree_id"] = slots["tree_id"]

    if intent == "fallback":
        reply = (
            "Could not do that: I can log inspections, show the queue, reassign, "
            "update status, show history and create work orders. Nothing was changed."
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

    if intent in ("reassign", "update_status", "show_history", "create_work_order", "log_inspection"):
        if not slots.get("tree_id") and state.get("last_tree_id") and intent not in ("log_inspection",):
            slots["tree_id"] = state["last_tree_id"]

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
