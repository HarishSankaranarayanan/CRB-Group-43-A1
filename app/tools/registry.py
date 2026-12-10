"""Tool layer (M4): the single entry point for the chat and the REST API.

Every caller goes through run_tool(name, args). It looks the tool up in TOOLS,
checks the required arguments, runs the tool and turns every outcome into a
ToolResult. It never raises, so the chat and the API never crash on bad input.

Wording rules (checked by tests):
  SUCCESS           may say the action is done
  SIMULATED         must say it is a simulation
  PENDING_APPROVAL  must say it is waiting for approval
  FAILED            must say nothing was changed
"""
import logging
from typing import Callable, Optional

from app.contracts import ExecutionStatus, NotFound, RuleViolation, ToolResult
from app.db import repository
from app.services import priority, reassignment

logger = logging.getLogger(__name__)

NOTHING_CHANGED = "Nothing was changed."
DEFAULT_EXPOSURE = "LOW"
DEFAULT_QUEUE_LIMIT = 3
DEFAULT_REASSIGNED_BY = "chat user"
RANK_SEARCH_LIMIT = 100  # how deep create_inspection looks for the new rank


# ---------------------------------------------------------------- helpers

def _failed(error: str, message: str, **extra) -> ToolResult:
    """Build a FAILED result whose message always ends with 'Nothing was changed.'"""
    data = {"error": error, **extra}
    return ToolResult(ExecutionStatus.FAILED, f"{message} {NOTHING_CHANGED}", data)


def _text(args: dict, key: str) -> Optional[str]:
    """Return args[key] as stripped text, or None if it is missing or blank."""
    value = args.get(key)
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def _upper(args: dict, key: str) -> Optional[str]:
    """Like _text, but upper-cased (tree ids, severities, statuses)."""
    value = _text(args, key)
    return value.upper() if value is not None else None


def _find_for_change(tree_id: str) -> dict:
    """Find the inspection a reassign or status change acts on.

    The active inspection comes first. If the tree has none, the latest one is
    used so that the service can explain *why* it cannot change (for example
    "it is COMPLETED") instead of a vague "not found". Raises NotFound when the
    tree has no inspection at all.
    """
    inspection = repository.get_active_inspection(tree_id)
    if inspection is None:
        inspection = repository.get_latest_inspection(tree_id)
    if inspection is None:
        raise NotFound(f"No inspection was found for tree {tree_id}.")
    return inspection


# ------------------------------------------------------------------ tools

def _create_inspection(args: dict) -> ToolResult:
    """Log a new inspection, score it and report its place in the queue."""
    tree_id = _upper(args, "tree_id")
    severity = _upper(args, "severity")
    exposure = _upper(args, "exposure") or DEFAULT_EXPOSURE

    # Score first: it validates severity and exposure before anything is saved.
    score, explanation = priority.score_inspection(severity, exposure, 0)

    inspection = repository.create_inspection(
        tree_id,
        _text(args, "location"),
        _text(args, "species"),
        _text(args, "finding"),
        severity,
        exposure,
        _text(args, "assigned_to"),
        _text(args, "notes"),
    )

    rank = None
    for position, item in enumerate(priority.get_queue(RANK_SEARCH_LIMIT), start=1):
        if item["id"] == inspection["id"]:
            rank = position
            score, explanation = item["priority_score"], item["explanation"]
            break

    owner = inspection.get("assigned_to")
    owner_text = f", assigned to {owner}" if owner else ", not assigned yet"
    rank_text = f" It is number {rank} in the queue." if rank else ""
    message = (
        f"Saved inspection for tree {tree_id} ({severity}, exposure {exposure}"
        f"{owner_text}). Priority score {score}: {explanation}.{rank_text}"
    )
    return ToolResult(
        ExecutionStatus.SUCCESS,
        message,
        {"inspection": inspection, "priority_score": score,
         "explanation": explanation, "rank": rank},
    )


def _get_queue(args: dict) -> ToolResult:
    """Return the highest-priority active inspections."""
    raw_limit = args.get("limit")
    if raw_limit is None or str(raw_limit).strip() == "":
        limit = DEFAULT_QUEUE_LIMIT
    else:
        try:
            limit = int(raw_limit)
        except (TypeError, ValueError):
            raise RuleViolation(f"limit must be a whole number, got {raw_limit!r}.")
        if limit < 1:
            raise RuleViolation(f"limit must be at least 1, got {limit}.")

    items = priority.get_queue(limit)
    if not items:
        message = "The queue is empty: there are no active inspections."
    else:
        lines = [
            f"{n}. {i['tree_id']} ({i['severity']}, score {i['priority_score']}, "
            f"{i['status']}, owner {i.get('assigned_to') or 'none'})"
            for n, i in enumerate(items, start=1)
        ]
        message = f"Top {len(items)} in the queue:\n" + "\n".join(lines)
    return ToolResult(ExecutionStatus.SUCCESS, message, {"items": items})


