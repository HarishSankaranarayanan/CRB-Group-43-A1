"""Data layer (M1): all SQLite access lives here. Stubs for Phase 1."""
from typing import Optional


def init_db() -> None:
    """Create tables, indexes and constraints if they do not exist.

    Returns: None. Raises: nothing.
    """
    raise NotImplementedError


def create_inspection(tree_id: str, location: str, species: str, finding: str,
                      severity: str, exposure: str, assigned_to: Optional[str],
                      notes: str) -> dict:
    """Insert a new inspection.

    Args: tree_id, location, species, finding, severity, exposure,
    assigned_to (may be None), notes.
    Returns: the created inspection as a dict.
    Raises: RuleViolation if the tree already has an active inspection.
    """
    raise NotImplementedError


def get_inspection(inspection_id: int) -> dict:
    """Fetch one inspection by id.

    Returns: the inspection dict. Raises: NotFound if it does not exist.
    """
    raise NotImplementedError


def get_active_inspection(tree_id: str) -> Optional[dict]:
    """Return the tree's active (not COMPLETED/CANCELLED) inspection or None."""
    raise NotImplementedError


def get_latest_inspection(tree_id: str) -> Optional[dict]:
    """Return the tree's most recent inspection of any status, or None."""
    raise NotImplementedError


def list_inspections(status: Optional[str] = None) -> list[dict]:
    """List inspections, optionally filtered by status.

    Returns: list of inspection dicts. Raises: nothing.
    """
    raise NotImplementedError


def update_status(inspection_id: int, status: str) -> dict:
    """Set an inspection's status.

    Returns: the updated inspection dict. Raises: NotFound.
    """
    raise NotImplementedError


def apply_reassignment(inspection_id: int, new_owner: str, new_status: str,
                       reason: str, reassigned_by: str) -> dict:
    """Change owner and status and write a history row in ONE transaction.

    Returns: the updated inspection dict. Raises: NotFound.
    """
    raise NotImplementedError


def get_history(inspection_id: int) -> list[dict]:
    """Return the reassignment history rows of an inspection, oldest first."""
    raise NotImplementedError


def create_work_order(inspection_id: int, status: str, note: str) -> dict:
    """Insert a work order linked to an inspection.

    Returns: the work order dict. Raises: NotFound.
    """
    raise NotImplementedError


def save_session(session_id: str, state: dict) -> None:
    """Persist a chat session's dialogue state."""
    raise NotImplementedError


def load_session(session_id: str) -> dict:
    """Load a chat session's state; return an empty dict if none saved."""
    raise NotImplementedError
