---
title: "Urban-Tree Inspection and Remediation-Priority Coordinator"
subtitle: "Conversational AI · Assignment 1 Phase I · Technical report · Group 43"
---

**BITS Pilani WILP · M.Tech AI/ML · Conversational AI**

| Member | ID | Module owned |
|---|---|---|
| S Harish Sankaranarayanan (coordinator) | 2025aa05227 | M4: contracts, tool layer, REST API, Streamlit UI |
| Naveen Kaviraj A. | 2025aa05031 | M1: data layer (schema, repository, seed data) |
| Shanmugasundaram M. | 2025aa05346 | M2: priority scoring and reassignment services |
| Vinothini A. | 2025ab05176 | M3: conversation manager (NLU, dialogue state, replies) |

Repository: <https://github.com/HarishSankaranarayanan/CRB-Group-43-A1> (tag `assignment-1`) ·
Video: [Group 43 recording (Microsoft Stream)](https://wilpbitspilaniacin0-my.sharepoint.com/:v:/g/personal/2025aa05031_wilp_bits-pilani_ac_in/IQA1XkJ7QnVfRpsyBf16mpyeATpY-0vdL00aT1s06i8X6LA?nav=eyJyZWZlcnJhbEluZm8iOnsicmVmZXJyYWxBcHAiOiJPbmVEcml2ZUZvckJ1c2luZXNzIiwicmVmZXJyYWxBcHBQbGF0Zm9ybSI6IldlYiIsInJlZmVycmFsTW9kZSI6InZpZXciLCJyZWZlcnJhbFZpZXciOiJNeUZpbGVzTGlua0NvcHkifX0&e=DwQ5of), also in `STREAM_LINK.txt`

## Abstract

City arborists inspect trees every day and find cracked branches, leaning trunks
and rot. Supervisors must decide which tree to fix first and must be able to see
why work moved from one crew to another. We built a task-oriented conversational
assistant that turns inspection findings, typed in plain English, into a scored
and ranked remediation queue, reassigns work only with a recorded reason, tracks
each inspection through a fixed status workflow, and requests work orders. The
system is a layered Python application: a rule-based conversation manager (intent
detection, slot extraction, dialogue state, clarifying questions) and a REST API
both call one tool layer, which calls the business services and an SQLite
repository. Every action is reported with one of four labels (SUCCESS, SIMULATED,
FAILED or PENDING_APPROVAL), and the assistant never claims an action it did not
perform. A Streamlit chat client shows the conversation with a status badge on
every reply next to the live queue. 324 automated tests pass, covering every use
case, multi-turn context, graceful recovery and negative cases. Phase II will add
retrieval over maintenance guidelines and an approval-gated work-order tool.

## 1. Problem and target users

**Problem.** Inspection findings arrive faster than crews can act on them. Without
a shared, explainable priority order, crews fix what is nearest or newest, not
what is most dangerous, and handovers between crews lose the reason why work moved.

**Users.**

* *Field arborists and inspectors* log findings from the site and update status.
* *Inspection coordinators and supervisors* read the queue, reassign work and
  approve critical work orders.
* *Remediation crews* see what is assigned to them and why.

**Boundaries of Phase I.** No real work-order or dispatch system is contacted
(work orders are simulated or wait for approval); there is no login or role
check; all data is synthetic; English only.

**Approval.** We use the problem statement assigned to Group 43 in Appendix A, with the suggested stack (Python, FastAPI, SQLite) and Phase II extension, without changes; no separate approval for a changed topic was needed.

## 2. Objectives and requirements

| # | Objective | How it is measured | Result |
|---|---|---|---|
| O1 | Every action reports an honest status | All tool results carry one of four labels; a wording test checks every tool | Met: `test_tools.py` wording tests pass |
| O2 | The queue order is explainable and deterministic | Each item carries a score sentence; ties break by age, then id | Met: `test_priority.py` (14 tests) |
| O3 | No reassignment without a reason | Reason of at least 5 characters required; history row written in the same transaction | Met: `test_reassignment.py`, `test_repository.py` |
| O4 | One active inspection per tree | Partial unique index in SQLite | Met: N2 transcript, repository tests |
| O5 | Multi-turn context | "it"/"that" resolve to the last tree; missing details are asked one at a time | Met: M1, M2 transcripts, `test_dialogue_recovery.py` |
| O6 | Graceful recovery | "never mind" drops a pending request; errors leave the conversation usable | Met: R1, N5 transcripts |
| O7 | Same behaviour from chat and API | Both call `run_tool` only | Met by design; `test_api.py`, `test_chat_end_to_end.py` |

Functional requirements: log an inspection; show the priority queue; reassign
with a reason; update status along allowed moves only; show reassignment
history; request a work order. Non-functional: reproducible local setup with no
secrets, deterministic tests on a temporary database, typed errors instead of
crashes.

## 3. Use cases

| ID | User says | System does | Output | Success criterion |
|---|---|---|---|---|
| UC1 | "Log CRITICAL inspection for T-014 in Sector 7 near the school, finding: cracked branch over the footpath" | Extracts tree, place, severity, finding; infers HIGH exposure from "school"/"footpath"; saves; scores; ranks | SUCCESS, score 50 with explanation, rank | Row saved, score explained |
| UC2 | "Show the priority queue" | Scores active inspections, sorts | Top 3 with score, status, owner | Highest score first, stable ties |
| UC3 | "Reassign T-014 to Priya because Arun moved to storm duty" | Checks rules, updates owner, writes history | SUCCESS naming old owner, new owner, reason | History row with reason |
| UC4 | "Mark it in progress" | Resolves "it", checks allowed move | SUCCESS, ASSIGNED to IN_PROGRESS | Disallowed moves refused |
| UC5 | "Show history for that" | Reads history, newest first | Entries with who, when, why | Reason visible |
| UC6 | "Create a work order for that" | CRITICAL needs approval; others simulated | PENDING_APPROVAL or SIMULATED, never SUCCESS | No false claim of dispatch |

## 4. Architecture and data flow

![Component architecture: both the chat and the REST API reach the services only through run_tool.](figures/architecture.png){width=95%}

**Request pipeline (chat).** The Streamlit client sends `POST /chat` with a
session id and the message. `handle_message` loads the session state, detects
the intent (log, queue, reassign, status, history, work order, overview, one-tree lookup, help, reset) and
extracts slots with regular expressions (tree id `T-<number>`, severity,
location, finding, owner, reason, status). If a required slot is missing it asks
for that one detail and stores the pending intent; the next message fills it,
even when it is a bare answer such as "Lake View Road". When the request is
complete it calls `run_tool`, saves the state, and formats the result with its
status label.

**Dialogue state** (stored per session as JSON in `conversation_sessions`):
`intent` (pending request), `slots` (details collected so far), `last_tree_id`
(for "it", "that", "same"), `last_result` (status of the last turn, shown as a
badge in the UI).

**Tool layer.** `run_tool(name, args)` looks the tool up in `TOOLS`, checks
required arguments, calls it, and converts `NotFound`, `RuleViolation` and
unexpected exceptions into a FAILED `ToolResult` with `data["error"]` set to
`not_found`, `rule_violation`, `missing_args`, `unknown_tool` or `internal`. It
never raises, so neither caller can crash on a bad request.

**REST API.** Each route is a thin wrapper: build the arguments, call
`run_tool`, and convert the result with `to_response`: SUCCESS, SIMULATED and
PENDING_APPROVAL give 200 (201 for a new inspection); FAILED gives 404, 409, 422
or 500 by error type. Request fields are optional on purpose so that a missing
field reaches `run_tool` and is reported in the same wording as the chat.

**Data model** (SQLite, `app/db/schema.py`):

| Table | Key columns | Rules |
|---|---|---|
| `inspections` | tree_id, location, species, finding, severity, exposure, status, assigned_to, created_at | CHECK constraints on severity, exposure, status; partial unique index: one active inspection per tree |
| `reassignment_history` | inspection_id, previous_owner, new_owner, reason, reassigned_by, created_at | Written in the same transaction as the owner change |
| `work_orders` | inspection_id, status, note | Status mirrors the returned label |
| `conversation_sessions` | session_id, state JSON | One row per chat session |

**Priority score** = severity points (CRITICAL 40, HIGH 30, MEDIUM 20, LOW 10) +
exposure points (HIGH 10, MEDIUM 5, LOW 0) + aging (1 point per 2 full days
open, capped at 10). The cap lets old low-risk work rise without overtaking new
critical work. The returned sentence, for example "CRITICAL 40 + exposure HIGH
10 + 6 days open 3 = 53", is shown to the user.

![Status workflow from ALLOWED_MOVES. OPEN becomes ASSIGNED only through a reassignment.](figures/status-state-machine.png){width=80%}

**Failure handling.** Validation happens before any write. A refused request
always ends with "Nothing was changed." Unexpected errors are logged with the
stack trace for developers and shown to users as a safe message.

## 5. Technology decisions

| Decision | Alternatives considered | Why |
|---|---|---|
| Rule-based NLU and dialogue manager | Hosted LLM | Deterministic and fully testable, no API keys or cost, every reply traceable to code. An LLM is planned for Phase II retrieval only. |
| One tool layer (`run_tool`) for chat and API | Separate logic per interface | One place for validation and error mapping; chat and API cannot drift apart. |
| FastAPI | Flask, Django | Request models, automatic OpenAPI docs at `/docs`, TestClient for tests. |
| SQLite | PostgreSQL | No server to install, one file, partial unique index and CHECK constraints available; enough for a prototype. |
| Transparent additive score | Learned ranking | Supervisors must see why a tree is first; safety decisions need explanations. |
| Streamlit client over HTTP | Chainlit, custom JavaScript | Python only, so every member can read it; Chainlit would have upgraded our pinned FastAPI and uvicorn. The UI imports no application code. |
| pytest with a temporary database per test | Shared test database | Tests are independent and never touch real data (`DATABASE_PATH` is read on every call). |

## 6. Implementation by module

**M1 Data layer (Naveen Kaviraj A.).** `app/db/schema.py` defines the four
tables and the partial unique index. `app/db/repository.py` is the only code
that runs SQL: `create_inspection`, `get_inspection` (returns `None` when
missing, as the shared interface specifies), `get_active_inspection`,
`get_latest_inspection`, `list_inspections`, `update_status`,
`apply_reassignment` (owner change and history row in one transaction),
`get_history`, `create_work_order`, `save_session`, `load_session`.
`scripts/seed.py` creates 12 demo trees and puts them into realistic states
through `run_tool`, so the normal rules apply; `--reset` starts fresh.

**M2 Services (Shanmugasundaram M.).** `app/services/priority.py`:
`score_inspection` validates its inputs and returns the score with its
explanation; `get_queue` scores every active inspection, sorts by score, then
oldest, then lowest id, and adds `rank` and `days_open`.
`app/services/reassignment.py`: `ALLOWED_MOVES` is the state machine;
`reassign` checks, in order, that the inspection exists, is not finished, has a
reason of at least five characters and a new owner different from the current
one; `change_status` refuses any move not in `ALLOWED_MOVES` and lists the
allowed ones. Messages name the tree, not the internal id.

**M3 Conversation manager (Vinothini A.).** `app/chat/nlu.py`: `detect_intent`
(whole-word patterns; "never mind" and "help" first) and `extract_slots`
(including public exposure inferred from place words: "road", "footpath",
"school" give HIGH; "park path", "garden" give MEDIUM). `app/chat/dialogue.py`:
`handle_message` keeps the state, asks for one missing detail at a time, fills
the asked slot from a bare answer, reuses the last tree only for "it"/"that"/
"same", and supports reset and help. `app/chat/responses.py`:
`format_tool_result` adds a status prefix or listing only when the tool message
does not already contain it.

**M4 Contracts, tools, API, UI (S Harish Sankaranarayanan).**
`app/contracts.py` (`ExecutionStatus`, `ToolResult`, `NotFound`,
`RuleViolation`, allowed values), `app/config.py`, the temporary-database test
fixture; `app/tools/registry.py` with `run_tool` and six tools
(`create_inspection`, `get_queue`, `reassign_inspection`, `update_status`,
`get_history`, `create_work_order`; the last never returns SUCCESS) plus two read-only tools for questions, `get_overview` ("how many trees", "which are critical") and `get_tree` ("tell me about T-001");
`app/api/routes.py` and `app/main.py`; `ui/streamlit_app.py` with quick actions
(the Log action uses the next tree id that has no active inspection), status
badges, live queue, history lookup and API status.

## 7. Conversation transcripts

Complete transcripts are in `evidence/chat-transcripts.txt` (generated by
`scripts/chat_transcripts.py` through `POST /chat` on freshly seeded data).
Five representative excerpts:

**T1: main use cases (UC1 to UC6)**

```text
User: Log CRITICAL inspection for T-014 in Sector 7 near the school, finding: cracked branch over the footpath
Bot [SUCCESS]: Saved inspection for tree T-014 (CRITICAL, exposure HIGH, not assigned yet). Priority score 50:
               CRITICAL 40 + exposure HIGH 10 + 0 days open 0 = 50. It is number 2 in the queue.
User: Reassign T-014 to Priya because Arun moved to storm duty
Bot [SUCCESS]: Reassigned tree T-014 from nobody to Priya. Reason: Arun moved to storm duty. Status is now ASSIGNED.
User: Mark it in progress
Bot [SUCCESS]: Tree T-014 moved from ASSIGNED to IN_PROGRESS.
User: Create a work order for that
Bot [PENDING_APPROVAL]: Work order for tree T-014 is waiting for supervisor approval because the finding is
               CRITICAL. No crew has been notified yet.
```

**T2: multi-turn, missing reason (M1)**

```text
User: Reassign T-002 to Arun
Bot [clarification]: What reason should I record for the reassignment?
User: because the crew changed
Bot [SUCCESS]: Reassigned tree T-002 from Ravi to Arun. Reason: the crew changed. Status is now ASSIGNED.
```

**T3: multi-turn, bare answers (M2)**

```text
User: Log a new inspection for T-021
Bot [clarification]: What is the inspection location?
User: Park Lane garden
Bot [clarification]: Which severity should I use: CRITICAL, HIGH, MEDIUM or LOW?
User: medium
Bot [clarification]: What finding did you inspect?
User: dead branch
Bot [SUCCESS]: Saved inspection for tree T-021 (MEDIUM, exposure MEDIUM, not assigned yet). Priority score 25 ...
```

**T4: graceful recovery (R1)**

```text
User: Log a new inspection for T-022
Bot [clarification]: What is the inspection location?
User: never mind
Bot [reset]: Okay, I dropped that request. Nothing was changed.
```

**T5: refusals (N3, N5)**

```text
User: Mark T-014 completed
Bot [SUCCESS]: Tree T-014 moved from IN_PROGRESS to COMPLETED.
User: Reassign T-014 to Ravi because extra hands needed
Bot [FAILED]: Could not do that: Tree T-014 is COMPLETED; a finished inspection cannot be reassigned. Nothing was changed.
User: Mark T-999 completed
Bot [FAILED]: Could not do that: No inspection was found for tree T-999. Nothing was changed.
```

![Streamlit client after UC1 to UC6: status badges, live queue with score bars, and the reassignment history of T-014.](../evidence/screenshots/local-02-ui-use-cases.png){width=100%}

## 8. Testing

**Evaluation metrics and why we chose them.** The system has no trained model;
its risks are wrong understanding, wrong state, and a reply that claims more
than happened. We therefore measure:

| Metric | Why it fits this application | How measured | Result |
|---|---|---|---|
| Scenario task success | A supervisor must get the right queue, owner and reason | Expected vs actual for 16 scenario, multi-turn, recovery, negative and phrasing tests (table below) | 16 of 16 |
| Status honesty | The brief forbids claiming success that did not happen | Tests assert FAILED, SIMULATED and PENDING_APPROVAL wording for every tool; a work order never returns SUCCESS | All pass |
| Intent accuracy, slot accuracy | Rule-based parsing is the main failure mode | `scripts/nlu_eval.py` on 72 labelled messages (development set) | 100%, 100% (was 65.3%, 70.8%) |
| Clarification cost | Each missing detail should cost one question, and nothing given is asked again | Turns in M1 and M2 | One question per missing slot; no repeats |
| Robustness | Bad input must not crash the app or change data | Negative tests N1 to N6 and the 404/409/422 API cases | No crash; "Nothing was changed" |

**Automated tests: 324 passed** (`python -m pytest -q`, `evidence/test-results.txt`).
Each test uses its own temporary SQLite file.

| File | Test cases | Covers |
|---|---|---|
| test_tools.py, test_tools_end_to_end.py | 55 | dispatcher, error mapping, every tool, wording rules, full lifecycle |
| test_reassignment.py | 54 | every allowed and refused move, reassign rule order, real-database checks |
| test_nlu.py | 30 | intents and slots for representative phrasings |
| test_priority.py | 29 | every severity and exposure, aging cap, tie-break, rank and days open |
| test_dialogue.py, test_dialogue_recovery.py | 19 | clarification, references, bare answers, reset, help, no silent reuse |
| test_repository.py, test_seed.py | 15 | schema rules, transactions, sessions, seed states |
| test_api.py | 14 | every endpoint and HTTP code (201, 200, 404, 409, 422), chat session |
| test_chat_end_to_end.py | 7 | chat through real tools and database |
| test_responses.py, test_contracts.py, test_quick_actions.py | 14 | reply wording, contracts, UI tree ids |
| test_overview_and_lookup.py | 8 | how-many and one-tree questions, help phrasings, unanswered questions |
| test_nlu_coverage.py | 79 | the 72 labelled messages below, short tree ids, top-N, small talk, score question, no hijack of a pending question |

**Scenario, multi-turn, recovery and negative tests** (actual output from
`evidence/chat-transcripts.txt`):

| ID | Type | Input | Expected | Actual | Pass |
|---|---|---|---|---|---|
| S1 | Scenario | Log CRITICAL inspection for T-014 ... | SUCCESS, score 50, rank | SUCCESS, score 50, "number 2 in the queue" | Yes |
| S2 | Scenario | Show the priority queue | Highest score first | T-001 50, T-014 50 (older first), T-005 45 | Yes |
| S3 | Scenario | Reassign T-014 to Priya because ... | Reason stored | SUCCESS, reason in history | Yes |
| S4 | Scenario | Mark it in progress | ASSIGNED to IN_PROGRESS | SUCCESS, same | Yes |
| S5 | Scenario | Show history for that | 1 entry with reason | 1 entry, "nobody -> Priya ... Reason: Arun moved to storm duty" | Yes |
| S6 | Scenario | Create a work order for that | PENDING_APPROVAL | PENDING_APPROVAL, "No crew has been notified yet" | Yes |
| M1 | Multi-turn | Reassign T-002 to Arun / because the crew changed | Ask reason, then SUCCESS for T-002 | Same | Yes |
| M2 | Multi-turn | Log ... T-021 / Park Lane garden / medium / dead branch | Ask one detail at a time | Three questions, then SUCCESS, exposure MEDIUM | Yes |
| R1 | Recovery | Log ... T-022 / never mind | Request dropped | "Okay, I dropped that request. Nothing was changed." | Yes |
| N1 | Negative | Reassign it ... (new session) | Ask which tree | "Which tree should I use?" | Yes |
| N2 | Negative | Log T-014 again while active | FAILED | "already has an active inspection. Nothing was changed." | Yes |
| N3 | Negative | Reassign completed T-014 | FAILED, names COMPLETED | "Tree T-014 is COMPLETED ..." | Yes |
| N4 | Negative | Mark T-012 completed (OPEN) | FAILED, lists allowed moves | "Allowed next statuses: CANCELLED" | Yes |
| N5 | Negative | Mark T-999 completed | FAILED not found; chat continues | FAILED; next "Show the priority queue" succeeds | Yes |
| N6 | Edge | hi / book a crane | Help, then safe fallback | Help text; fallback ending "Nothing was changed." | Yes |
| P1 | Everyday wording | Transfer T-004 to Ravi since ... / I found a leaning trunk on T-030 ... / start work on t30 | Understood | SUCCESS each; "t30" is T-030 | Yes |

**Conversational quality.** Each behaviour the brief lists, with the test or transcript that shows it:

| Behaviour | Evidence |
|---|---|
| Handles an ambiguous request | N1: "Reassign it to Priya" with no tree yet asks "Which tree should I use?" |
| Asks an appropriate clarification question | M1 asks only for the missing reason; M2 asks location, severity and finding one at a time |
| Keeps context across turns | S4 and S5: "Mark it in progress" and "Show history for that" use T-014 from earlier turns |
| Does not ask again for information already given | M2: tree id given in turn 1 is never asked again; a bare answer fills only the slot that was asked |
| Responds properly when it cannot help | N6: "book a crane" gets a fallback that says nothing was changed; a work order stays PENDING_APPROVAL; an unknown tree is FAILED |

**NLU evaluation** (`python scripts/nlu_eval.py`, `evidence/nlu-eval.txt`). A
labelled set of 72 messages (`tests/data/nlu_eval.jsonl`) covers all 13 intents
in everyday wording ("transfer T-004 to Ravi since...", "T-003 is done", "I found
a leaning trunk on T-030 at MG Road, high severity", "top 5 priorities") and 89
labelled slots. The parser before the phrasing-coverage change scored 65.3%
intent accuracy and 70.8% slot accuracy on it; the current parser scores 100%
on both. Some of these messages were written while the patterns were extended,
so this is a development set, not a blind test: it shows the coverage gained and
guards against regressions, not accuracy on unseen phrasing.

| Intent group | Before | After |
|---|---|---|
| Status change (done, close, start work, fixed) | 4 of 10 | 10 of 10 |
| Reassign (assign, transfer, give, hand over) | 4 of 7 | 7 of 7 |
| Log inspection in free wording | 6 of 10 | 10 of 10 |
| History ("why was ... reassigned?") | 2 of 5 | 5 of 5 |
| Score question and small talk | 0 of 6 | 6 of 6 |

**API walkthrough** (`evidence/api-walkthrough.txt`): all seven endpoints return
the expected codes, plus one 404 (unknown tree), one 409 (disallowed status
move) and one 422 (missing fields).

**BITS Prayogshala.** On 11 Dec 2026 we cloned `main` into a Prayogshala
JupyterLab workspace (Python 3.12), installed `requirements.txt` and
`requirements-ui.txt`, and ran the suite, the seed, the API and the Streamlit
UI there. All 324 tests passed in 1.45 s; the seed created the 12 demo
inspections; uvicorn served `/chat` and `/queue` with 200 responses; and the UI,
opened through the JupyterLab proxy on port 8501, answered "How many trees are
there?" and the T-014 reassignment from the demo. The full screenshots are in
`evidence/screenshots/prayogshala-*.png`.

![BITS Prayogshala run: tests, seed and API server, Streamlit start, and the UI answering through the proxy.](figures/prayogshala.png)

## 9. Limitations

* The NLU is rule-based. It reads `T-014`, `t14` and `tree 14`, and its 100%
  score is on a development set; phrasing outside the patterns still falls back
  to a help message, and one message carries one request.
* Exposure is inferred from a short list of place words; other places default
  to the tool's LOW exposure unless the user states it.
* Work orders are simulated or wait for approval; no approval step or real
  dispatch exists yet.
* No authentication or roles; anyone can reassign work.
* A single SQLite file suits one office, not many concurrent writers.
* English only; no spelling correction.

## 10. Phase II extension

* Retrieval-augmented answers over the city's tree-maintenance guidelines, so
  the assistant can explain *why* a finding is critical and what the standard
  remedy is.
* An approval-gated work-order tool: supervisors approve PENDING_APPROVAL orders
  in the chat, with the approval recorded.
* An LLM fallback for intent detection when the rule-based parser is unsure,
  keeping the tool layer and its honest status labels unchanged.

## 11. Contribution matrix

Full matrix with files, functions, commits, challenges and authorship notes: `CONTRIBUTIONS.md`.

| Member | Registration No. | Technical contribution | Video timestamp | Demonstrated component | Repository evidence |
|---|---|---|---|---|---|
| S Harish Sankaranarayanan | 2025aa05227 | M4: contracts, tool layer, REST API, UI | 00:00–01:20, 02:30–03:30, 13:30–22:10 | Architecture; live chat demo; challenge and fix; tool layer and `run_tool` | `app/contracts.py`, `app/tools/registry.py`, `app/api/routes.py`, `ui/`; PR #1, #5, #6, #11–#14 |
| Naveen Kaviraj A. | 2025aa05031 | M1: data layer | 03:30–07:30, 24:45–26:00 | Schema and repository; `seed.py --reset` run; `pytest` run | `app/db/schema.py`, `app/db/repository.py`, `scripts/seed.py`; PR #2, #10 |
| Shanmugasundaram M. | 2025aa05346 | M2: priority and reassignment services | 07:30–11:30, 26:00–27:00 | Score formula, queue order, status rules; challenge and fix; limits | `app/services/priority.py`, `app/services/reassignment.py`; PR #3, #8 |
| Vinothini A. | 2025ab05176 | M3: conversation manager | 01:20–02:30, 11:30–13:30, 22:10–24:45 | NLU and dialogue state; REST API 404 in Swagger; UI tour | `app/chat/nlu.py`, `app/chat/dialogue.py`, `app/chat/responses.py`; PR #4, #9 |

## 12. Reproduction

```bash
git clone https://github.com/HarishSankaranarayanan/CRB-Group-43-A1.git
cd CRB-Group-43-A1
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-ui.txt
python -m pytest -q                                  # 324 passed
python scripts/nlu_eval.py                           # NLU accuracy on the labelled set
python scripts/seed.py --reset
uvicorn app.main:app --host 127.0.0.1 --port 8000    # API docs at /docs
streamlit run ui/streamlit_app.py                    # second terminal
python scripts/chat_transcripts.py > evidence/chat-transcripts.txt
python scripts/api_walkthrough.py > evidence/api-walkthrough.txt
```

Python 3.10 or newer; no API keys; optional `DATABASE_PATH` in `.env.example`.

**Reproducibility details.** No machine-learning model, quantization or
inference framework is used: intent and slot handling is rule-based, so the
same input always gives the same output. Library versions are pinned in
`requirements.txt` (FastAPI 0.115.12, uvicorn 0.34.2, Pydantic 2.11.4,
pytest 8.3.5, httpx 0.28.1); the UI was run with Streamlit 1.68.0. The suite
passed on Python 3.12 (BITS Prayogshala), 3.13 (Linux and macOS) and 3.10
(Windows). Evidence files are regenerated with the commands above on a freshly
seeded database; NLU metrics come from one deterministic run of
`scripts/nlu_eval.py`.

## 13. Links and references

* Repository: <https://github.com/HarishSankaranarayanan/CRB-Group-43-A1>, tag `assignment-1`
* Video: [Group 43 recording (Microsoft Stream)](https://wilpbitspilaniacin0-my.sharepoint.com/:v:/g/personal/2025aa05031_wilp_bits-pilani_ac_in/IQA1XkJ7QnVfRpsyBf16mpyeATpY-0vdL00aT1s06i8X6LA?nav=eyJyZWZlcnJhbEluZm8iOnsicmVmZXJyYWxBcHAiOiJPbmVEcml2ZUZvckJ1c2luZXNzIiwicmVmZXJyYWxBcHBQbGF0Zm9ybSI6IldlYiIsInJlZmVycmFsTW9kZSI6InZpZXciLCJyZWZlcnJhbFZpZXciOiJNeUZpbGVzTGlua0NvcHkifX0&e=DwQ5of), also in `STREAM_LINK.txt`
* FastAPI documentation: <https://fastapi.tiangolo.com>
* SQLite partial indexes: <https://www.sqlite.org/partialindex.html>
* Pydantic: <https://docs.pydantic.dev>
* Streamlit chat elements: <https://docs.streamlit.io/develop/api-reference/chat>
* pytest: <https://docs.pytest.org>

## 14. AI assistance disclosure

**S Harish Sankaranarayanan (M4: contracts, tool layer, API, UI).** I used an AI coding assistant inside the repository to help draft parts of the code, tests and documentation for my module and for the integration pull requests (PR #1, #5, #6, #11, #12 and the phrasing-coverage PR), working from the prompts and fixed interfaces in our team plan. I reviewed every change, made the design decisions (the `run_tool` error types, the `to_response` HTTP mapping, Streamlit instead of Chainlit), ran the full test suite before each merge, and can explain and re-run all of it.

**Naveen Kaviraj A. (M1: data layer).** I took AI assistance for parts of the code and tests of the data layer (PR #2 and PR #10: schema, repository, seed script, the `get_inspection` fix and the quick-action tree ids), working from the prompts and interfaces in our team plan. I reviewed the output, ran `python -m pytest -q` before each commit, produced the test evidence on my own machine, and can explain and re-run the schema, the partial unique index, the repository functions and the seed script.

**Shanmugasundaram M. (M2: priority and reassignment services).** The code for my module (PR #3 and PR #8) was drafted with AI assistance from the prompts in our team plan while I was unavailable (see `CONTRIBUTIONS.md`, note 1). I reviewed it, ran the tests, and can explain and re-run `score_inspection`, `get_queue`, `ALLOWED_MOVES`, `reassign` and `change_status`.

**Vinothini A. (M3: conversation manager).** I used GitHub Copilot to help draft parts of the code and tests of the conversation manager (PR #4 and PR #9: `nlu.py`, `dialogue.py`, `responses.py` and their tests), working from the Phase 4 prompts and fixed interfaces in our team plan. I reviewed the output, fixed the parser and clarification failures I found, ran `python -m pytest -q` before committing, and can explain and re-run intent detection, slot filling, dialogue state and recovery.
