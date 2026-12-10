"""Intent detection and slot extraction for the conversation manager."""

import re


_RESET = r"\b(never\s*mind|forget\s+(?:it|that)|start\s+over)\b|^\s*stop\s*$"
_HELP = (r"^\s*(hi|hello|hey|help)\b|\bwhat\s+can\s+(?:you|i)\s+do\b|\bhow\s+(?:do\s+i|to)\s+use\b"
         r"|\bwhat\s+is\s+this\b|\bwhat\s+does\s+(?:this|it)\s+do\b|\bhow\s+does\s+(?:this|it)\s+work\b")
# Questions about one tree ("tell me about T-001", "status of T-002"). Checked
# before the action intents, but never when the message asks for a status change.
_TREE_INFO = (r"\btell\s+me\s+about\b|\bdetails?\b|\binfo(?:rmation)?\b|\bstatus\s+of\b"
              r"|\bscore\s+of\b|\bpriority\s+of\b|\bwho\s+is\s+(?:working\s+on|assigned|handling)\b"
              r"|\bwhat\s+about\b")
_STATUS_CHANGE = r"\bmark\b|\bset\b|\bmove\b|\bto\s+(?:in\s+progress|completed?|cancel)"
# Questions about the whole set ("how many trees", "which trees are critical").
_OVERVIEW = (r"\bhow\s+many\b|\bsummary\b|\boverview\b|\bstat(?:s|istics)\b|\bcount\b"
             r"|\b(?:list|show)\s+(?:me\s+)?(?:all|every)\b|\ball\s+(?:the\s+)?(?:trees|inspections)\b"
             r"|\bwhich\s+(?:trees|inspections)\b")

_CLEAR_INTENTS = (
    ("create_work_order", (r"\bwork\s+order\b",)),
    ("show_history", (r"\bhistory\b", r"\bwho\s+handled\b", r"\bwhy\s+did\s+it\s+move\b")),
    ("update_status", (r"\bmark\b", r"\bstatus\b", r"\bin\s+progress\b", r"\bcompleted?\b", r"\bcancel(?:led)?\b")),
    ("reassign", (r"\breassign\b", r"\bhand\s+over\b")),
    ("show_queue", (r"\bpriorities\b", r"\bpriority\b", r"\bqueue\b", r"\bfix\s+first\b", r"\burgent\b")),
    ("log_inspection", (r"\blog\b", r"\bnew\s+inspection\b", r"\binspected\b")),
)


def detect_intent(text: str, state: dict) -> str:
    """Return one supported intent name, or ``answer_slot`` for a pending detail."""
    lowered = text.lower()
    if re.search(_RESET, lowered):
        return "reset"
    if re.search(_HELP, lowered):
        return "help"
    has_tree = re.search(r"\bt[- ]?\d+\b", lowered)
    if has_tree and re.search(_TREE_INFO, lowered) and not re.search(_STATUS_CHANGE, lowered):
        return "tree_info"
    if not has_tree and re.search(_OVERVIEW, lowered):
        return "overview"
    for intent, patterns in _CLEAR_INTENTS:
        if any(re.search(pattern, lowered) for pattern in patterns):
            return intent

    if state.get("intent"):
        return "answer_slot"
    return "fallback"


def extract_slots(text: str) -> dict:
    """Extract only the supported dialogue slots from *text*."""
    slots: dict = {}

    tree_match = re.search(r"\b(t[- ]?\d+)\b", text, re.IGNORECASE)
    if tree_match:
        token = re.sub(r"[- ]", "", tree_match.group(1)).upper()
        digits = token[1:] if token.startswith("T") else ""
        slots["tree_id"] = f"T-{digits}" if digits else token

    severity_match = re.search(r"\b(critical|high|medium|low)\b", text, re.IGNORECASE)
    if severity_match:
        slots["severity"] = severity_match.group(1).upper()

    lowered = text.lower()
    if re.search(r"\b(footpath|road|roadside|school|playground)\b", lowered):
        slots["exposure"] = "HIGH"
    elif re.search(r"\b(park\s+path|garden)\b", lowered):
        slots["exposure"] = "MEDIUM"

    owner_match = re.search(r"\b(?:reassign|hand\s+over)\b.*?\bto\s+([A-Za-z][A-Za-z'-]*)", text, re.IGNORECASE)
    if owner_match:
        slots["new_owner"] = owner_match.group(1).strip().capitalize()

    reason_match = re.search(r"\b(?:because|reason\s*:)\s*(.+)$", text, re.IGNORECASE)
    if reason_match:
        slots["reason"] = reason_match.group(1).strip()

    status_match = re.search(r"\bin\s+progress\b|\bcompleted?\b|\bcancel(?:led)?\b", text, re.IGNORECASE)
    if status_match:
        found = status_match.group(0).lower()
        if "progress" in found:
            slots["status"] = "IN_PROGRESS"
        elif "complet" in found:
            slots["status"] = "COMPLETED"
        else:
            slots["status"] = "CANCELLED"

    location_match = re.search(
        r"(?:\blocation\s*:\s*|\bin\s+)(?!progress\b)(.+?)(?=\s*,|\s+because\b|$)",
        text,
        re.IGNORECASE,
    )
    if location_match:
        location = location_match.group(1).strip(" ,")
        if location:
            slots["location"] = location

    finding_match = re.search(r"\bfinding\s*:\s*(.+?)(?=\s+(?:in|location|because)\b|,|$)", text, re.IGNORECASE)
    if finding_match:
        slots["finding"] = finding_match.group(1).strip(" ,")
    else:
        severity_match = re.search(r"\b(critical|high|medium|low)\b", text, re.IGNORECASE)
        if severity_match:
            after_severity = text[severity_match.end():]
            damage_match = re.search(r"\s+(.+?)\s+on\b", after_severity, re.IGNORECASE)
            if damage_match:
                slots["finding"] = damage_match.group(1).strip(" ,")
        if "finding" not in slots:
            branch_match = re.search(r"\b((?:cracked|dead|damaged|broken|leaning)[^,.]*branch)\b", text, re.IGNORECASE)
            if branch_match:
                slots["finding"] = branch_match.group(1).strip(" ,")

    return slots
