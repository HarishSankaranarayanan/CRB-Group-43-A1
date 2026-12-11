# Individual contribution matrix: Group 43

Built from the Git history of `main` (merged pull requests #1 to #12 and the
phrasing-coverage pull request). Video times are minutes:seconds from the start of
the recording (27:00 in all).

| Member | Module (owner) | Files and key functions | Pull requests and commits | Video | Challenge and fix |
|---|---|---|---|---|---|
| **S Harish Sankaranarayanan** 2025aa05227 | M4: contracts, tool layer, REST API, UI, integration | `app/contracts.py` (`ExecutionStatus`, `ToolResult`, `NotFound`, `RuleViolation`), `app/config.py` (`get_database_path`), `tests/conftest.py`; `app/tools/registry.py` (`run_tool`, six tools); `app/api/routes.py` (`to_response`, endpoints), `app/main.py` (lifespan); `ui/streamlit_app.py`; `scripts/api_walkthrough.py`, `scripts/chat_transcripts.py` | PR #1 (`8e0529d`, `60220c4`, `62c9a8f`); PR #5 (`bac370b`, `ae557b5`, `a6b324e`); PR #6 (`af5af6c`, `f399145`, `b639e74`, `6ffb01f`); UI update `ce4c72e` (see note 1); PR #11 final fix; PR #12 first-time-user help; phrasing-coverage PR | 00:00–01:20, 02:30–03:30, 13:30–22:10 | Prompts 3.2 and 3.5 disagreed on reassigning a COMPLETED inspection (`not_found` vs `rule_violation`). The tool falls back to the latest inspection so the service refuses it and names the status. |
| **Naveen Kaviraj A.** 2025aa05031 | M1: data layer | `app/db/schema.py` (4 tables, CHECK constraints, partial unique index `uq_inspections_active_tree`); `app/db/repository.py` (`create_inspection`, `get_active_inspection`, `apply_reassignment`, `save_session`, ...); `scripts/seed.py`; `ui/quick_actions.py`; tests `test_repository.py`, `test_seed.py`, `test_quick_actions.py` | PR #2 (`0d3b4a6`); PR #10 (`a17a3a2`, `88e93dd`, `0a7ff1e`, `f99ee5c`) | 03:30–07:30, 24:45–26:00 | `get_inspection` raised `NotFound` while the agreed interface said it returns `None`; fixed to match the contract and added a test. |
| **Shanmugasundaram M.** 2025aa05346 | M2: priority and reassignment services | `app/services/priority.py` (`score_inspection`, `get_queue`, rank and `days_open`); `app/services/reassignment.py` (`ALLOWED_MOVES`, `reassign`, `change_status`); `app/chat/responses.py` duplicate check; tests `test_priority.py`, `test_reassignment.py` | PR #3 (`089e514`, `5f995fc`); PR #8 (`3040e72`, `08be1ee`) (see note 1) | 07:30–11:30, 26:00–27:00 | Queue replies printed every line twice because the tool message and the reply formatter both listed items; the formatter now adds a listing or prefix only when the message lacks it. |
| **Vinothini A.** 2025ab05176 | M3: conversation manager | `app/chat/nlu.py` (`detect_intent`, `extract_slots`, exposure from place words); `app/chat/dialogue.py` (`handle_message`, clarifying questions, reset, help); `app/chat/responses.py` (`format_tool_result`); tests `test_nlu.py`, `test_dialogue.py`, `test_dialogue_recovery.py`, `test_chat_end_to_end.py` | PR #4 (`c68962b`, `8c51a44`, `aa81da6`, `7d1e98e`, `4d70b99`); PR #9 (`7a668dd`, `1bce334`); original draft (`343a5d5`, `956f20b`, `ecc28a3`) | 01:20–02:30, 11:30–13:30, 22:10–24:45 | A bare answer to a clarifying question ("Lake View Road") did not fill the slot, so the bot repeated the question; the dialogue now fills the slot it just asked about. |

## Video evidence (course template)

| Member | Registration No. | Technical contribution | Video timestamp | Demonstrated component | Repository evidence |
|---|---|---|---|---|---|
| S Harish Sankaranarayanan | 2025aa05227 | M4: contracts, tool layer, REST API, UI | 00:00–01:20, 02:30–03:30, 13:30–22:10 | Architecture; live chat demo; challenge and fix; tool layer and `run_tool` | `app/contracts.py`, `app/tools/registry.py`, `app/api/routes.py`, `ui/`; PR #1, #5, #6, #11–#14 |
| Naveen Kaviraj A. | 2025aa05031 | M1: data layer | 03:30–07:30, 24:45–26:00 | Schema and repository; `seed.py --reset` run; `pytest` run | `app/db/schema.py`, `app/db/repository.py`, `scripts/seed.py`; PR #2, #10 |
| Shanmugasundaram M. | 2025aa05346 | M2: priority and reassignment services | 07:30–11:30, 26:00–27:00 | Score formula, queue order, status rules; challenge and fix; limits | `app/services/priority.py`, `app/services/reassignment.py`; PR #3, #8 |
| Vinothini A. | 2025ab05176 | M3: conversation manager | 01:20–02:30, 11:30–13:30, 22:10–24:45 | NLU and dialogue state; REST API 404 in Swagger; UI tour | `app/chat/nlu.py`, `app/chat/dialogue.py`, `app/chat/responses.py`; PR #4, #9 |

