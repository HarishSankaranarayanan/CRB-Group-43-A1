"""Unit tests for the tool layer, using fakes for the repository and services.

These tests do not touch SQLite: every repository and service function that
registry.py calls is replaced with a small in-memory fake, so the dispatcher,
error mapping and wording rules are tested on their own.
"""
import pytest

from app.contracts import ExecutionStatus, NotFound, RuleViolation
from app.tools import registry
from app.tools.registry import TOOLS, run_tool

FINAL = ("COMPLETED", "CANCELLED")


class FakeBackend:
    """In-memory stand-in for repository + priority + reassignment."""

    def __init__(self):
        self.inspections = {}
        self.history = {}
        self.work_orders = []
        self.next_id = 1

    # -- repository fakes
    def create_inspection(self, tree_id, location, species, finding,
                          severity, exposure, assigned_to, notes):
        if self.get_active_inspection(tree_id):
            raise RuleViolation(f"Tree {tree_id!r} already has an active inspection.")
        row = {
            "id": self.next_id, "tree_id": tree_id, "location": location,
            "species": species, "finding": finding, "severity": severity,
            "exposure": exposure, "status": "ASSIGNED" if assigned_to else "OPEN",
            "assigned_to": assigned_to, "notes": notes,
            "created_at": f"2026-12-01 00:00:{self.next_id:02d}",
            "updated_at": "2026-12-01 00:00:00",
        }
        self.inspections[row["id"]] = row
        self.history[row["id"]] = []
        self.next_id += 1
        return dict(row)

    def get_active_inspection(self, tree_id):
        for row in self.inspections.values():
            if row["tree_id"] == tree_id and row["status"] not in FINAL:
                return dict(row)
        return None

    def get_latest_inspection(self, tree_id):
        rows = [r for r in self.inspections.values() if r["tree_id"] == tree_id]
        return dict(max(rows, key=lambda r: r["id"])) if rows else None

    def get_history(self, inspection_id):
        return list(reversed(self.history[inspection_id]))

    def create_work_order(self, inspection_id, status, note):
        order = {"id": len(self.work_orders) + 1, "inspection_id": inspection_id,
                 "status": status, "note": note}
        self.work_orders.append(order)
        return dict(order)

    # -- service fakes
    def score_inspection(self, severity, exposure, days_open):
        points = {"CRITICAL": 40, "HIGH": 30, "MEDIUM": 20, "LOW": 10}
        exp = {"HIGH": 10, "MEDIUM": 5, "LOW": 0}
        if severity not in points:
            raise RuleViolation(f"Unknown severity {severity!r}.")
        if exposure not in exp:
            raise RuleViolation(f"Unknown exposure {exposure!r}.")
        score = points[severity] + exp[exposure]
        return score, f"{severity} {points[severity]} + exposure {exposure} {exp[exposure]} = {score}"

    def get_queue(self, limit=20):
        items = []
        for row in self.inspections.values():
            if row["status"] in FINAL:
                continue
            score, explanation = self.score_inspection(row["severity"], row["exposure"], 0)
            items.append({**row, "priority_score": score, "explanation": explanation})
        items.sort(key=lambda i: (-i["priority_score"], i["created_at"], i["id"]))
        return items[:limit]

    def reassign(self, inspection_id, new_owner, reason, reassigned_by):
        row = self.inspections[inspection_id]
        if row["status"] in FINAL:
            raise RuleViolation(f"Inspection {inspection_id} is {row['status']}; cannot reassign.")
        if len(reason.strip()) < 5:
            raise RuleViolation("A reason of at least 5 characters is required to reassign.")
        if (row["assigned_to"] or "").casefold() == new_owner.casefold():
            raise RuleViolation(f"Inspection {inspection_id} is already assigned to {new_owner}.")
        self.history[inspection_id].append({
            "inspection_id": inspection_id, "previous_owner": row["assigned_to"],
            "new_owner": new_owner, "reason": reason, "reassigned_by": reassigned_by,
            "created_at": "2026-12-02 10:00:00"})
        row["assigned_to"] = new_owner
        if row["status"] == "OPEN":
            row["status"] = "ASSIGNED"
        return dict(row)

    def change_status(self, inspection_id, new_status):
        allowed = {"OPEN": ("CANCELLED",), "ASSIGNED": ("IN_PROGRESS", "CANCELLED"),
                   "IN_PROGRESS": ("COMPLETED", "CANCELLED")}
        row = self.inspections[inspection_id]
        if new_status not in allowed.get(row["status"], ()):
            raise RuleViolation(f"Cannot move from {row['status']} to {new_status}.")
        row["status"] = new_status
        return dict(row)


