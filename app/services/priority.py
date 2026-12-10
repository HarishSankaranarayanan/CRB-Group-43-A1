"""Priority scoring and the remediation queue (M2).

A score has three parts, each kept separate so it can be explained:
severity points + public-exposure points + aging points (capped).
"""
from datetime import datetime, timezone

from app.contracts import EXPOSURES, SEVERITIES, RuleViolation
from app.db import repository

# Points per level. The keys must match the tuples in app/contracts.py;
# the assert below fails at import time if someone changes one but not the other.
SEVERITY_POINTS = {"CRITICAL": 40, "HIGH": 30, "MEDIUM": 20, "LOW": 10}
EXPOSURE_POINTS = {"HIGH": 10, "MEDIUM": 5, "LOW": 0}
assert set(SEVERITY_POINTS) == set(SEVERITIES)
assert set(EXPOSURE_POINTS) == set(EXPOSURES)

DAYS_PER_AGING_POINT = 2   # 1 point for every 2 full days open
MAX_AGING_POINTS = 10      # aging can never add more than this

FINISHED_STATUSES = ("COMPLETED", "CANCELLED")
SQLITE_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"  # what CURRENT_TIMESTAMP stores (UTC)


def score_inspection(severity: str, exposure: str, days_open: int) -> tuple[int, str]:
    """Compute a priority score and a one-line explanation of it.

    Args:
        severity: one of SEVERITIES (CRITICAL, HIGH, MEDIUM, LOW).
        exposure: one of EXPOSURES (HIGH, MEDIUM, LOW).
        days_open: whole days the inspection has been open, 0 or more.
    Returns:
        (score, explanation), for example
        (53, "CRITICAL 40 + exposure HIGH 10 + 6 days open 3 = 53").
    Raises:
        RuleViolation for an unknown severity or exposure, or a negative
        or non-integer days_open. This function never touches the database.
    """
    if severity not in SEVERITY_POINTS:
        raise RuleViolation(
            f"Unknown severity {severity!r}. Allowed: {', '.join(SEVERITIES)}."
        )
    if exposure not in EXPOSURE_POINTS:
        raise RuleViolation(
            f"Unknown exposure {exposure!r}. Allowed: {', '.join(EXPOSURES)}."
        )
    # bool is a subclass of int in Python, so reject it explicitly.
    if isinstance(days_open, bool) or not isinstance(days_open, int):
        raise RuleViolation(f"days_open must be a whole number, got {days_open!r}.")
    if days_open < 0:
        raise RuleViolation(f"days_open cannot be negative, got {days_open}.")

    severity_points = SEVERITY_POINTS[severity]
    exposure_points = EXPOSURE_POINTS[exposure]
    aging_points = min(days_open // DAYS_PER_AGING_POINT, MAX_AGING_POINTS)
    score = severity_points + exposure_points + aging_points

    explanation = (
        f"{severity} {severity_points} + exposure {exposure} {exposure_points} "
        f"+ {days_open} days open {aging_points} = {score}"
    )
    return score, explanation


def _utcnow() -> datetime:
    """Current UTC time without tzinfo, to compare with SQLite timestamps.

    Kept as its own function so tests can monkeypatch a fixed 'now'.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _days_open(created_at: str, now: datetime) -> int:
    """Whole days between created_at (SQLite UTC text) and now; never negative."""
    created = datetime.strptime(created_at, SQLITE_TIME_FORMAT)
    return max((now - created).days, 0)


def get_queue(limit: int = 20) -> list[dict]:
    """Return active inspections ranked by priority, highest first.

    Active means status is not COMPLETED or CANCELLED. Each item is the
    inspection dict plus 'priority_score' and 'explanation'. Ties are broken
    by earlier created_at, then by lower id, so the order is always stable.

    Args:
        limit: maximum number of items to return.
    Returns:
        list of dicts, at most `limit` long.
    """
    now = _utcnow()
    items = []
    for inspection in repository.list_inspections():
        if inspection["status"] in FINISHED_STATUSES:
            continue
        days_open = _days_open(inspection["created_at"], now)
        score, explanation = score_inspection(
            inspection["severity"], inspection["exposure"], days_open)
        # Copy so we never change the dict the repository gave us.
        item = dict(inspection)
        item["priority_score"] = score
        item["explanation"] = explanation
        item["days_open"] = days_open
        items.append(item)

    # Negative score -> highest first; created_at text in this format sorts
    # the same as time order; id is the final tie-break.
    items.sort(key=lambda i: (-i["priority_score"], i["created_at"], i["id"]))
    for rank, item in enumerate(items, start=1):
        item["rank"] = rank   # 1 = fix first; same order the user sees
    return items[:limit]