def _reassign_inspection(args: dict) -> ToolResult:
    """Give a tree's inspection to a new owner, with a reason."""
    tree_id = _upper(args, "tree_id")
    new_owner = _text(args, "new_owner")
    reason = _text(args, "reason")
    reassigned_by = _text(args, "reassigned_by") or DEFAULT_REASSIGNED_BY

    inspection = _find_for_change(tree_id)
    old_owner = inspection.get("assigned_to") or "nobody"
    updated = reassignment.reassign(inspection["id"], new_owner, reason, reassigned_by)

    message = (
        f"Reassigned tree {tree_id} from {old_owner} to {updated['assigned_to']}. "
        f"Reason: {reason}. Status is now {updated['status']}."
    )
    return ToolResult(ExecutionStatus.SUCCESS, message, {"inspection": updated})


def _update_status(args: dict) -> ToolResult:
    """Move a tree's inspection to a new status, if the rules allow it."""
    tree_id = _upper(args, "tree_id")
    new_status = _upper(args, "status").replace(" ", "_").replace("-", "_")

    inspection = _find_for_change(tree_id)
    old_status = inspection["status"]
    updated = reassignment.change_status(inspection["id"], new_status)

    message = f"Tree {tree_id} moved from {old_status} to {updated['status']}."
    return ToolResult(ExecutionStatus.SUCCESS, message, {"inspection": updated})


def _get_history(args: dict) -> ToolResult:
    """Show the reassignment history of a tree's latest inspection."""
    tree_id = _upper(args, "tree_id")
    inspection = repository.get_latest_inspection(tree_id)
    if inspection is None:
        raise NotFound(f"No inspection was found for tree {tree_id}.")

    history = repository.get_history(inspection["id"])  # newest first
    if not history:
        message = f"Tree {tree_id} has no reassignment history yet."
    else:
        lines = [
            f"- {h.get('created_at', '')}: {h.get('previous_owner') or 'nobody'} -> "
            f"{h.get('new_owner')} by {h.get('reassigned_by')}. Reason: {h.get('reason')}"
            for h in history
        ]
        word = "entry" if len(history) == 1 else "entries"
        message = f"Tree {tree_id} has {len(history)} history {word}:\n" + "\n".join(lines)
    return ToolResult(
        ExecutionStatus.SUCCESS, message,
        {"inspection": inspection, "history": history},
    )


def _create_work_order(args: dict) -> ToolResult:
    """Raise a work order. Never SUCCESS: it is either simulated or awaits approval."""
    tree_id = _upper(args, "tree_id")
    inspection = repository.get_active_inspection(tree_id)
    if inspection is None:
        raise NotFound(f"Tree {tree_id} has no active inspection to raise a work order for.")

    if inspection["severity"] == "CRITICAL":
        note = "CRITICAL finding: needs supervisor approval before dispatch."
        work_order = repository.create_work_order(
            inspection["id"], ExecutionStatus.PENDING_APPROVAL.value, note)
        message = (
            f"Work order for tree {tree_id} is waiting for supervisor approval "
            "because the finding is CRITICAL. No crew has been notified yet."
        )
        status = ExecutionStatus.PENDING_APPROVAL
    else:
        note = "Simulated work order: no real work-order system was contacted."
        work_order = repository.create_work_order(
            inspection["id"], ExecutionStatus.SIMULATED.value, note)
        message = (
            f"Simulation: a work order for tree {tree_id} was recorded, "
            "but no real work-order system was contacted."
        )
        status = ExecutionStatus.SIMULATED
    return ToolResult(status, message, {"work_order": work_order})


# --------------------------------------------------------------- registry

