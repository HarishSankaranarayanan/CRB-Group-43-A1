# Urban-Tree Inspection and Remediation-Priority Coordinator

## Project purpose
This application for BITS Conversational AI Assignment 1, Group 43, converts urban-tree inspection findings into a prioritized queue and records reassignment reasons for auditability.

## Target users
Municipal arborists, inspection coordinators, and remediation teams.

## Architecture
- Interface: FastAPI endpoints and interactive Swagger UI
- Persistence: SQLite
- Priority logic: CRITICAL 40, HIGH 30, MEDIUM 20, LOW 10; ties follow earliest inspection timestamp
- State: inspection status and session context persisted in SQLite
- Main modules: API/chat workflow in `app/main.py`; schema and database lifecycle in `app/database.py`

```text
Client → FastAPI router → validation → SQLite → prioritized response/history
                      ↘ conversational session context
```

## Prerequisites
- Python 3.10+
- pip
- A local environment (BITS Prayogshala is suitable)

## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

No external model/API credentials are required. Copy `.env.example` only if the deployment environment is configured to use environment variables; the core implementation does not store secrets.

## Run
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Open `http://127.0.0.1:8000/docs`.

## Core API
- `POST /inspections` — create an inspection
- `GET /inspections` — list/filter inspections
- `GET /queue` — retrieve active remediation priority queue
- `PATCH /inspections/{id}/reassign` — reassign owner and preserve the reason
- `GET /inspections/{id}/history` — view reassignment history
- `PATCH /inspections/{id}/status` — update operation status
- `POST /chat` — basic multi-turn conversational interface

## Example input/output
Create:
```bash
curl -X POST http://127.0.0.1:8000/inspections -H 'Content-Type: application/json' -d '{"tree_id":"T-001","location":"Sector 7","species":"Neem","finding":"Cracked branch above footpath","severity":"CRITICAL","assigned_to":"Arun"}'
```
Returned status is `ASSIGNED` and priority score is `40`.

## Tests
```bash
pytest -q
```

Tests cover priority ordering, reassignment history, status updates, duplicate IDs, invalid severity, missing resources, multi-turn session state, and graceful unknown-tool failure.

## Limitations
The chat assistant is rule-based, so it does not perform semantic retrieval or production language generation. The Phase II extension may add RAG over maintenance guidelines and an approval-gated work-order tool. SQLite is suitable for a local/reproducible prototype, not concurrent production deployment.

## Tool and operation reporting
The API distinguishes HTTP success, validation failure, not-found, and duplicate-operation responses. Chat unavailable-tool operations return `FAILED` and explicitly state that no state was changed.

## Repository team ownership
Real members, registration numbers, commit IDs, signatures, dates, and Stream evidence must replace placeholders in `CONTRIBUTIONS.md` and the technical report before submission.

## Submission files
- Report PDF: `Group_43_A1_PhaseI_Report.pdf`
- Phase tag: `assignment-1`
- Suggested evidence folder: `evidence/`
