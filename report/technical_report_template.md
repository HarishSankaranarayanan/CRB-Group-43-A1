# BITS Pilani WILP — Conversational AI
# Group 43: Urban-Tree Inspection and Remediation-Priority Coordinator
# Assignment 1 — Phase I: Core Implementation

## Cover and team identification
Coordinator: SHANMUGASUNDARAM M. — 2025aa05346@wilp.bits-pilani.ac.in
Member 2: NAVEEN KAVIRAJ A. — 2025aa05031@wilp.bits-pilani.ac.in
Member 3: S HARISH SANKARANARAYANAN — 2025aa05227@wilp.bits-pilani.ac.in
Member 4: VINOTHINI A. — 2025ab05176@wilp.bits-pilani.ac.in

## Abstract
[Replace with a concise summary of problem, implementation, tests and Phase II plan]

## 1. Approved problem and target users
[Paste faculty approval and identify coordinators/arborists/remediation teams]

## 2. Measurable objectives and requirements
- Maintain unique inspection records
- Convert severity to an explicit priority score
- Preserve reassignment history and reasons
- Expose active work through a priority queue
- Provide basic multi-turn conversational context
- Reject invalid inputs and missing resources safely

## 3. Five initial use cases
| ID | User input | Processing | Expected output | Success criterion |
|---|---|---|---|---|
| UC1 | Register critical branch failure | Create and assign record | CRITICAL, score 40 | Record visible in queue |
| UC2 | Ask for highest priorities | Sort active records | Ordered highest-first list | CRITICAL precedes lower severities |
| UC3 | Reassign work | Insert history + update owner | New owner with preserved reason | History retains old/new owner and reason |
| UC4 | Check status summary | Group by status | Counts | Correct counts returned |
| UC5 | Continue in chat session | Persist session context | Context retained | No repeated information required |

## 4. Architecture and data flow
Include a labeled architecture diagram. Explain the client-to-response pipeline, SQLite tables, priority logic, context state and failure handling.

## 5. Technology decisions
| Decision | Alternative | Rationale |
|---|---|---|
| FastAPI | Flask/Django | OpenAPI, validation, concise async-capable API |
| SQLite | PostgreSQL | Reproducible local prototype and easy setup |
| Rule-based priority | ML ranking | Transparent and auditable for safety-critical municipal work |
| Rule-based chat | Hosted LLM | No credentials; verifiable core behavior |

## 6. Source-code implementation
Explain `app/main.py`, `app/database.py`, validation, status workflows and tests.

## 7. Conversation transcripts and evidence
Attach screenshots of startup, Swagger, queue response, reassignment history, chat context and negative tests.

## 8. Testing
| Test | Input | Expected | Actual | Evidence |
|---|---|---|---|---|
| Priority order | LOW, CRITICAL, MEDIUM | CRITICAL/MEDIUM/LOW | [paste pytest output] | [screenshot] |
| Reassignment | Previous/new owner and reason | Audit history retained | [paste output] | [screenshot] |
| Invalid severity | URGENT | 422 | [actual] | [screenshot] |
| Duplicate tree ID | same ID twice | 409 | [actual] | [screenshot] |
| Unknown tool | unavailable tool | FAILED; no state change | [actual] | [screenshot] |
| Multi-turn | Ask priority then status summary in same session | Same session ID | [actual] | [transcript] |

## 9. Limitations and defects
Document current constraints, including rule-based chat limitations and SQLite concurrency scope.

## 10. Phase II extension
Add RAG over approved maintenance guidelines, explanation for priority decisions, and an approval-gated work-order tool.

## 11. Individual contribution matrix
Use `CONTRIBUTIONS.md` values and add timestamps.

## 12. Reproduction instructions
Provide setup, startup, tests and screenshot generation commands.

## 13. Links and references
GitHub URL, Stream link, FastAPI/SQLite/Pydantic references used.

## 14. AI assistance disclosure
Describe tools/prompts and meaningful generated components. State that all team members validated their own code.
