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
_STATUS_CHANGE = (r"\bmark\b|\bset\b|\bmove\b|\bto\s+(?:in\s+progress|completed?|cancel)"
                  r"|\bdone\b|\bfinish(?:ed)?\b|\bclosed?\b|\bstart(?:ed)?\b")
# Small talk and a question about the scoring rules: answered without a tool.
_THANKS = (r"^\s*(?:ok(?:ay)?[\s,]*)?(?:thanks?(?:\s+a\s+lot)?|thank\s+you(?:\s+(?:so|very)\s+much)?|thx|cheers"
           r"|great|cool|bye|good\s*bye|see\s+you(?:\s+later)?)\s*[!.]*\s*$")
_SCORE_HELP = (r"\bhow\s+(?:is|are|do\s+you)\s+(?:the\s+)?(?:score|scores|priority|priorities)"
               r"\s*(?:calculated|computed|worked\s+out|decided|set)?\b"
               r"|\bhow\s+do\s+you\s+(?:score|prioriti[sz]e|rank)\b|\bexplain\s+(?:the\s+)?(?:score|scoring|priority)\b")
# Questions about the whole set ("how many trees", "which trees are critical").
_OVERVIEW = (r"\bhow\s+many\b|\bsummary\b|\boverview\b|\bstat(?:s|istics)\b|\bcount\b"
             r"|\b(?:list|show)\s+(?:me\s+)?(?:all|every)\b|\ball\s+(?:the\s+)?(?:trees|inspections)\b"
             r"|\bwhich\s+(?:trees|inspections)\b")

# Checked in this order. Reassign comes before status so that a reason such as
# "because Arun finished his shift" does not read as a status change.
# Each entry: (intent, command words, everyday words). The everyday words are
# used only when no question is pending, so that an answer such as "the branch
# is done for" still fills the slot that was asked.
_CLEAR_INTENTS = (
    ("create_work_order", (r"\bwork\s+order\b",), ()),
    ("show_history", (r"\bhistory\b", r"\bwho\s+handled\b", r"\bwhy\s+did\s+it\s+move\b"),
     (r"\bwho\s+had\b", r"\bwhy\s+(?:was|did|is)\b.*\b(?:reassigned|moved|handed|transferred)\b",
      r"\breassignments\b")),
    ("reassign", (r"\breassign\b", r"\bhand\s+over\b"),
     (r"\bhand\s+it\s+over\b", r"\bassign\b", r"\btransfer\b",
      r"\bgive\s+(?:it|that|t[- ]?\d+|tree\s+\d+)\s+to\b")),
    ("update_status", (r"\bmark\b", r"\bstatus\b", r"\bin\s+progress\b", r"\bcompleted?\b", r"\bcancel(?:led)?\b"),
     (r"\bin-progress\b", r"\bdone\b", r"\bfinish(?:ed)?\b", r"\bclosed?\b", r"\bfixed\b", r"\bresolved\b",
      r"\bstart(?:ed)?\s+(?:work|working)\b", r"\bwork\s+(?:has\s+)?started\b", r"\bbegin\s+work\b")),
    ("show_queue", (r"\bpriorities\b", r"\bpriority\b", r"\bqueue\b", r"\bfix\s+first\b", r"\burgent\b"),
     (r"\branking\b", r"\bmost\s+(?:dangerous|important)\b")),
    ("log_inspection", (r"\blog\b", r"\bnew\s+inspection\b", r"\binspected\b"),
     (r"\breport\b", r"\b(?:found|spotted|noticed|observed)\b", r"\brecord\s+(?:a|an|new)\b")),
)


def detect_intent(text: str, state: dict) -> str:
    """Return one supported intent name, or ``answer_slot`` for a pending detail."""
    lowered = text.lower()
    if re.search(_RESET, lowered):
        return "reset"
    if re.search(_HELP, lowered):
        return "help"
    if re.search(_THANKS, lowered):
        return "smalltalk"
    if re.search(_SCORE_HELP, lowered):
        return "explain_score"
    has_tree = re.search(r"\bt[- ]?\d+\b|\btree\s+\d+\b", lowered)
    if has_tree and re.search(_TREE_INFO, lowered) and not re.search(_STATUS_CHANGE, lowered):
        return "tree_info"
    if not has_tree and re.search(_OVERVIEW, lowered):
        return "overview"
    pending = bool(state.get("intent"))
    for intent, commands, everyday in _CLEAR_INTENTS:
        patterns = commands if pending and not has_tree else commands + everyday
        if any(re.search(pattern, lowered) for pattern in patterns):
            return intent

    if state.get("intent"):
        return "answer_slot"
    return "fallback"


