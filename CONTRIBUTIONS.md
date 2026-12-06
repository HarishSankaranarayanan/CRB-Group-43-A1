# Individual Contribution Declaration — Group 43

| Member | Name | Institutional email | Technical ownership | Source files/functions/configuration | Commit/evidence | Video timestamp | Technical challenge and resolution |
|---|---|---|---|---|---|---|---|
| 1 | SHANMUGASUNDARAM M. | 2025aa05346@wilp.bits-pilani.ac.in | API lifecycle and application routing | `app/main.py`: `startup`, `/`, inspection routes and chat routing | `956f20b`, `343a5d5`, `evidence/api-transcript.txt` | [Add after video recording] | Initial environment and application startup setup; resolved by using a virtual environment and explicit Uvicorn host/port |
| 2 | NAVEEN KAVIRAJ A. | 2025aa05031@wilp.bits-pilani.ac.in | SQLite schema and persistence | `app/database.py`: `get_connection`, `init_db`, three tables | `956f20b`, `343a5d5` | [Add after video recording] | SQLite schema syntax failed during initialization; corrected the invalid `NOT NOT NULL` syntax |
| 3 | S HARISH SANKARANARAYANAN | 2025aa05227@wilp.bits-pilani.ac.in | Priority and reassignment workflow | `create_inspection`, `priority_queue`, `reassign_inspection`, `reassignment_history` | `956f20b`, `343a5d5`, `evidence/live-api-transcript.txt` | [Add after video recording] | Ensuring reassignment audit remains correct; implemented a history insert plus owner/status update in one transaction |
| 4 | VINOTHINI A. | 2025ab05176@wilp.bits-pilani.ac.in | Conversational state, tests and evidence | `/chat`, `test_chat_retains_location_across_turns`, test and evidence files | `956f20b`, `343a5d5`, `evidence/test-results.txt` | [Add after video recording] | Multi-turn location context was initially lost or misclassified; persisted normalized location in session JSON and prioritized follow-up references |

## Individual declaration
We declare that the identified contributions are accurate, code and evaluation evidence are authentic, AI assistance is disclosed, and every member can explain and reproduce the owned work.

| Member | Registration/Institutional email | Owned source files/tasks | Commit/evidence | Signature/date |
|---|---|---|---|---|
| 1 | 2025aa05346@wilp.bits-pilani.ac.in | API lifecycle and application routes | `956f20b`, `343a5d5` | [To be signed] |
| 2 | 2025aa05031@wilp.bits-pilani.ac.in | SQLite schema and persistence | `956f20b`, `343a5d5` | [To be signed] |
| 3 | 2025aa05227@wilp.bits-pilani.ac.in | Priority and reassignment workflow | `956f20b`, `343a5d5` | [To be signed] |
| 4 | 2025ab05176@wilp.bits-pilani.ac.in | Chat state, tests and evidence | `956f20b`, `343a5d5` | [To be signed] |

## AI disclosure
Development assistance was used for project scaffolding, implementation, tests, and documentation. Final submitted code must be reviewed and understood by the credited authors; no private credentials or fabricated test data are included.
