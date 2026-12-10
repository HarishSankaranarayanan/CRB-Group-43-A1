"""Helpers for selecting tree IDs used by the Streamlit demo quick actions."""

import re
from collections.abc import Iterable


def next_demo_tree_id(active_tree_ids: Iterable[str], next_number: int = 14) -> str:
    """Return an increasing demo ID, starting at T-014 and skipping active IDs."""
    active_numbers = {
        int(match.group(1))
        for tree_id in active_tree_ids
        if (match := re.fullmatch(r"T-(\d+)", tree_id, re.IGNORECASE))
    }
    candidate = max(14, next_number, max(active_numbers, default=13) + 1)
    return f"T-{candidate:03d}"