def extract_slots(text: str) -> dict:
    """Extract only the supported dialogue slots from *text*."""
    slots: dict = {}

    tree_match = re.search(r"\bt[- ]?(\d+)\b|\btree\s+(?:number\s+)?(\d+)\b", text, re.IGNORECASE)
    if tree_match:
        digits = tree_match.group(1) or tree_match.group(2)
        # Tree ids have at least three digits: "t1" and "tree 14" mean T-001 and T-014.
        slots["tree_id"] = f"T-{digits.zfill(3)}"

    limit_match = re.search(r"\btop\s+(\d{1,2})\b", text, re.IGNORECASE)
    if limit_match:
        slots["limit"] = int(limit_match.group(1))

    severity_match = re.search(r"\b(critical|high|medium|low)\b", text, re.IGNORECASE)
    if severity_match:
        slots["severity"] = severity_match.group(1).upper()

    lowered = text.lower()
    if re.search(r"\b(footpath|road|roadside|school|playground)\b", lowered):
        slots["exposure"] = "HIGH"
    elif re.search(r"\b(park\s+path|garden)\b", lowered):
        slots["exposure"] = "MEDIUM"

    owner_match = re.search(
        r"\b(?:re)?assign\b.*?\bto\s+([A-Za-z][A-Za-z'-]*)"
        r"|\b(?:hand\s+(?:it\s+|that\s+)?over|transfer|give)\b.*?\bto\s+([A-Za-z][A-Za-z'-]*)",
        text, re.IGNORECASE)
    if owner_match:
        owner = (owner_match.group(1) or owner_match.group(2)).strip()
        if owner.lower() not in ("in", "the", "a", "an", "it", "that", "someone", "completed", "cancelled"):
            slots["new_owner"] = owner.capitalize()

    reason_match = re.search(r"\b(?:because|since|due\s+to|reason\s*(?::|is))\s*(.+)$", text, re.IGNORECASE)
    if reason_match:
        slots["reason"] = reason_match.group(1).strip()

    status_match = re.search(
        r"\bin[\s-]progress\b|\bcompleted?\b|\bcancel(?:led)?\b|\bdone\b|\bfinish(?:ed)?\b|\bclosed?\b"
        r"|\bfixed\b|\bresolved\b|\bstart(?:ed)?\s+(?:work|working)\b|\bwork\s+(?:has\s+)?started\b"
        r"|\bbegin\s+work\b",
        text, re.IGNORECASE)
    if status_match:
        found = status_match.group(0).lower()
        if "progress" in found or "start" in found or "begin" in found:
            slots["status"] = "IN_PROGRESS"
        elif "cancel" not in found:
            slots["status"] = "COMPLETED"
        else:
            slots["status"] = "CANCELLED"

    location_match = re.search(
        r"(?:\blocation\s*:\s*|\bin\s+|\bat\s+|\bnear\s+)(?!progress\b|least\b|risk\b)(.+?)(?=\s*,|\s+because\b|$)",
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
        if "finding" not in slots:
            # Free phrasing: "a leaning trunk on T-030", "root rot near the school".
            damage_match = re.search(
                r"\b((?:cracked|dead|damaged|broken|leaning|split|hollow|rotten|rotting|diseased|uprooted"
                r"|fallen|hanging|loose|dying)\s+[a-z]+(?:\s+(?!on\b|at\b|in\b|near\b|over\b|for\b)[a-z]+)?"
                r"|(?:root|stem|trunk)\s+rot|fung\w+(?:\s+growth)?|termites?(?:\s+damage)?)\b",
                text, re.IGNORECASE)
            if damage_match:
                slots["finding"] = damage_match.group(1).strip(" ,")

    return slots
