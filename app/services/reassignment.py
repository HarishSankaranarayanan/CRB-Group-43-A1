"""Reassignment and status-change rules (M2).

The database layer only stores data; the business rules (who may move
where, and when) live here so they can be tested without a database.
"""
from typing import Optional

from app.contracts import STATUSES, NotFound, RuleViolation
from app.db import repository

# The status state machine: for each status, where change_status may go next.
# OPEN -> ASSIGNED is deliberately missing: that only happens through reassign().
ALLOWED_MOVES = {
    "OPEN": ("CANCELLED",),
    "ASSIGNED": ("IN_PROGRESS", "CANCELLED"),
    "IN_PROGRESS": ("COMPLETED", "CANCELLED"),
    "COMPLETED": (),
    "CANCELLED": (),
}
assert set(ALLOWED_MOVES) == set(STATUSES)

FINAL_STATUSES = ("COMPLETED", "CANCELLED")
MIN_REASON_LENGTH = 5


def _load(inspection_id: int) -> dict:
    """Fetch an inspection or raise NotFound.

    The interface says get_inspection returns None when missing; the Phase 1
    code raises NotFound instead. Handling both keeps this module correct
    whichever way the repository behaves.
    """
    inspection: Optional[dict] = repository.get_inspection(inspection_id)
    if inspection is None:
        raise NotFound(f"Inspection {inspection_id} was not found.")
    return inspection


def _name(inspection: dict, capital: bool = True) -> str:
    """How messages refer to an inspection: by its tree id, which users know."""
    tree_id = inspection.get("tree_id")
    name = f"Tree {tree_id}" if tree_id else f"Inspection {inspection['id']}"
    return name if capital else name[0].lower() + name[1:]


def reassign(inspection_id: int, new_owner: str, reason: str, reassigned_by: str) -> dict:
    """Reassign an inspection to a new owner after checking the rules.

    Checks, in order: exists; not COMPLETED/CANCELLED; reason has at least
    5 characters; new owner differs from current owner (ignoring case).
    OPEN becomes ASSIGNED; ASSIGNED and IN_PROGRESS keep their status.

    Returns:
        the updated inspection dict from repository.apply_reassignment.
    Raises:
        NotFound if the inspection does not exist;
        RuleViolation if any rule above is broken (nothing is written).
    """
    inspection = _load(inspection_id)
    status = inspection["status"]

    if status in FINAL_STATUSES:
        raise RuleViolation(
            f"{_name(inspection)} is {status}; a finished inspection "
            "cannot be reassigned."
        )

    reason = (reason or "").strip()
    if len(reason) < MIN_REASON_LENGTH:
        raise RuleViolation(
            f"A reason of at least {MIN_REASON_LENGTH} characters is required "
            "to reassign."
        )

    new_owner = (new_owner or "").strip()
    if not new_owner:
        raise RuleViolation("A new owner is required to reassign.")
    current_owner = inspection.get("assigned_to") or ""
    if new_owner.casefold() == current_owner.strip().casefold():
        raise RuleViolation(
            f"{_name(inspection)} is already assigned to {current_owner}."
        )

    new_status = "ASSIGNED" if status == "OPEN" else status
    return repository.apply_reassignment(
        inspection_id, new_owner, new_status, reason, reassigned_by
    )


def change_status(inspection_id: int, new_status: str) -> dict:
    """Move an inspection to new_status if ALLOWED_MOVES permits it.

    Returns:
        the updated inspection dict from repository.update_status.
    Raises:
        NotFound if the inspection does not exist;
        RuleViolation if new_status is unknown or the move is not allowed.
        The message lists the statuses that ARE allowed next.
    """
    inspection = _load(inspection_id)
    current = inspection["status"]
    allowed = ALLOWED_MOVES[current]
    allowed_text = ", ".join(allowed) if allowed else "none (this status is final)"

    if new_status not in STATUSES:
        raise RuleViolation(
            f"Unknown status {new_status!r}. From {current} the allowed next "
            f"statuses are: {allowed_text}."
        )
    if new_status not in allowed:
        hint = " Use reassign to assign an owner." if (
            current == "OPEN" and new_status == "ASSIGNED") else ""
        raise RuleViolation(
            f"Cannot move {_name(inspection, capital=False)} from {current} to "
            f"{new_status}. Allowed next statuses: {allowed_text}.{hint}"
        )
    return repository.update_status(inspection_id, new_status)
