"""Format tool outcomes into concise, status-aware chat replies."""

from app.contracts import ExecutionStatus, ToolResult


def format_tool_result(result: ToolResult) -> str:
    """Turn a ToolResult into user-facing text, including optional queue/history lines."""
    if result.status == ExecutionStatus.SUCCESS:
        reply = result.message
    elif result.status == ExecutionStatus.SIMULATED:
        reply = f"Simulation: {result.message}"
    elif result.status == ExecutionStatus.FAILED:
        reply = f"Could not do that: {result.message}"
    elif result.status == ExecutionStatus.PENDING_APPROVAL:
        reply = f"Waiting for approval: {result.message}"
    else:
        reply = result.message

    items = result.data.get("items")
    if isinstance(items, list):
        lines = []
        for item in items[:3]:
            owner = item.get("assigned_to") or "unassigned"
            reason = item.get("explanation", "")
            lines.append(
                f"{item.get('tree_id')}, {item.get('severity')}, "
                f"{item.get('location')}, owner {owner}, "
                f"score {item.get('priority_score')} ({reason})"
            )
        if lines:
            reply += "\n" + "\n".join(lines)

    history = result.data.get("history")
    if isinstance(history, list):
        lines = [
            f"{entry.get('previous_owner') or 'Unassigned'} to "
            f"{entry.get('new_owner')}: {entry.get('reason')}"
            for entry in history
        ]
        if lines:
            reply += "\n" + "\n".join(lines)

    return reply