# name -> (function, required argument names)
def _get_overview(args: dict) -> ToolResult:
    """Answer "how many trees" questions: counts by severity and status, read only.

    Optional filters: severity (e.g. CRITICAL) and status (e.g. IN_PROGRESS).
    With a filter it lists the matching trees, highest priority first.
    """
    severity = _upper(args, "severity")
    status = _upper(args, "status")
    every = repository.list_inspections()
    active = priority.get_queue(10000)          # active only, scored and ranked
    finished = [i for i in every if i["status"] in ("COMPLETED", "CANCELLED")]

    if severity or status:
        pool = active + ([] if status not in ("COMPLETED", "CANCELLED") else finished)
        chosen = [i for i in pool
                  if (not severity or i["severity"] == severity)
                  and (not status or i["status"] == status)]
        label = " ".join(word for word in (severity, status) if word)
        if not chosen:
            message = f"There are no {label} inspections right now."
        else:
            lines = [
                f"- {i['tree_id']} at {i['location']}: {i['severity']}, {i['status']}, "
                f"owner {i.get('assigned_to') or 'none'}"
                + (f", score {i['priority_score']}" if "priority_score" in i else "")
                for i in chosen
            ]
            message = (f"There {'is' if len(chosen) == 1 else 'are'} {len(chosen)} {label} "
                       f"inspection{'' if len(chosen) == 1 else 's'}:\n" + "\n".join(lines))
        return ToolResult(ExecutionStatus.SUCCESS, message,
                          {"inspections": chosen, "count": len(chosen)})

    def counts(key, values):
        return ", ".join(f"{v} {sum(i[key] == v for i in active)}" for v in values
                         if any(i[key] == v for i in active))

    if not active:
        message = (f"There are no active inspections. {len(finished)} finished "
                   f"inspection{'' if len(finished) == 1 else 's'} on record.")
    else:
        top = active[0]
        unassigned = sum(not i.get("assigned_to") for i in active)
        message = (
            f"There are {len(active)} active tree inspections "
            f"({len(finished)} more finished).\n"
            f"By severity: {counts('severity', ('CRITICAL', 'HIGH', 'MEDIUM', 'LOW'))}.\n"
            f"By status: {counts('status', ('OPEN', 'ASSIGNED', 'IN_PROGRESS'))}. "
            f"Without an owner: {unassigned}.\n"
            f"Fix first: {top['tree_id']} at {top['location']} (score {top['priority_score']})."
        )
    return ToolResult(ExecutionStatus.SUCCESS, message,
                      {"active": len(active), "finished": len(finished)})


def _get_tree(args: dict) -> ToolResult:
    """Everything about one tree's latest inspection: details, score, rank, history count."""
    tree_id = _upper(args, "tree_id")
    inspection = repository.get_latest_inspection(tree_id)
    if inspection is None:
        raise NotFound(f"No inspection was found for tree {tree_id}.")
    history = repository.get_history(inspection["id"])
    ranked = next((i for i in priority.get_queue(10000) if i["id"] == inspection["id"]), None)

    message = (
        f"Tree {tree_id} at {inspection['location']}: {inspection['severity']} "
        f"{inspection['finding']}, public exposure {inspection['exposure']}.\n"
        f"Status {inspection['status']}, owner {inspection.get('assigned_to') or 'none'}."
    )
    if ranked:
        message += (f"\nPriority score {ranked['priority_score']} ({ranked['explanation']}), "
                    f"number {ranked['rank']} in the queue.")
    else:
        message += "\nIt is finished, so it is not in the queue."
    message += (f"\nReassigned {len(history)} time{'' if len(history) == 1 else 's'}."
                if history else "\nNever reassigned.")
    return ToolResult(ExecutionStatus.SUCCESS, message,
                      {"inspection": inspection, "rank": ranked and ranked["rank"],
                       "reassignments": len(history)})


TOOLS: dict[str, tuple[Callable[[dict], ToolResult], tuple[str, ...]]] = {
    "create_inspection": (_create_inspection, ("tree_id", "location", "finding", "severity")),
    "get_queue": (_get_queue, ()),
    "reassign_inspection": (_reassign_inspection, ("tree_id", "new_owner", "reason")),
    "update_status": (_update_status, ("tree_id", "status")),
    "get_history": (_get_history, ("tree_id",)),
    "create_work_order": (_create_work_order, ("tree_id",)),
    "get_overview": (_get_overview, ()),
    "get_tree": (_get_tree, ("tree_id",)),
}


def run_tool(name: str, args: dict) -> ToolResult:
    """Run a named tool and always return a ToolResult.

    Args: name (tool name), args (tool arguments; None counts as {}).
    Returns: ToolResult. Never raises; errors become FAILED results with
    data["error"] set to unknown_tool, missing_args, not_found,
    rule_violation or internal.
    """
    try:
        entry = TOOLS.get(name)
        if entry is None:
            return _failed("unknown_tool", f"There is no tool called {name!r}.")
        func, required = entry

        if args is None:
            args = {}
        if not isinstance(args, dict):
            return _failed("missing_args", "The tool arguments must be a dictionary.",
                           missing=list(required))
        missing = [key for key in required if _text(args, key) is None]
        if missing:
            return _failed("missing_args",
                           f"Missing required detail(s): {', '.join(missing)}.",
                           missing=missing)

        return func(args)
    except NotFound as exc:
        return _failed("not_found", str(exc))
    except RuleViolation as exc:
        return _failed("rule_violation", str(exc))
    except Exception:  # noqa: BLE001 - the whole point is that nothing escapes
        logger.exception("Tool %r failed with an unexpected error", name)
        return _failed("internal", "Something went wrong on our side.")
