# BITS Pilani WILP — Conversational AI
# Group 43: Urban-Tree Inspection and Remediation-Priority Coordinator
# Assignment 1 — Phase I: Core Implementation

## Cover and team identification
| Role | Name | Institutional email |
|---|---|---|
| Coordinator / Member 1 | SHANMUGASUNDARAM M. | 2025aa05346@wilp.bits-pilani.ac.in |
| Member 2 | NAVEEN KAVIRAJ A. | 2025aa05031@wilp.bits-pilani.ac.in |
| Member 3 | S HARISH SANKARANARAYANAN | 2025aa05227@wilp.bits-pilani.ac.in |
| Member 4 | VINOTHINI A. | 2025ab05176@wilp.bits-pilani.ac.in |

## Abstract
The Urban-Tree Inspection and Remediation-Priority Coordinator is a FastAPI and SQLite application for municipal arborists and remediation coordinators. It registers unique tree inspections, assigns transparent severity scores, creates a priority queue, persists reassignment reasons, records status transitions, and maintains conversational session context. The Phase I implementation uses no external credentials or hosted model. It provides Swagger documentation, reproducible SQLite persistence, rule-based conversational handling, and automated API tests. The planned Phase II extension is cited retrieval over approved maintenance guidelines, prioritization explanations, and an approval-gated work-order tool.

## 1. Problem definition and approved scope
The real-world problem is that inspection findings must be converted into an auditable and consistently ordered remediation queue while work ownership changes. The application targets municipal inspection coordinators, arborists, and remediation teams. It records the finding, location, species, severity, owner, status, notes, priority score, and complete reassignment history.

Boundaries: this Phase I prototype does not dispatch real crews, process private citizen records, use external telemetry, or execute uncontrolled work-order actions. All inspections and owners are synthetic or authorized test data.

Measurable objectives: CRITICAL inspections receive the highest score (40), followed by HIGH (30), MEDIUM (20), and LOW (10); active inspections are ordered highest score first with earliest timestamp breaking ties; duplicate tree IDs are rejected; reassignment preserves previous owner, new owner, reason, actor, and timestamp; invalid tools or operations do not falsely report success.

## 2. Requirements and functional objectives
- Maintain unique inspection records.
- Accept only CRITICAL, HIGH, MEDIUM, or LOW severity values.
- Expose create, retrieve, filter, queue, reassign, history, status, and chat operations.
- Maintain basic multi-turn session state.
- Distinguish HTTP 200/201 success, 404 missing resources, 409 duplicate data, 422 invalid input, and failed chat actions.
- Provide at least five successful scenarios and negative/edge scenarios.

## 3. Initial use cases
| ID | Example user input | Processing | Expected output | Success criterion |
|---|---|---|---|---|
| UC1 | Create CRITICAL branch-failure inspection for T-001 | Validate and assign score 40 | 201 response; status ASSIGNED if owner supplied | Inspection is first in active queue |
| UC2 | Ask for highest priorities | Sort active records by score and creation time | Ordered CRITICAL/HIGH/MEDIUM/LOW list | Severity ordering and tie logic are correct |
| UC3 | Reassign T-001 from Arun to Priya with reason | Insert audit row and update owner/status | 200 response and complete history | Old/new owner and reason remain available |
| UC4 | Update T-001 status to IN_PROGRESS | Validate status and persist update | 200 response with updated status | Status filter returns the inspection |
| UC5 | Ask for status summary | Group persisted inspections by status | Counts for each status | Counts match database records |
| UC6 | Continue chat using supplied location | Persist session JSON and reuse location | Same session ID and retained context | User does not repeat location |
| UC7 | Request unavailable tool | Detect unavailable-tool text and avoid state mutation | FAILED response | No false success or database change |

## 4. Architecture and data flow
The annotated architecture diagram is in `docs/architecture.svg`.

```text
User / Swagger UI
        |
        v
FastAPI routes + Pydantic validation
        |
        v
Application logic: severity scoring, queue sorting, status, reassignment
        |
        v
SQLite: inspections, reassignment_history, conversation_sessions
        |
        v
JSON/HTTP response or FAILED/validation/not-found response
```

`app/main.py` owns HTTP endpoints and chat intent handling. `app/database.py` owns schema initialization and SQLite connections. `/inspections` creates and retrieves records. `/queue` returns active work sorted by priority score. `/reassign` writes an immutable-style audit row and updates the current owner. `/chat` maintains a session-specific JSON context and explicitly reports unavailable-tool failures.

## 5. Dialogue state and error handling
Each chat session has a generated or caller-supplied session ID. Turn messages and assistant responses are stored in `conversation_sessions.context_json`. When a location is supplied, it is retained and reused in a later turn. Ambiguous requests receive a clarification or capability description. Invalid severity and status values return HTTP 422. Unknown inspections return 404. Duplicate tree IDs return 409. Unavailable-tool requests return a FAILED message and cannot modify inspection state.

