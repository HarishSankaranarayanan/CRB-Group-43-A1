"""Tool layer (M4): single entry point for the chat and the REST API. Stub for Phase 3."""
from app.contracts import ToolResult


def run_tool(name: str, args: dict) -> ToolResult:
    """Run a named tool and always return a ToolResult.

    Args: name (tool name), args (tool arguments).
    Returns: ToolResult. Never raises; typed errors become FAILED results.
    """
    raise NotImplementedError
