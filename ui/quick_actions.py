"""Helpers for selecting tree IDs used by the Streamlit demo quick actions."""

import re
from collections.abc import Iterable


def next_demo_tree_id(active_tree_ids: Iterable[str], next_number: int = 14) -> str:
    """Return the next demo ID from max(14, next_number) up that is not active.

    Only ids that are actually in use are skipped, so an unrelated tree with a
    large number (for example T-08903 from the API walkthrough) does not make
    the button jump to T-8904. Finished trees are not active, so they can be
    logged again as a re-inspection.
    """
    active_numbers = {
        int(match.group(1))
        for tree_id in active_tree_ids
        if (match := re.fullmatch(r"T-(\d+)", tree_id, re.IGNORECASE))
    }
    candidate = max(14, next_number)
    while candidate in active_numbers:
        candidate += 1
    return f"T-{candidate:03d}"