## 6. Technology decisions
| Decision | Alternative | Reason and trade-off |
|---|---|---|
| Python 3.13 | Another runtime | Available local and Prayogshala-compatible interpreter |
| FastAPI | Flask/Django | Built-in OpenAPI, Pydantic validation, and concise route implementation |
| SQLite | PostgreSQL | Local reproducibility and no external service dependency; limited concurrent production scale |
| Rule-based priorities | ML ranking | Priority policy is transparent and auditable |
| Rule-based chat | Hosted LLM | No credentials, reproducible behavior, and clear operation status; less semantic flexibility |

No LLM model, quantization setting, batch size, or external model API is used in Phase I. The core implementation deliberately does not claim AI-generated findings or completed work. No secrets are required.

## 7. Source-code implementation
- `app/main.py`: application lifecycle, Pydantic models, inspection creation/filtering, queue ordering, reassignment audit, status updates, and chat/session behavior.
- `app/database.py`: SQLite connection management, foreign keys, table creation, and database lifecycle.
- `tests/test_api.py`: functional, persistence, validation, chat, and negative tests.
- `README.md`: setup, run commands, API examples, tests, limitations, and ownership.
- `requirements.txt`: pinned local Python dependencies.
- `.env.example`: safe placeholder-only configuration.

## 8. Testing and evaluation metrics
Metrics are pass/fail functional correctness, HTTP status correctness, priority-order accuracy, reassignment-history completeness, session continuity, graceful negative handling, and reproducible test pass count.

| Test | Input | Expected | Actual | Result |
|---|---|---|---|---|
| Priority order | LOW, MEDIUM, CRITICAL | CRITICAL, MEDIUM, LOW | Test passed | Pass |
| Reassignment history | Owner Arun → Priya plus reason | 200 and audit fields | Test passed | Pass |
| Status update/filter | IN_PROGRESS | Updated status and filter match | Test passed | Pass |
| Duplicate tree ID | Same T-DUP twice | 409 | Test passed | Pass |
| Invalid severity | URGENT | 422 | Test passed | Pass |
| Missing inspection | ID 999 | 404 | Test passed | Pass |
| Multi-turn chat | Priority query, then status in same session | Same session ID retained | Test passed | Pass |
| Location context | Supply location, then say “that location” | Stored location reused | Test passed | Pass |
| Unknown tool | unavailable work-order tool | FAILED; no state change | Test passed | Pass |

Current evidence: `evidence/test-results.txt` records **9 passed, 2 deprecation warnings**. `evidence/api-transcript.txt` records representative API scenarios.

## 9. Screenshots and execution evidence
Place verified screenshots in `evidence/screenshots/`:
- application startup and Uvicorn URL;
- Swagger `/docs` page;
- repository structure;
- LOW/MEDIUM/CRITICAL inspection responses;
- `/queue` response;
- reassignment response and history;
- multi-turn chat;
- negative tests;
- pytest terminal output;
- BITS Prayogshala development/testing screen.

## 10. Limitations and defects
- The chat interface uses deterministic keyword rules and does not perform semantic retrieval or LLM generation.
- SQLite is suitable for the prototype but requires migration for high-concurrency production use.
- Priority is based only on severity and creation time; future risk factors and council policy may require weighted scoring.
- A real work-order API and approval system are not connected.
- A FastAPI deprecation warning remains for the startup event decorator.
- The application does not authenticate users or enforce role-based authorization in Phase I.

## 11. Phase II extension
The approved Phase II extension is RAG over maintenance guidelines, explanations for priority decisions, and an approved work-order tool. It must require citations, role/approval checks, simulation/real status labels, audit history, retrieval evaluation, and no real-world side effects until authorized.

## 12. Individual contribution declaration
The final matrix is maintained in `CONTRIBUTIONS.md`. Video timestamps and Stream evidence must be added after the team completes the recording. Repository commits and demonstrated files must match each member's owned module.

## 13. Reproduction instructions
```bash
cd /Users/vinothinivinu/Downloads/CRB_Assignment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs`. Create synthetic inspections in Swagger, then query `/queue`, reassign an inspection, view history, and test `/chat`.

## 14. Submission links
- GitHub: https://github.com/vinupreethi/CRB-Group-43-A1-Phase-I
- Repository phase tag: `assignment-1`
- Microsoft Stream: replace placeholder in `STREAM_LINK.txt` after institutional upload
- Report name: `Group_43_A1_PhaseI_Report.pdf`

## 15. References
- FastAPI documentation: https://fastapi.tiangolo.com/
- Pydantic documentation: https://docs.pydantic.dev/
- SQLite documentation: https://www.sqlite.org/docs.html
- Uvicorn documentation: https://www.uvicorn.org/
- Course handout: AIMLCZG521 Phase I assignment document supplied for Group 43

## 16. AI assistance disclosure
GitHub Copilot and/or AI-assisted development tools were used to scaffold the project, explain syntax, generate test cases, draft documentation, and create the report structure. Every submitted implementation and test must be understood and reproducible by the credited team member. AI output was not used to fabricate tests, execution evidence, commits, or Microsoft Stream access.