@pytest.fixture
def fake(monkeypatch):
    """Replace every function registry.py uses with the in-memory fake."""
    backend = FakeBackend()
    for name in ("create_inspection", "get_active_inspection",
                 "get_latest_inspection", "get_history", "create_work_order"):
        monkeypatch.setattr(registry.repository, name, getattr(backend, name))
    monkeypatch.setattr(registry.priority, "score_inspection", backend.score_inspection)
    monkeypatch.setattr(registry.priority, "get_queue", backend.get_queue)
    monkeypatch.setattr(registry.reassignment, "reassign", backend.reassign)
    monkeypatch.setattr(registry.reassignment, "change_status", backend.change_status)
    return backend


def log(tree_id="T-1", severity="HIGH", **extra):
    """Shortcut: create an inspection through the tool and return the result."""
    args = {"tree_id": tree_id, "location": "MG Road", "finding": "Cracked limb",
            "severity": severity, **extra}
    return run_tool("create_inspection", args)


# ------------------------------------------------------ 3.1 dispatcher

def test_unknown_tool_fails_without_raising(fake):
    result = run_tool("delete_everything", {})
    assert result.status == ExecutionStatus.FAILED
    assert result.data["error"] == "unknown_tool"
    assert "nothing was changed" in result.message.lower()


@pytest.mark.parametrize("args", [None, {}])
def test_missing_args_lists_every_missing_name(fake, args):
    result = run_tool("create_inspection", args)
    assert result.data == {"error": "missing_args",
                           "missing": ["tree_id", "location", "finding", "severity"]}
    assert "tree_id" in result.message and "nothing was changed" in result.message.lower()


def test_blank_values_count_as_missing(fake):
    result = run_tool("reassign_inspection", {"tree_id": "T-1", "new_owner": "  ", "reason": "x"})
    assert result.data["missing"] == ["new_owner"]


def test_non_dict_args_fail_cleanly(fake):
    result = run_tool("get_history", "T-1")
    assert result.status == ExecutionStatus.FAILED
    assert result.data["error"] == "missing_args"


def test_unexpected_exception_becomes_internal_and_is_logged(fake, monkeypatch, caplog):
    def boom(*_):
        raise ZeroDivisionError("secret stack detail")
    monkeypatch.setattr(registry.priority, "get_queue", boom)
    result = run_tool("get_queue", {})
    assert result.status == ExecutionStatus.FAILED
    assert result.data == {"error": "internal"}
    assert "secret" not in result.message          # real error hidden from the user
    assert "secret stack detail" in caplog.text    # but logged for developers


def test_tools_table_has_the_six_interface_tools_plus_two_lookups():
    assert set(TOOLS) == {"create_inspection", "get_queue", "reassign_inspection",
                          "update_status", "get_history", "create_work_order",
                          "get_overview", "get_tree"}


# ------------------------------------------------------ 3.1 create / queue

def test_create_inspection_success(fake):
    result = log(tree_id="t-7", severity="critical", exposure="high", assigned_to="Arun")
    assert result.status == ExecutionStatus.SUCCESS
    inspection = result.data["inspection"]
    assert inspection["tree_id"] == "T-7" and inspection["severity"] == "CRITICAL"
    assert result.data["priority_score"] == 50
    assert result.data["rank"] == 1
    assert "CRITICAL 40" in result.data["explanation"]
    assert "T-7" in result.message and "Arun" in result.message


def test_create_inspection_defaults_exposure_to_low(fake):
    result = log()
    assert result.data["inspection"]["exposure"] == "LOW"
    assert result.data["inspection"]["status"] == "OPEN"


def test_create_inspection_rank_reflects_queue(fake):
    log(tree_id="T-1", severity="CRITICAL")
    result = log(tree_id="T-2", severity="LOW")
    assert result.data["rank"] == 2


def test_create_inspection_bad_severity_saves_nothing(fake):
    result = log(severity="very bad")
    assert result.data["error"] == "rule_violation"
    assert fake.inspections == {}


def test_create_inspection_duplicate_active_is_rule_violation(fake):
    log(tree_id="T-1")
    result = log(tree_id="T-1")
    assert result.data["error"] == "rule_violation"
    assert "already has an active inspection" in result.message


def test_get_queue_default_limit_is_three(fake):
    for n, sev in enumerate(["LOW", "CRITICAL", "MEDIUM", "HIGH"]):
        log(tree_id=f"T-{n}", severity=sev)
    result = run_tool("get_queue", {})
    assert result.status == ExecutionStatus.SUCCESS
    assert [i["severity"] for i in result.data["items"]] == ["CRITICAL", "HIGH", "MEDIUM"]


