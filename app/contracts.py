"""Shared contracts used by every module: allowed values, result type, errors."""
from dataclasses import dataclass, field
from enum import Enum

SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
EXPOSURES = ("HIGH", "MEDIUM", "LOW")
STATUSES = ("OPEN", "ASSIGNED", "IN_PROGRESS", "COMPLETED", "CANCELLED")


class ExecutionStatus(str, Enum):
    """Outcome label of a tool call; value equals name so it prints cleanly."""

    SUCCESS = "SUCCESS"
    SIMULATED = "SIMULATED"
    FAILED = "FAILED"
    PENDING_APPROVAL = "PENDING_APPROVAL"


@dataclass
class ToolResult:
    """What every tool returns: a status, a user-facing message, optional data."""

    status: ExecutionStatus
    message: str
    data: dict = field(default_factory=dict)


class NotFound(Exception):
    """Raised when a tree or inspection does not exist."""


class RuleViolation(Exception):
    """Raised when a business rule (status, reason, owner) is broken."""
