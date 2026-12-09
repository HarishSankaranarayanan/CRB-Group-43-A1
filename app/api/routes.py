"""REST API (M4): thin HTTP wrappers over the tool layer.

Every endpoint does three things only: read the request, call run_tool (or
handle_message for /chat), and turn the ToolResult into an HTTP response.
There are no business rules and no database calls here, so the API, the chat
and the Streamlit UI all get exactly the same behaviour from one place.
"""
from typing import Optional

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.chat.dialogue import handle_message
from app.contracts import ExecutionStatus, ToolResult
from app.tools.registry import run_tool

router = APIRouter()

# FAILED results map to an HTTP code by their data["error"].
ERROR_HTTP_CODES = {
    "not_found": 404,
    "unknown_tool": 404,
    "rule_violation": 409,
    "missing_args": 422,
    "internal": 500,
}


def to_response(result: ToolResult, success_code: int = 200) -> JSONResponse:
    """Convert a ToolResult into an HTTP response. The ONLY place this mapping lives.

    SUCCESS, SIMULATED and PENDING_APPROVAL -> success_code (the call was
    handled honestly, even if nothing real was executed). FAILED -> the code
    for its data["error"], or 500 if the error is unknown.
    Body is always {"status", "message", "data"}.
    """
    if result.status == ExecutionStatus.FAILED:
        code = ERROR_HTTP_CODES.get(result.data.get("error"), 500)
    else:
        code = success_code
    body = {"status": result.status.value, "message": result.message, "data": result.data}
    return JSONResponse(status_code=code, content=body)


# ---------- request bodies ----------
# Fields are Optional on purpose: if one is missing, run_tool answers with
# missing_args (422) in our own {"status", "message", "data"} shape and the
# same "Nothing was changed." wording the chat uses, instead of FastAPI's
# generic validation error.

class InspectionIn(BaseModel):
    tree_id: Optional[str] = None
    location: Optional[str] = None
    finding: Optional[str] = None
    severity: Optional[str] = None
    species: Optional[str] = None
    exposure: Optional[str] = None
    assigned_to: Optional[str] = None
    notes: Optional[str] = None


class ReassignIn(BaseModel):
    new_owner: Optional[str] = None
    reason: Optional[str] = None
    reassigned_by: Optional[str] = None


class StatusIn(BaseModel):
    status: Optional[str] = None


class WorkOrderIn(BaseModel):
    tree_id: Optional[str] = None


class ChatIn(BaseModel):
    message: str
    session_id: Optional[str] = None


def _args(model: BaseModel, **extra) -> dict:
    """Request body as a dict, without fields the caller did not send."""
    return {**model.model_dump(exclude_none=True), **extra}


# ---------- endpoints ----------

@router.post("/inspections", status_code=201)
def create_inspection(body: InspectionIn):
    """Log a new inspection (create_inspection). 201 on success."""
    return to_response(run_tool("create_inspection", _args(body)), success_code=201)


@router.get("/queue")
def get_queue(limit: Optional[int] = None):
    """Highest-priority active inspections (get_queue). Default limit is 3."""
    args = {} if limit is None else {"limit": limit}
    return to_response(run_tool("get_queue", args))


@router.patch("/inspections/{tree_id}/reassign")
def reassign_inspection(tree_id: str, body: ReassignIn):
    """Hand a tree's inspection to a new owner with a reason (reassign_inspection)."""
    return to_response(run_tool("reassign_inspection", _args(body, tree_id=tree_id)))


@router.patch("/inspections/{tree_id}/status")
def update_status(tree_id: str, body: StatusIn):
    """Move a tree's inspection to a new status (update_status)."""
    return to_response(run_tool("update_status", _args(body, tree_id=tree_id)))


@router.get("/inspections/{tree_id}/history")
def get_history(tree_id: str):
    """Reassignment history of the tree's latest inspection (get_history)."""
    return to_response(run_tool("get_history", {"tree_id": tree_id}))


@router.post("/work-orders")
def create_work_order(body: WorkOrderIn):
    """Request a work order (create_work_order): PENDING_APPROVAL or SIMULATED."""
    return to_response(run_tool("create_work_order", _args(body)))


@router.post("/chat")
def chat(body: ChatIn):
    """One chat turn. Returns session_id, reply and state.

    state["last_result"] holds the tool status of this turn (SUCCESS, FAILED,
    ...) or "clarification"/"fallback" when no tool ran; the UI uses it for
    the status badge.
    """
    return handle_message(body.session_id, body.message)
