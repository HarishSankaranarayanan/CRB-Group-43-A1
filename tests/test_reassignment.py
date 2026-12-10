"""Tests for app.services.reassignment (M2): reassign and status rules."""
import pytest

from app.contracts import STATUSES, NotFound, RuleViolation
from app.db import repository
from app.services import reassignment
from app.services.reassignment import ALLOWED_MOVES


# ---------- fake repository ----------

class FakeRepo:
    """In-memory stand-in for the repository functions the service uses."""

    def __init__(self):
        self.rows = {}
        self.reassign_calls = []
        self.status_calls = []

    def add(self, id_, status="OPEN", assigned_to=None):
        self.rows[id_] = {"id": id_, "status": status, "assigned_to": assigned_to}

    def get_inspection(self, inspection_id):
        row = self.rows.get(inspection_id)
        return dict(row) if row else None  # the interface's None behaviour

    def apply_reassignment(self, inspection_id, new_owner, new_status, reason, by):
        self.reassign_calls.append((inspection_id, new_owner, new_status, reason, by))
        self.rows[inspection_id].update(assigned_to=new_owner, status=new_status)
        return dict(self.rows[inspection_id])

    def update_status(self, inspection_id, status):
        self.status_calls.append((inspection_id, status))
        self.rows[inspection_id]["status"] = status
        return dict(self.rows[inspection_id])


@pytest.fixture
def fake(monkeypatch):
    repo = FakeRepo()
    for name in ("get_inspection", "apply_reassignment", "update_status"):
        monkeypatch.setattr(repository, name, getattr(repo, name))
    return repo


# ---------- reassign ----------

def test_reassign_open_becomes_assigned(fake):
    fake.add(1, "OPEN")
    result = reassignment.reassign(1, "Priya", "storm duty", "chat user")
    assert result["status"] == "ASSIGNED"
    assert fake.reassign_calls == [(1, "Priya", "ASSIGNED", "storm duty", "chat user")]


def test_reassign_assigned_keeps_status(fake):
    fake.add(1, "ASSIGNED", "Arun")
    assert reassignment.reassign(1, "Priya", "storm duty", "x")["status"] == "ASSIGNED"


def test_reassign_in_progress_stays_in_progress(fake):
    fake.add(1, "IN_PROGRESS", "Arun")
    assert reassignment.reassign(1, "Priya", "storm duty", "x")["status"] == "IN_PROGRESS"


def test_reassign_missing_raises_not_found(fake):
    with pytest.raises(NotFound):
        reassignment.reassign(99, "Priya", "storm duty", "x")
    assert fake.reassign_calls == []


@pytest.mark.parametrize("status", ["COMPLETED", "CANCELLED"])
def test_reassign_finished_refused_and_names_status(fake, status):
    fake.add(1, status, "Arun")
    with pytest.raises(RuleViolation, match=status):
        reassignment.reassign(1, "Priya", "storm duty", "x")
    assert fake.reassign_calls == []


@pytest.mark.parametrize("reason", ["", "   ", "abcd", "  ab  ", None])
def test_reassign_short_reason_refused(fake, reason):
    fake.add(1, "ASSIGNED", "Arun")
    with pytest.raises(RuleViolation, match="reason"):
        reassignment.reassign(1, "Priya", reason, "x")
    assert fake.reassign_calls == []


@pytest.mark.parametrize("owner", ["Arun", "arun", "  ARUN "])
def test_reassign_same_owner_refused_ignoring_case(fake, owner):
    fake.add(1, "ASSIGNED", "Arun")
    with pytest.raises(RuleViolation, match="already assigned"):
        reassignment.reassign(1, owner, "storm duty", "x")
    assert fake.reassign_calls == []


def test_reassign_blank_owner_refused(fake):
    fake.add(1, "OPEN")
    with pytest.raises(RuleViolation):
        reassignment.reassign(1, "   ", "storm duty", "x")
    assert fake.reassign_calls == []


def test_reassign_strips_owner_and_reason(fake):
    fake.add(1, "OPEN")
    reassignment.reassign(1, "  Priya ", "  storm duty  ", "x")
    assert fake.reassign_calls[0][1] == "Priya"
    assert fake.reassign_calls[0][3] == "storm duty"


def test_reassign_check_order_status_before_reason(fake):
    # A COMPLETED inspection with a bad reason must report the status first.
    fake.add(1, "COMPLETED", "Arun")
    with pytest.raises(RuleViolation, match="COMPLETED"):
        reassignment.reassign(1, "Priya", "", "x")


