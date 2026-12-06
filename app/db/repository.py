"""SQLite persistence operations for inspections and related records."""
import json
import sqlite3
from contextlib import contextmanager
from typing import Optional

from app import config
from app.contracts import NotFound, RuleViolation
from app.db.schema import SCHEMA as SCHEMA_SQL


@contextmanager
def connect():
    """Open a configured SQLite connection and manage its transaction."""
    connection = sqlite3.connect(config.get_database_path())
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

def init_db() -> None:
    """Create tables, indexes and constraints if they do not exist.

    Returns: None. Raises: nothing.
    """
    with connect() as connection:
        connection.executescript(SCHEMA_SQL)


def create_inspection(tree_id: str, location: str, species: str, finding: str,
                      severity: str, exposure: str, assigned_to: Optional[str],
                      notes: str) -> dict:
    """Insert a new inspection.

    Args: tree_id, location, species, finding, severity, exposure,
    assigned_to (may be None), notes.
    Returns: the created inspection as a dict.
    Raises: RuleViolation if the tree already has an active inspection.
    """
    status = "ASSIGNED" if assigned_to is not None else "OPEN"
    try:
        with connect() as connection:
            cursor = connection.execute(
                """INSERT INTO inspections
                   (tree_id, location, species, finding, severity, exposure,
                    status, assigned_to, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (tree_id, location, species, finding, severity, exposure,
                 status, assigned_to, notes),
            )
            row = connection.execute(
                "SELECT * FROM inspections WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
            return dict(row)
    except sqlite3.IntegrityError as error:
        if "UNIQUE" in str(error).upper():
            raise RuleViolation(
                f"Tree {tree_id!r} already has an active inspection."
            ) from error
        raise


def get_inspection(inspection_id: int) -> dict:
    """Fetch one inspection by id.

    Returns: the inspection dict. Raises: NotFound if it does not exist.
    """
    with connect() as connection:
        row = connection.execute(
            "SELECT * FROM inspections WHERE id = ?", (inspection_id,)
        ).fetchone()
    if row is None:
        raise NotFound(f"Inspection {inspection_id} was not found.")
    return dict(row)


def get_active_inspection(tree_id: str) -> Optional[dict]:
    """Return the tree's active (not COMPLETED/CANCELLED) inspection or None."""
    with connect() as connection:
        row = connection.execute(
            """SELECT * FROM inspections
               WHERE tree_id = ? AND status NOT IN ('COMPLETED', 'CANCELLED')
               ORDER BY created_at DESC, id DESC LIMIT 1""",
            (tree_id,),
        ).fetchone()
    return dict(row) if row is not None else None


def get_latest_inspection(tree_id: str) -> Optional[dict]:
    """Return the tree's most recent inspection of any status, or None."""
    with connect() as connection:
        row = connection.execute(
            "SELECT * FROM inspections WHERE tree_id = ? "
            "ORDER BY created_at DESC, id DESC LIMIT 1",
            (tree_id,),
        ).fetchone()
    return dict(row) if row is not None else None


def list_inspections(status: Optional[str] = None) -> list[dict]:
    """List inspections, optionally filtered by status.

    Returns: list of inspection dicts. Raises: nothing.
    """
    with connect() as connection:
        if status is None:
            rows = connection.execute(
                "SELECT * FROM inspections ORDER BY created_at DESC, id DESC"
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM inspections WHERE status = ? "
                "ORDER BY created_at DESC, id DESC",
                (status,),
            ).fetchall()
    return [dict(row) for row in rows]


def update_status(inspection_id: int, status: str) -> dict:
    """Set an inspection's status.

    Returns: the updated inspection dict. Raises: NotFound.
    """
    with connect() as connection:
        cursor = connection.execute(
            """UPDATE inspections
               SET status = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (status, inspection_id),
        )
        if cursor.rowcount == 0:
            raise NotFound(f"Inspection {inspection_id} was not found.")
        row = connection.execute(
            "SELECT * FROM inspections WHERE id = ?", (inspection_id,)
        ).fetchone()
        return dict(row)


def apply_reassignment(inspection_id: int, new_owner: str, new_status: str,
                       reason: str, reassigned_by: str) -> dict:
    """Change owner and status and write a history row in ONE transaction.

    Returns: the updated inspection dict. Raises: NotFound.
    """
    with connect() as connection:
        current = connection.execute(
            "SELECT assigned_to FROM inspections WHERE id = ?",
            (inspection_id,),
        ).fetchone()
        if current is None:
            raise NotFound(f"Inspection {inspection_id} was not found.")

        connection.execute(
            """INSERT INTO reassignment_history
               (inspection_id, previous_owner, new_owner, reason, reassigned_by)
               VALUES (?, ?, ?, ?, ?)""",
            (inspection_id, current["assigned_to"], new_owner, reason,
             reassigned_by),
        )
        connection.execute(
            """UPDATE inspections
               SET assigned_to = ?, status = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (new_owner, new_status, inspection_id),
        )
        updated = connection.execute(
            "SELECT * FROM inspections WHERE id = ?", (inspection_id,)
        ).fetchone()
        return dict(updated)


def get_history(inspection_id: int) -> list[dict]:
    """Return the reassignment history rows of an inspection, newest first."""
    with connect() as connection:
        rows = connection.execute(
            """SELECT * FROM reassignment_history
               WHERE inspection_id = ? ORDER BY id DESC""",
            (inspection_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def create_work_order(inspection_id: int, status: str, note: str) -> dict:
    """Insert a work order linked to an inspection.

    Returns: the work order dict. Raises: NotFound.
    """
    with connect() as connection:
        inspection = connection.execute(
            "SELECT 1 FROM inspections WHERE id = ?", (inspection_id,)
        ).fetchone()
        if inspection is None:
            raise NotFound(f"Inspection {inspection_id} was not found.")
        cursor = connection.execute(
            """INSERT INTO work_orders (inspection_id, status, note)
               VALUES (?, ?, ?)""",
            (inspection_id, status, note),
        )
        row = connection.execute(
            "SELECT * FROM work_orders WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
        return dict(row)


def save_session(session_id: str, state: dict) -> None:
    """Persist a chat session's dialogue state."""
    state_json = json.dumps(state)
    with connect() as connection:
        connection.execute(
            """INSERT INTO conversation_sessions (id, state_json)
               VALUES (?, ?)
               ON CONFLICT(id) DO UPDATE SET
                   state_json = excluded.state_json,
                   updated_at = CURRENT_TIMESTAMP""",
            (session_id, state_json),
        )


def load_session(session_id: str) -> dict:
    """Load a chat session's state; return an empty dict if none saved."""
    with connect() as connection:
        row = connection.execute(
            "SELECT state_json FROM conversation_sessions WHERE id = ?",
            (session_id,),
        ).fetchone()
    return json.loads(row["state_json"]) if row is not None else {}
