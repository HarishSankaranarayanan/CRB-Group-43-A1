"""Populate the local SQLite database with deterministic synthetic inspections."""

import sys
from pathlib import Path

# Allow `python scripts/seed.py` to import the app package from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import repository


SEED_INSPECTIONS = (
    ("SEED-001", "Aster Lane", "Neem", "Low branch over footpath", "CRITICAL", "HIGH", "Arun"),
    ("SEED-002", "Birch Road", "Rain Tree", "Cracked limb near road", "HIGH", "MEDIUM", "Priya"),
    ("SEED-003", "Cedar Street", "Gulmohar", "Leaning trunk", "MEDIUM", "LOW", "Ravi"),
    ("SEED-004", "Dahlia Avenue", "Peepal", "Dry branches in canopy", "LOW", "HIGH", "Arun"),
    ("SEED-005", "Elm Crescent", "Neem", "Split branch above sidewalk", "CRITICAL", "MEDIUM", "Priya"),
    ("SEED-006", "Foxglove Way", "Rain Tree", "Root exposure", "HIGH", "LOW", "Ravi"),
    ("SEED-007", "Ginkgo Terrace", "Gulmohar", "Broken secondary limb", "MEDIUM", "HIGH", "Arun"),
    ("SEED-008", "Hazel Square", "Peepal", "Minor deadwood", "LOW", "MEDIUM", "Priya"),
    ("SEED-009", "Iris Boulevard", "Neem", "Large hanging branch", "CRITICAL", "LOW", "Ravi"),
    ("SEED-010", "Juniper Walk", "Rain Tree", "Damaged trunk surface", "HIGH", "HIGH", "Arun"),
    ("SEED-011", "Kestrel Court", "Gulmohar", "Unbalanced canopy", "MEDIUM", "MEDIUM", "Priya"),
    ("SEED-012", "Linden Mews", "Peepal", "Small dead branch", "LOW", "LOW", "Ravi"),
)


def main() -> None:
    """Create the schema and insert seed records that have no active duplicate."""
    repository.init_db()
    inserted = 0
    skipped = 0
    for tree_id, location, species, finding, severity, exposure, owner in SEED_INSPECTIONS:
        if repository.get_active_inspection(tree_id) is not None:
            skipped += 1
            continue
        repository.create_inspection(
            tree_id=tree_id,
            location=location,
            species=species,
            finding=finding,
            severity=severity,
            exposure=exposure,
            assigned_to=owner,
            notes="Synthetic seed inspection for development only.",
        )
        inserted += 1
    print(f"Seed complete: inserted {inserted}, skipped {skipped} active trees.")


if __name__ == "__main__":
    main()