## Authorship notes

The table shows the module each member owns and explains in the video. Where a
commit's account and its author differ, we record it here so the matrix matches
the code.

1. **PR #3 (`089e514`, `5f995fc`), PR #8 (`3040e72`, `08be1ee`) and the UI
   commit `ce4c72e`** were committed from Shanmugasundaram's account but prepared
   by S Harish Sankaranarayanan, with AI assistance, while Shanmugasundaram was
   unavailable. Shanmugasundaram reviewed PR #3 and PR #8 and presents them in
   the video; the UI commit is part of M4.
2. **PR #11, PR #12 and the phrasing-coverage PR** (by S Harish
   Sankaranarayanan) also touched other modules, with each owner informed:
   `ui/quick_actions.py` (M1), refusal wording in `app/services/reassignment.py`
   (M2), and new intents, phrasings and replies in `app/chat/nlu.py` and
   `app/chat/dialogue.py` (M3).
3. Vinothini's original draft (`ecc28a3`, 6 Dec) was replaced by the layered
   design; `app/database.py` and the old `/chat` were removed in PR #6.

## AI assistance

**S Harish Sankaranarayanan (M4: contracts, tool layer, API, UI).** I used an AI coding assistant inside the repository to help draft parts of the code, tests and documentation for my module and for the integration pull requests (PR #1, #5, #6, #11, #12 and the phrasing-coverage PR), working from the prompts and fixed interfaces in our team plan. I reviewed every change, made the design decisions (the `run_tool` error types, the `to_response` HTTP mapping, Streamlit instead of Chainlit), ran the full test suite before each merge, and can explain and re-run all of it.

**Naveen Kaviraj A. (M1: data layer).** I took AI assistance for parts of the code and tests of the data layer (PR #2 and PR #10: schema, repository, seed script, the `get_inspection` fix and the quick-action tree ids), working from the prompts and interfaces in our team plan. I reviewed the output, ran `python -m pytest -q` before each commit, produced the test evidence on my own machine, and can explain and re-run the schema, the partial unique index, the repository functions and the seed script.

**Shanmugasundaram M. (M2: priority and reassignment services).** The code for my module (PR #3 and PR #8) was drafted with AI assistance from the prompts in our team plan while I was unavailable (see note 1). I reviewed it, ran the tests, and can explain and re-run `score_inspection`, `get_queue`, `ALLOWED_MOVES`, `reassign` and `change_status`.

**Vinothini A. (M3: conversation manager).** I used GitHub Copilot to help draft parts of the code and tests of the conversation manager (PR #4 and PR #9: `nlu.py`, `dialogue.py`, `responses.py` and their tests), working from the Phase 4 prompts and fixed interfaces in our team plan. I reviewed the output, fixed the parser and clarification failures I found, ran `python -m pytest -q` before committing, and can explain and re-run intent detection, slot filling, dialogue state and recovery.

## Declaration

We declare that the contributions above are accurate, the evidence is
authentic, AI assistance is disclosed above, and every member can
explain and reproduce the module they own.

| Member | Registration No. | Owned source files / tasks | Commit IDs / evidence | Signature / date |
|---|---|---|---|---|
| S Harish Sankaranarayanan (coordinator) | 2025aa05227 | `app/contracts.py`, `app/config.py`, `app/tools/registry.py`, `app/api/`, `app/main.py`, `ui/`, integration | PR #1 `18cc0a7`, #5 `5cb1635`, #6 `097a221`, #11 `f42a310`, #12 `d7717b1`, #13 `f78a146`, #14 `b2eb2c2` | S Harish Sankaranarayanan, 11 Dec 2026 |
| Naveen Kaviraj A. | 2025aa05031 | `app/db/schema.py`, `app/db/repository.py`, `scripts/seed.py`, test evidence | PR #2 `f17976c`, #10 `f39e90d` | Naveen Kaviraj A., 11 Dec 2026 |
| Shanmugasundaram M. | 2025aa05346 | `app/services/priority.py`, `app/services/reassignment.py` | PR #3 `ace3f9d`, #8 `7040c1c` (see note 1) | Shanmugasundaram M., 11 Dec 2026 |
| Vinothini A. | 2025ab05176 | `app/chat/nlu.py`, `app/chat/dialogue.py`, `app/chat/responses.py` | PR #4 `3c4d056`, #9 `1a0f1e0`; draft `ecc28a3` | Vinothini A., 11 Dec 2026 |