def test_get_queue_limit_and_empty(fake):
    assert "empty" in run_tool("get_queue", {"limit": 5}).message.lower()
    log()
    assert len(run_tool("get_queue", {"limit": "1"}).data["items"]) == 1


@pytest.mark.parametrize("bad", ["abc", 0, -2])
def test_get_queue_bad_limit_is_rule_violation(fake, bad):
    assert run_tool("get_queue", {"limit": bad}).data["error"] == "rule_violation"


# ------------------------------------------------------ 3.2 reassign / status / history

def test_reassign_success_message_has_old_new_and_reason(fake):
    log(tree_id="T-1", assigned_to="Arun")
    result = run_tool("reassign_inspection",
                      {"tree_id": "t-1", "new_owner": "Priya", "reason": "Arun on leave"})
    assert result.status == ExecutionStatus.SUCCESS
    assert result.data["inspection"]["assigned_to"] == "Priya"
    for word in ("Arun", "Priya", "Arun on leave"):
        assert word in result.message
    assert fake.history[1][0]["reassigned_by"] == "chat user"


def test_reassign_open_becomes_assigned(fake):
    log(tree_id="T-1")
    result = run_tool("reassign_inspection",
                      {"tree_id": "T-1", "new_owner": "Priya", "reason": "first owner"})
    assert result.data["inspection"]["status"] == "ASSIGNED"
    assert "nobody" in result.message


def test_reassign_rule_violation_message_is_passed_through(fake):
    log(tree_id="T-1", assigned_to="Arun")
    result = run_tool("reassign_inspection",
                      {"tree_id": "T-1", "new_owner": "Priya", "reason": "no"})
    assert result.data["error"] == "rule_violation"
    assert "at least 5 characters" in result.message
    assert "nothing was changed" in result.message.lower()


def test_reassign_unknown_tree_is_not_found_naming_the_tree(fake):
    result = run_tool("reassign_inspection",
                      {"tree_id": "T-404", "new_owner": "Priya", "reason": "some reason"})
    assert result.data["error"] == "not_found"
    assert "T-404" in result.message


def test_reassign_completed_tree_is_rule_violation_not_not_found(fake):
    log(tree_id="T-1", assigned_to="Arun")
    fake.inspections[1]["status"] = "COMPLETED"
    result = run_tool("reassign_inspection",
                      {"tree_id": "T-1", "new_owner": "Priya", "reason": "late change"})
    assert result.data["error"] == "rule_violation"
    assert "COMPLETED" in result.message


def test_update_status_success_and_normalises_text(fake):
    log(tree_id="T-1", assigned_to="Arun")
    result = run_tool("update_status", {"tree_id": "T-1", "status": "in progress"})
    assert result.status == ExecutionStatus.SUCCESS
    assert result.data["inspection"]["status"] == "IN_PROGRESS"
    assert "ASSIGNED" in result.message and "IN_PROGRESS" in result.message


def test_update_status_disallowed_move(fake):
    log(tree_id="T-1")
    result = run_tool("update_status", {"tree_id": "T-1", "status": "COMPLETED"})
    assert result.data["error"] == "rule_violation"
    assert "Cannot move from OPEN to COMPLETED" in result.message


def test_update_status_not_found_and_missing(fake):
    assert run_tool("update_status", {"tree_id": "T-9", "status": "CANCELLED"}).data["error"] == "not_found"
    assert run_tool("update_status", {"tree_id": "T-9"}).data["missing"] == ["status"]


def test_get_history_newest_first_with_count(fake):
    log(tree_id="T-1", assigned_to="Arun")
    run_tool("reassign_inspection", {"tree_id": "T-1", "new_owner": "Priya", "reason": "first move"})
    run_tool("reassign_inspection", {"tree_id": "T-1", "new_owner": "Ravi", "reason": "second move"})
    result = run_tool("get_history", {"tree_id": "T-1"})
    assert result.status == ExecutionStatus.SUCCESS
    assert [h["new_owner"] for h in result.data["history"]] == ["Ravi", "Priya"]
    assert "2 history entries" in result.message


def test_get_history_uses_latest_even_when_completed(fake):
    log(tree_id="T-1")
    fake.inspections[1]["status"] = "COMPLETED"
    result = run_tool("get_history", {"tree_id": "T-1"})
    assert result.status == ExecutionStatus.SUCCESS
    assert "no reassignment history" in result.message


