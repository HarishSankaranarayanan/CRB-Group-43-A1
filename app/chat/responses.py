"""Format tool outcomes into concise, status-aware chat replies."""

from app.contracts import ExecutionStatus, ToolResult


def format_tool_result(result: ToolResult) -> str:
    """Turn a ToolResult into user-facing text, including optional queue/history lines."""
    if result.status == ExecutionStatus.SUCCESS:
        reply = result.message
    elif result.status == ExecutionStatus.SIMULATED:
        # Prefix only if the tool's own message does not already say it.
        reply = result.message if "simulat" in result.message.lower() \
            else f"Simulation: {result.message}"
    elif result.status == ExecutionStatus.FAILED:
        reply = f"Could not do that: {result.message}"
    elif result.status == ExecutionStatus.PENDING_APPROVAL:
        reply = result.message if "approval" in result.message.lower() \
            else f"Waiting for approval: {result.message}"
    else:
        reply = result.message

    items = result.data.get("items")
    # Skip the listing when the tool message already lists the items.
    if isinstance(items, list) and items and items[0].get("tree_id") not in result.message:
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
    if isinstance(history, list) and history and history[0].get("reason") not in result.message:
        lines = [
            f"{entry.get('previous_owner') or 'Unassigned'} to "
            f"{entry.get('new_owner')}: {entry.get('reason')}"
            for entry in history
        ]
        if lines:
            reply += "\n" + "\n".join(lines)

    return reply
