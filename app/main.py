from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional
import json
import uuid

from app.database import init_db, get_connection

app = FastAPI(title="Urban Tree Inspection & Remediation Priority Coordinator", version="1.0.0")

SEVERITY_POINTS = {"CRITICAL": 40, "HIGH": 30, "MEDIUM": 20, "LOW": 10}
VALID_STATUSES = {"OPEN", "ASSIGNED", "IN_PROGRESS", "COMPLETED", "CANCELLED"}

class InspectionCreate(BaseModel):
    tree_id: str = Field(min_length=1, max_length=50)
    location: str = Field(min_length=1, max_length=200)
    species: Optional[str] = Field(default=None, max_length=100)
    finding: str = Field(min_length=1, max_length=500)
    severity: str
    assigned_to: Optional[str] = None
    notes: Optional[str] = None

class Reassignment(BaseModel):
    new_owner: str = Field(min_length=1, max_length=100)
    reason: str = Field(min_length=5, max_length=500)
    reassigned_by: str = Field(min_length=1, max_length=100)

class StatusUpdate(BaseModel):
    status: str

class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    message: str = Field(min_length=1, max_length=1000)

@app.on_event("startup")
def startup():
    init_db()

@app.get("/")
def root():
    return {"service": "Urban-tree remediation coordinator", "status": "running", "docs": "/docs"}

@app.post("/inspections", status_code=201)
def create_inspection(payload: InspectionCreate):
    severity = payload.severity.upper()
    if severity not in SEVERITY_POINTS:
        raise HTTPException(422, "severity must be CRITICAL, HIGH, MEDIUM, or LOW")
    score = SEVERITY_POINTS[severity]
    status = "ASSIGNED" if payload.assigned_to else "OPEN"
    with get_connection() as conn:
        try:
            cur = conn.execute("""
                INSERT INTO inspections(tree_id, location, species, finding, severity, status, assigned_to, priority_score, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (payload.tree_id, payload.location, payload.species, payload.finding, severity, status,
                  payload.assigned_to, score, payload.notes))
            conn.commit()
            inspection_id = cur.lastrowid
        except Exception:
            raise HTTPException(409, "tree_id already exists")
    return get_inspection(inspection_id)

@app.get("/inspections")
def list_inspections(status: Optional[str] = None, severity: Optional[str] = None):
    clauses, params = [], []
    if status:
        if status.upper() not in VALID_STATUSES:
            raise HTTPException(422, "invalid status")
        clauses.append("status = ?")
        params.append(status.upper())
    if severity:
        if severity.upper() not in SEVERITY_POINTS:
            raise HTTPException(422, "invalid severity")
        clauses.append("severity = ?")
        params.append(severity.upper())
    sql = "SELECT * FROM inspections"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY priority_score DESC, created_at ASC, id ASC"
    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

@app.get("/inspections/{inspection_id}")
def get_inspection(inspection_id: int):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM inspections WHERE id = ?", (inspection_id,)).fetchone()
    if not row:
        raise HTTPException(404, "inspection not found")
    return dict(row)

@app.get("/queue")
def priority_queue(limit: int = Query(default=20, ge=1, le=100)):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM inspections
            WHERE status NOT IN ('COMPLETED', 'CANCELLED')
            ORDER BY priority_score DESC, created_at ASC, id ASC LIMIT ?
        """, (limit,)).fetchall()
    return [dict(row) for row in rows]

@app.patch("/inspections/{inspection_id}/reassign")
def reassign_inspection(inspection_id: int, payload: Reassignment):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM inspections WHERE id = ?", (inspection_id,)).fetchone()
        if not row:
            raise HTTPException(404, "inspection not found")
        old_owner = row["assigned_to"]
        conn.execute("""
            INSERT INTO reassignment_history
            (inspection_id, previous_owner, new_owner, reason, reassigned_by)
            VALUES (?, ?, ?, ?, ?)
        """, (inspection_id, old_owner, payload.new_owner, payload.reason, payload.reassigned_by))
        conn.execute("""
            UPDATE inspections SET assigned_to=?, status='ASSIGNED', updated_at=CURRENT_TIMESTAMP
            WHERE id=?
        """, (payload.new_owner, inspection_id))
        conn.commit()
    return get_inspection(inspection_id)

@app.get("/inspections/{inspection_id}/history")
def reassignment_history(inspection_id: int):
    with get_connection() as conn:
        row = conn.execute("SELECT id FROM inspections WHERE id = ?", (inspection_id,)).fetchone()
        if not row:
            raise HTTPException(404, "inspection not found")
        rows = conn.execute("""
            SELECT * FROM reassignment_history WHERE inspection_id=? ORDER BY id DESC
        """, (inspection_id,)).fetchall()
    return [dict(item) for item in rows]

@app.patch("/inspections/{inspection_id}/status")
def update_status(inspection_id: int, payload: StatusUpdate):
    status = payload.status.upper()
    if status not in VALID_STATUSES:
        raise HTTPException(422, "invalid status")
    with get_connection() as conn:
        row = conn.execute("SELECT id FROM inspections WHERE id=?", (inspection_id,)).fetchone()
        if not row:
            raise HTTPException(404, "inspection not found")
        conn.execute("UPDATE inspections SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (status, inspection_id))
        conn.commit()
    return get_inspection(inspection_id)

@app.post("/chat")
def chat(payload: ChatRequest):
    session_id = payload.session_id or str(uuid.uuid4())
    text = payload.message.strip().lower()
    with get_connection() as conn:
        row = conn.execute("SELECT context_json FROM conversation_sessions WHERE id=?", (session_id,)).fetchone()
        context = json.loads(row["context_json"]) if row else {}

        if "location" in context and any(word in text for word in ("that", "it", "same")):
            answer = f"I will continue using location {context['location']} for this request."
        elif "location" in text:
            location_text = text.split("location", 1)[1].strip(" :,-")
            if location_text:
                context["location"] = location_text
                answer = f"I recorded the inspection location as {location_text}."
            else:
                answer = "Please specify the inspection location."
        elif any(word in text for word in ("highest", "priority", "urgent", "queue")):
            items = conn.execute("""
                SELECT tree_id, location, severity, assigned_to FROM inspections
                WHERE status NOT IN ('COMPLETED','CANCELLED')
                ORDER BY priority_score DESC, created_at ASC LIMIT 3
            """).fetchall()
            if items:
                lines = [f"{i['tree_id']} — {i['severity']} — {i['location']} — owner: {i['assigned_to'] or 'unassigned'}" for i in items]
                answer = "Top remediation priorities:\n" + "\n".join(lines)
            else:
                answer = "There are no active inspections in the remediation queue."
        elif "status" in text or "completed" in text:
            rows = conn.execute("SELECT status, COUNT(*) AS count FROM inspections GROUP BY status ORDER BY status").fetchall()
            answer = "Inspection status summary: " + ", ".join(f"{r['status']}={r['count']}" for r in rows)
        elif "unknown tool" in text:
            answer = "FAILED: The requested tool is unavailable. No inspection or work-order operation was changed."
        else:
            answer = ("I can help with the remediation queue, inspection status, and reassignment. "
                      "Please ask for 'highest priorities', 'status summary', or specify an inspection workflow.")

        context.setdefault("turns", []).append({"user": payload.message, "assistant": answer})
        conn.execute("""
            INSERT INTO conversation_sessions(id, context_json, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET context_json=excluded.context_json, updated_at=CURRENT_TIMESTAMP
        """, (session_id, json.dumps(context)))
        conn.commit()
    return {"session_id": session_id, "response": answer, "state": context}
