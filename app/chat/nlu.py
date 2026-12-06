"""Intent detection and slot extraction (M3). Stubs for Phase 4."""


def detect_intent(text: str, state: dict) -> str:
    """Return the intent name for a user message, given the dialogue state."""
    raise NotImplementedError


def extract_slots(text: str) -> dict:
    """Return slots found in the text (tree_id, severity, new_owner, ...)."""
    raise NotImplementedError
