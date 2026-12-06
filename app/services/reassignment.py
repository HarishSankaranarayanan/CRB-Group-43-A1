"""Reassignment and status-change rules (M2). Stubs for Phase 2."""


def reassign(inspection_id: int, new_owner: str, reason: str, reassigned_by: str) -> dict:
    """Reassign an inspection after checking the rules.

    Returns: the updated inspection dict.
    Raises: NotFound; RuleViolation (bad status, short reason, same owner).
    """
    raise NotImplementedError


def change_status(inspection_id: int, new_status: str) -> dict:
    """Move an inspection to a new status if the transition is allowed.

    Returns: the updated inspection dict.
    Raises: NotFound; RuleViolation for a disallowed transition.
    """
    raise NotImplementedError
