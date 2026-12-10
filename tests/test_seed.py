"""Seed script (M1): demo states, aging, and safe re-runs."""

import importlib.util
from pathlib import Path

from app.db import repository

spec = importlib.util.spec_from_file_location(
    "seed", Path(__file__).resolve().parents[1] / "scripts" / "seed.py"
)
seed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seed)


def test_seed_builds_demo_states(db):
    """Seed twelve trees and verify completed, open and reassigned examples."""
    seed.main()
    assert len(repository.list_inspections()) == 12
    assert repository.get_latest_inspection("T-008")["status"] == "COMPLETED"
    assert repository.get_active_inspection("T-012")["assigned_to"] is None
    history = repository.get_history(repository.get_active_inspection("T-002")["id"])
    assert len(history) == 1 and history[0]["reason"] == "Priya on leave"


def test_seed_ages_some_trees(db):
    """Verify that seeded aging contributes the expected queue points."""
    seed.main()
    from app.services.priority import get_queue

    aged = {item["tree_id"]: item["explanation"] for item in get_queue(20)}
    assert "25 days open 10" in aged["T-011"]


def test_seed_twice_adds_nothing(db):
    """Verify rerunning the seed does not duplicate inspections."""
    seed.main()
    seed.main()
    assert len(repository.list_inspections()) == 12


def test_missing_inspection_returns_none(db):
    """Verify get_inspection follows the missing-record interface contract."""
    assert repository.get_inspection(9999) is None
