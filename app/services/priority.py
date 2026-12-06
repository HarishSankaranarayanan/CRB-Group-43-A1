"""Priority scoring (M2). Stubs for Phase 2."""


def score_inspection(severity: str, exposure: str, days_open: int) -> tuple[int, str]:
    """Compute a priority score.

    Args: severity, exposure, days_open (whole days the inspection has been open).
    Returns: (score, explanation string).
    Raises: RuleViolation for an unknown severity or exposure.
    """
    raise NotImplementedError


def get_queue(limit: int = 20) -> list[dict]:
    """Return open inspections ranked by score, highest first.

    Args: limit, the maximum number of items. Returns: list of dicts with
    the score and explanation added. Raises: nothing.
    """
    raise NotImplementedError
