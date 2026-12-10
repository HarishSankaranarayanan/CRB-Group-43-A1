"""Tests for app.services.priority (M2): score rules and queue ordering."""
from datetime import datetime

import pytest

from app.contracts import RuleViolation
from app.db import repository
from app.services import priority

FIXED_NOW = datetime(2026, 12, 10, 12, 0, 0)


# ---------- score_inspection: pure function, no database ----------

@pytest.mark.parametrize("severity, points", [
    ("CRITICAL", 40), ("HIGH", 30), ("MEDIUM", 20), ("LOW", 10),
])
def test_every_severity(severity, points):
    score, _ = priority.score_inspection(severity, "LOW", 0)
    assert score == points


@pytest.mark.parametrize("exposure, points", [("HIGH", 10), ("MEDIUM", 5), ("LOW", 0)])
def test_every_exposure(exposure, points):
    score, _ = priority.score_inspection("LOW", exposure, 0)
    assert score == 10 + points


@pytest.mark.parametrize("days, aging", [
    (0, 0), (1, 0), (2, 1), (19, 9), (20, 10), (40, 10),  # 40 shows the cap
])
def test_aging_points_and_cap(days, aging):
    score, _ = priority.score_inspection("LOW", "LOW", days)
    assert score == 10 + aging


def test_explanation_text():
    score, explanation = priority.score_inspection("CRITICAL", "HIGH", 6)
    assert score == 53
    assert explanation == "CRITICAL 40 + exposure HIGH 10 + 6 days open 3 = 53"


@pytest.mark.parametrize("severity, exposure, days", [
    ("SEVERE", "LOW", 0),      # unknown severity
    ("critical", "LOW", 0),    # lower case is not accepted here
    ("HIGH", "EXTREME", 0),    # unknown exposure
    ("HIGH", "LOW", -1),       # negative days
    ("HIGH", "LOW", 2.5),      # not a whole number
    ("HIGH", "LOW", True),     # bool is not a day count
])
def test_invalid_input_raises(severity, exposure, days):
    with pytest.raises(RuleViolation):
        priority.score_inspection(severity, exposure, days)


# ---------- get_queue with a fake repository ----------

def _row(id_, severity="LOW", exposure="LOW", status="OPEN",
         created_at="2026-12-10 12:00:00", tree_id=None):
    return {
        "id": id_, "tree_id": tree_id or f"T-{id_:03d}", "location": "Sector 1",
        "species": None, "finding": "dead branch", "severity": severity,
        "exposure": exposure, "status": status, "assigned_to": None,
        "notes": None, "created_at": created_at, "updated_at": created_at,
    }


@pytest.fixture
def fake_rows(monkeypatch):
    """Replace list_inspections and _utcnow; return the list to fill."""
    rows = []
    monkeypatch.setattr(repository, "list_inspections", lambda status=None: list(rows))
    monkeypatch.setattr(priority, "_utcnow", lambda: FIXED_NOW)
    return rows


def test_queue_orders_by_score(fake_rows):
    fake_rows += [_row(1, "LOW"), _row(2, "CRITICAL"), _row(3, "MEDIUM")]
    assert [i["id"] for i in priority.get_queue()] == [2, 3, 1]


def test_queue_tie_break_created_at_then_id(fake_rows):
    # All three score 30 (HIGH, LOW exposure, 0 days).
    fake_rows += [
        _row(7, "HIGH", created_at="2026-12-10 11:00:00"),
        _row(5, "HIGH", created_at="2026-12-10 11:00:00"),
        _row(9, "HIGH", created_at="2026-12-10 10:00:00"),
    ]
    # 9 is oldest; 5 and 7 share a time, so lower id 5 wins.
    assert [i["id"] for i in priority.get_queue()] == [9, 5, 7]


def test_queue_excludes_finished(fake_rows):
    fake_rows += [
        _row(1, status="OPEN"), _row(2, status="ASSIGNED"),
        _row(3, status="IN_PROGRESS"), _row(4, status="COMPLETED"),
        _row(5, status="CANCELLED"),
    ]
    assert sorted(i["id"] for i in priority.get_queue()) == [1, 2, 3]


def test_queue_respects_limit(fake_rows):
    fake_rows += [_row(n) for n in range(1, 8)]
    assert len(priority.get_queue(limit=3)) == 3
    assert len(priority.get_queue()) == 7


def test_queue_aging_counts(fake_rows):
    # Same severity and exposure; the one open 10 days gains 5 aging points.
    fake_rows += [
        _row(1, "MEDIUM", created_at="2026-12-10 12:00:00"),
        _row(2, "MEDIUM", created_at="2026-11-30 12:00:00"),
    ]
    queue = priority.get_queue()
    assert queue[0]["id"] == 2
    assert queue[0]["priority_score"] == 25
    assert "10 days open 5" in queue[0]["explanation"]


def test_queue_adds_fields_without_changing_input(fake_rows):
    fake_rows.append(_row(1, "CRITICAL", "HIGH"))
    item = priority.get_queue()[0]
    assert item["priority_score"] == 50
    assert item["explanation"] == "CRITICAL 40 + exposure HIGH 10 + 0 days open 0 = 50"
    assert "priority_score" not in fake_rows[0]


def test_queue_empty(fake_rows):
    assert priority.get_queue() == []


# ---------- get_queue against the real repository (Phase 1 merged) ----------

def test_queue_real_repository(db):
    repository.create_inspection("T-001", "Sector 1", None, "lean", "LOW", "LOW", None, "")
    repository.create_inspection("T-002", "Sector 2", None, "crack", "CRITICAL", "HIGH", "Arun", "")
    done = repository.create_inspection("T-003", "Sector 3", None, "rot", "HIGH", "LOW", "Ravi", "")
    repository.update_status(done["id"], "COMPLETED")

    queue = priority.get_queue()
    assert [i["tree_id"] for i in queue] == ["T-002", "T-001"]
    assert queue[0]["priority_score"] == 50


def test_queue_items_have_rank_and_days_open(fake_rows):
    fake_rows += [
        _row(1, "LOW", created_at="2026-12-04 12:00:00"),      # 6 days before FIXED_NOW
        _row(2, "CRITICAL", created_at="2026-12-10 12:00:00"),
    ]
    queue = priority.get_queue()
    assert [(i["id"], i["rank"], i["days_open"]) for i in queue] == [(2, 1, 0), (1, 2, 6)]
