"""Populate the local SQLite database with deterministic synthetic inspections."""

import sys
from pathlib import Path

# Allow `python scripts/seed.py` to import the app package from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_database_path
from app.db import repository
from app.tools.registry import run_tool


SEED_INSPECTIONS = (
    ("T-001", "Aster Lane", "Neem", "Low branch over footpath", "CRITICAL", "HIGH", "Arun"),
    ("T-002", "Birch Road", "Rain Tree", "Cracked limb near road", "HIGH", "MEDIUM", "Priya"),
    ("T-003", "Cedar Street", "Gulmohar", "Leaning trunk", "MEDIUM", "LOW", "Ravi"),
    ("T-004", "Dahlia Avenue", "Peepal", "Dry branches in canopy", "LOW", "HIGH", "Arun"),
    ("T-005", "Elm Crescent", "Neem", "Split branch above sidewalk", "CRITICAL", "MEDIUM", "Priya"),
    ("T-006", "Foxglove Way", "Rain Tree", "Root exposure", "HIGH", "LOW", "Ravi"),
    ("T-007", "Ginkgo Terrace", "Gulmohar", "Broken secondary limb", "MEDIUM", "HIGH", "Arun"),
    ("T-008", "Hazel Square", "Peepal", "Minor deadwood", "LOW", "MEDIUM", "Priya"),
    ("T-009", "Iris Boulevard", "Neem", "Large hanging branch", "CRITICAL", "LOW", "Ravi"),
    ("T-010", "Juniper Walk", "Rain Tree", "Damaged trunk surface", "HIGH", "HIGH", "Arun"),
    ("T-011", "Kestrel Court", "Gulmohar", "Unbalanced canopy", "MEDIUM", "MEDIUM", "Priya"),
    ("T-012", "Linden Mews", "Peepal", "Small dead branch", "LOW", "LOW", None),
)

STATE_STEPS = (
    ("update_status", {"tree_id": "T-003", "status": "IN_PROGRESS"}),
    ("update_status", {"tree_id": "T-008", "status": "IN_PROGRESS"}),
    ("update_status", {"tree_id": "T-008", "status": "COMPLETED"}),
    ("reassign_inspection", {"tree_id": "T-002", "new_owner": "Ravi",
                              "reason": "Priya on leave", "reassigned_by": "seed"}),
    ("create_work_order", {"tree_id": "T-001"}),
)
DAYS_OLD = {"T-006": 6, "T-007": 12, "T-011": 25}  # shows aging points in the queue


def _age(tree_id: str, days: int) -> None:
    """Move created_at back so the queue shows aging points (seed data only)."""
    with repository.connect() as conn:
        conn.execute(
            "UPDATE inspections SET created_at = datetime('now', ?) WHERE tree_id = ?",
            (f"-{days} days", tree_id),
        )


def main(reset: bool = False) -> None:
    """Create the schema and the demo trees; repeat runs add nothing."""
    path = Path(get_database_path())
    if reset and path.exists():
        path.unlink()
    repository.init_db()
    if repository.get_latest_inspection("T-001") is not None:
        print("Seed data already present; nothing added. Use --reset to start fresh.")
        return

    for tree_id, location, species, finding, severity, exposure, owner in SEED_INSPECTIONS:
        repository.create_inspection(
            tree_id, location, species, finding, severity, exposure, owner,
            "Synthetic seed inspection for development only.",
        )
    for tree_id, days in DAYS_OLD.items():
        _age(tree_id, days)
    for tool, args in STATE_STEPS:
        result = run_tool(tool, args)
        print(f"{tool} {args['tree_id']}: {result.status.value}")
    print(f"Seed complete: {len(SEED_INSPECTIONS)} inspections.")


if __name__ == "__main__":
    main(reset="--reset" in sys.argv)
