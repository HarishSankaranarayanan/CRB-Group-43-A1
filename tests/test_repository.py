"""Behavioral tests for the SQLite repository functions."""

import sqlite3

import pytest

from app.contracts import NotFound, RuleViolation
from app.db import repository


def test_create_inspection_without_owner(db):
    """An inspection without an owner starts OPEN and returns a dict."""
    record = repository.create_inspection(
        "T-OPEN", "Aster Lane", "Neem", "Low branch", "LOW", "LOW", None,
        "No owner yet",
    )

    assert type(record) is dict
    assert record["status"] == "OPEN"
    assert record["assigned_to"] is None


def test_create_inspection_with_owner(db):
    """An inspection with an owner starts ASSIGNED."""
    record = repository.create_inspection(
        "T-ASSIGNED", "Birch Road", "Oak", "Cracked limb", "HIGH", "HIGH",
        "Arun", None,
    )

    assert record["status"] == "ASSIGNED"
    assert record["assigned_to"] == "Arun"


def test_second_active_inspection_for_tree_is_refused(db):
    """The partial unique index prevents concurrent active duplicates."""
    repository.create_inspection(
        "T-DUP", "Cedar Street", "Neem", "Dead branch", "MEDIUM", "LOW",
        None, None,
    )

    with pytest.raises(RuleViolation, match="active inspection"):
        repository.create_inspection(
            "T-DUP", "Cedar Street", "Neem", "Another finding", "LOW", "LOW",
            None, None,
        )


def test_new_inspection_allowed_after_previous_is_completed(db):
    """A completed inspection no longer blocks a new active one."""
    first = repository.create_inspection(
        "T-DONE", "Dahlia Avenue", "Neem", "Old finding", "LOW", "LOW",
        None, None,
    )
    repository.update_status(first["id"], "COMPLETED")

    second = repository.create_inspection(
        "T-DONE", "Dahlia Avenue", "Neem", "New finding", "HIGH", "MEDIUM",
        None, None,
    )

    assert second["id"] != first["id"]
    assert second["status"] == "OPEN"


def test_active_ignores_finished_but_latest_returns_finished(db):
    """Active lookup filters finished records while latest lookup does not."""
    finished = repository.create_inspection(
        "T-FINISHED", "Elm Crescent", "Rain Tree", "Old finding", "MEDIUM",
        "MEDIUM", None, None,
    )
    repository.update_status(finished["id"], "COMPLETED")

    assert repository.get_active_inspection("T-FINISHED") is None
    assert repository.get_latest_inspection("T-FINISHED")["id"] == finished["id"]


def test_update_status_missing_id_raises_not_found(db):
    """Updating a missing inspection reports the repository NotFound error."""
    with pytest.raises(NotFound):
        repository.update_status(9999, "COMPLETED")


def test_apply_reassignment_updates_owner_and_history_atomically(db):
    """Reassignment saves history and inspection together, or rolls both back."""
    record = repository.create_inspection(
        "T-REASSIGN", "Foxglove Way", "Neem", "Leaning trunk", "HIGH", "HIGH",
        "Arun", None,
    )
    updated = repository.apply_reassignment(
        record["id"], "Priya", "IN_PROGRESS", "Closer follow-up", "Coordinator",
    )

    history = repository.get_history(record["id"])
    assert updated["assigned_to"] == "Priya"
    assert updated["status"] == "IN_PROGRESS"
    assert history[0]["previous_owner"] == "Arun"
    assert history[0]["new_owner"] == "Priya"

    with pytest.raises(sqlite3.IntegrityError):
        repository.apply_reassignment(
            record["id"], "Ravi", "NOT_A_STATUS", "Invalid update", "Coordinator",
        )
    assert repository.get_inspection(record["id"])["assigned_to"] == "Priya"
    assert len(repository.get_history(record["id"])) == 1


def test_missing_reassignment_raises_not_found_without_history(db):
    """A missing inspection cannot produce an orphan history row."""
    with pytest.raises(NotFound):
        repository.apply_reassignment(
            9999, "Priya", "ASSIGNED", "No inspection", "Coordinator",
        )

    with repository.connect() as connection:
        count = connection.execute(
            "SELECT COUNT(*) FROM reassignment_history WHERE inspection_id = ?",
            (9999,),
        ).fetchone()[0]
    assert count == 0


def test_get_history_returns_newest_first(db):
    """History ordering follows descending insertion ID."""
    record = repository.create_inspection(
        "T-HISTORY", "Ginkgo Terrace", "Neem", "Canopy issue", "MEDIUM",
        "LOW", "Arun", None,
    )
    repository.apply_reassignment(
        record["id"], "Priya", "ASSIGNED", "First change", "Coordinator",
    )
    repository.apply_reassignment(
        record["id"], "Ravi", "ASSIGNED", "Second change", "Coordinator",
    )

    assert [row["reason"] for row in repository.get_history(record["id"])] == [
        "Second change", "First change",
    ]


def test_session_round_trip_and_unknown_session(db):
    """Saved dialogue state round-trips through JSON; unknown IDs return {}."""
    state = {"location": "Hazel Square", "turn": 3}
    repository.save_session("session-test", state)

    assert repository.load_session("session-test") == state
    assert repository.load_session("missing-session") == {}


def test_invalid_severity_is_rejected_by_database(db):
    """The schema CHECK constraint rejects unsupported severity values."""
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        repository.create_inspection(
            "T-BAD-SEVERITY", "Iris Boulevard", "Neem", "Synthetic finding",
            "URGENT", "LOW", None, None,
        )