def test_get_history_not_found_and_missing(fake):
    assert run_tool("get_history", {"tree_id": "T-404"}).data["error"] == "not_found"
    assert run_tool("get_history", {}).data["missing"] == ["tree_id"]


# ------------------------------------------------------ 3.3 work orders

def test_work_order_critical_is_pending_approval(fake):
    log(tree_id="T-1", severity="CRITICAL")
    result = run_tool("create_work_order", {"tree_id": "T-1"})
    assert result.status == ExecutionStatus.PENDING_APPROVAL
    assert "approval" in result.message.lower()
    assert result.data["work_order"]["status"] == fake.work_orders[0]["status"] == "PENDING_APPROVAL"


@pytest.mark.parametrize("severity", ["HIGH", "MEDIUM", "LOW"])
def test_work_order_non_critical_is_simulated(fake, severity):
    log(tree_id="T-1", severity=severity)
    result = run_tool("create_work_order", {"tree_id": "T-1"})
    assert result.status == ExecutionStatus.SIMULATED
    assert "simulation" in result.message.lower()
    assert result.data["work_order"]["status"] == fake.work_orders[0]["status"] == "SIMULATED"


def test_work_order_unknown_or_finished_tree_fails(fake):
    assert run_tool("create_work_order", {"tree_id": "T-404"}).data["error"] == "not_found"
    log(tree_id="T-1")
    fake.inspections[1]["status"] = "CANCELLED"
    assert run_tool("create_work_order", {"tree_id": "T-1"}).data["error"] == "not_found"
    assert fake.work_orders == []


def test_work_order_never_returns_success(fake):
    for n, sev in enumerate(["CRITICAL", "HIGH", "MEDIUM", "LOW"]):
        log(tree_id=f"T-{n}", severity=sev)
        assert run_tool("create_work_order", {"tree_id": f"T-{n}"}).status != ExecutionStatus.SUCCESS


# ------------------------------------------------------ 3.4 wording rules

def _setup_critical(fake):
    log(tree_id="T-C", severity="CRITICAL", assigned_to="Arun")


def _setup_low(fake):
    log(tree_id="T-L", severity="LOW", assigned_to="Arun")


WORDING_CASES = [
    # (tool, args, setup) -- valid and invalid calls for every tool
    ("create_inspection", {"tree_id": "T-N", "location": "Park", "finding": "Lean", "severity": "HIGH"}, None),
    ("create_inspection", {"tree_id": "T-N", "location": "Park", "finding": "Lean", "severity": "awful"}, None),
    ("create_inspection", {"tree_id": "T-N"}, None),
    ("get_queue", {}, _setup_low),
    ("get_queue", {}, None),
    ("get_queue", {"limit": "many"}, None),
    ("reassign_inspection", {"tree_id": "T-C", "new_owner": "Priya", "reason": "Arun on leave"}, _setup_critical),
    ("reassign_inspection", {"tree_id": "T-C", "new_owner": "arun", "reason": "same person"}, _setup_critical),
    ("reassign_inspection", {"tree_id": "T-X", "new_owner": "Priya", "reason": "Arun on leave"}, None),
    ("update_status", {"tree_id": "T-C", "status": "IN_PROGRESS"}, _setup_critical),
    ("update_status", {"tree_id": "T-C", "status": "DONE"}, _setup_critical),
    ("update_status", {"tree_id": "T-X", "status": "CANCELLED"}, None),
    ("get_history", {"tree_id": "T-C"}, _setup_critical),
    ("get_history", {"tree_id": "T-X"}, None),
    ("create_work_order", {"tree_id": "T-C"}, _setup_critical),
    ("create_work_order", {"tree_id": "T-L"}, _setup_low),
    ("create_work_order", {"tree_id": "T-X"}, None),
    ("no_such_tool", {}, None),
]


@pytest.mark.parametrize("tool,args,setup", WORDING_CASES)
def test_wording_rules(fake, tool, args, setup):
    if setup:
        setup(fake)
    result = run_tool(tool, args)
    text = result.message.lower()
    if result.status == ExecutionStatus.FAILED:
        assert "nothing was changed" in text
    elif result.status == ExecutionStatus.SIMULATED:
        assert "simulation" in text
    elif result.status == ExecutionStatus.PENDING_APPROVAL:
        assert "approval" in text
    else:
        assert result.status == ExecutionStatus.SUCCESS and result.message.strip()
    # A non-SUCCESS result must never claim the action was done.
    if result.status != ExecutionStatus.SUCCESS:
        assert "successfully" not in text