# ---------- change_status ----------

ALLOWED = [(src, dst) for src, dsts in ALLOWED_MOVES.items() for dst in dsts]
REFUSED = [(src, dst) for src in STATUSES for dst in STATUSES
           if dst not in ALLOWED_MOVES[src]]


@pytest.mark.parametrize("src, dst", ALLOWED)
def test_change_status_allowed(fake, src, dst):
    fake.add(1, src)
    assert reassignment.change_status(1, dst)["status"] == dst
    assert fake.status_calls == [(1, dst)]


@pytest.mark.parametrize("src, dst", REFUSED)
def test_change_status_refused(fake, src, dst):
    fake.add(1, src)
    with pytest.raises(RuleViolation, match="Allowed next statuses"):
        reassignment.change_status(1, dst)
    assert fake.status_calls == []


def test_every_status_has_a_refused_move():
    assert {src for src, _ in REFUSED} == set(STATUSES)


def test_open_to_assigned_points_to_reassign(fake):
    fake.add(1, "OPEN")
    with pytest.raises(RuleViolation, match="reassign"):
        reassignment.change_status(1, "ASSIGNED")


def test_change_status_message_lists_allowed(fake):
    fake.add(1, "ASSIGNED")
    with pytest.raises(RuleViolation) as error:
        reassignment.change_status(1, "COMPLETED")
    assert "IN_PROGRESS, CANCELLED" in str(error.value)


def test_change_status_unknown_status(fake):
    fake.add(1, "ASSIGNED")
    with pytest.raises(RuleViolation, match="Unknown status"):
        reassignment.change_status(1, "DONE")
    assert fake.status_calls == []


def test_change_status_final_says_none(fake):
    fake.add(1, "COMPLETED")
    with pytest.raises(RuleViolation, match="final"):
        reassignment.change_status(1, "OPEN")


def test_change_status_missing_raises_not_found(fake):
    with pytest.raises(NotFound):
        reassignment.change_status(99, "CANCELLED")


# ---------- against the real repository (Phase 1 merged) ----------

def _new(tree_id="T-014", owner=None):
    return repository.create_inspection(
        tree_id, "Sector 7", None, "cracked branch", "CRITICAL", "HIGH", owner, "")


def test_real_reassign_writes_history(db):
    inspection = _new(owner="Arun")
    updated = reassignment.reassign(inspection["id"], "Priya", "storm duty", "supervisor")
    assert updated["assigned_to"] == "Priya"
    history = repository.get_history(inspection["id"])
    assert len(history) == 1
    assert history[0]["previous_owner"] == "Arun"
    assert history[0]["reason"] == "storm duty"


def test_real_open_to_assigned_via_reassign(db):
    inspection = _new()
    assert inspection["status"] == "OPEN"
    assert reassignment.reassign(inspection["id"], "Ravi", "first owner", "x")["status"] == "ASSIGNED"


def test_real_full_lifecycle_then_refused(db):
    inspection = _new(owner="Arun")
    reassignment.change_status(inspection["id"], "IN_PROGRESS")
    reassignment.change_status(inspection["id"], "COMPLETED")
    with pytest.raises(RuleViolation, match="COMPLETED"):
        reassignment.reassign(inspection["id"], "Priya", "storm duty", "x")
    assert repository.get_history(inspection["id"]) == []


def test_real_refused_rule_writes_nothing(db):
    inspection = _new(owner="Arun")
    with pytest.raises(RuleViolation):
        reassignment.reassign(inspection["id"], "arun", "storm duty", "x")
    assert repository.get_history(inspection["id"]) == []
    assert repository.get_inspection(inspection["id"])["assigned_to"] == "Arun"


def test_real_missing_id_raises_not_found(db):
    # Phase 1's get_inspection raises NotFound itself; the service passes it on.
    with pytest.raises(NotFound):
        reassignment.reassign(999, "Priya", "storm duty", "x")
    with pytest.raises(NotFound):
        reassignment.change_status(999, "CANCELLED")


def test_real_messages_name_the_tree_not_the_internal_id(db):
    inspection = _new(tree_id="T-077", owner="Arun")
    reassignment.change_status(inspection["id"], "IN_PROGRESS")
    reassignment.change_status(inspection["id"], "COMPLETED")
    with pytest.raises(RuleViolation, match="Tree T-077 is COMPLETED"):
        reassignment.reassign(inspection["id"], "Priya", "storm duty", "x")
