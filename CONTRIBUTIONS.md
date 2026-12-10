# Individual contribution matrix: Group 43

Built from the Git history of `main` (merged pull requests #1 to #10 and the
final fix). Video timestamps are filled in after recording.

| Member | Module (owner) | Files and key functions | Pull requests and commits | Video | Challenge and fix |
|---|---|---|---|---|---|
| **S Harish Sankaranarayanan** 2025aa05227 | M4: contracts, tool layer, REST API, UI, integration | `app/contracts.py` (`ExecutionStatus`, `ToolResult`, `NotFound`, `RuleViolation`), `app/config.py` (`get_database_path`), `tests/conftest.py`; `app/tools/registry.py` (`run_tool`, six tools); `app/api/routes.py` (`to_response`, endpoints), `app/main.py` (lifespan); `ui/streamlit_app.py`; `scripts/api_walkthrough.py`, `scripts/chat_transcripts.py` | PR #1 (`8e0529d`, `60220c4`, `62c9a8f`); PR #5 (`bac370b`, `ae557b5`, `a6b324e`); PR #6 (`af5af6c`, `f399145`, `b639e74`, `6ffb01f`); UI update `ce4c72e` (see note 2); final fix PR | [hh:mm] | Prompts 3.2 and 3.5 disagreed on reassigning a COMPLETED inspection (`not_found` vs `rule_violation`). The tool falls back to the latest inspection so the service refuses it and names the status. |
| **Naveen Kaviraj A.** 2025aa05031 | M1: data layer | `app/db/schema.py` (4 tables, CHECK constraints, partial unique index `uq_inspections_active_tree`); `app/db/repository.py` (`create_inspection`, `get_active_inspection`, `apply_reassignment`, `save_session`, ...); `scripts/seed.py`; `ui/quick_actions.py`; tests `test_repository.py`, `test_seed.py`, `test_quick_actions.py` | PR #2 (`0d3b4a6`); PR #10 (`a17a3a2`, `88e93dd`, `0a7ff1e`, `f99ee5c`) | [hh:mm] | `get_inspection` raised `NotFound` while the agreed interface said it returns `None`; fixed to match the contract and added a test. |
| **Shanmugasundaram M.** 2025aa05346 | M2: priority and reassignment services | `app/services/priority.py` (`score_inspection`, `get_queue`, rank and `days_open`); `app/services/reassignment.py` (`ALLOWED_MOVES`, `reassign`, `change_status`); `app/chat/responses.py` duplicate check; tests `test_priority.py`, `test_reassignment.py` | PR #3 (`089e514`, `5f995fc`); PR #8 (`3040e72`, `08be1ee`) (see notes 1 and 3) | [hh:mm] | Queue replies printed every line twice because the tool message and the reply formatter both listed items; the formatter now adds a listing or prefix only when the message lacks it. |
| **Vinothini A.** 2025ab05176 | M3: conversation manager | `app/chat/nlu.py` (`detect_intent`, `extract_slots`, exposure from place words); `app/chat/dialogue.py` (`handle_message`, clarifying questions, reset, help); `app/chat/responses.py` (`format_tool_result`); tests `test_nlu.py`, `test_dialogue.py`, `test_dialogue_recovery.py`, `test_chat_end_to_end.py` | PR #4 (`c68962b`, `8c51a44`, `aa81da6`, `7d1e98e`, `4d70b99`); PR #9 (`7a668dd`, `1bce334`); original draft (`343a5d5`, `956f20b`, `ecc28a3`) | [hh:mm] | A bare answer to a clarifying question ("Lake View Road") did not fill the slot, so the bot repeated the question; the dialogue now fills the slot it just asked about. |

## Authorship notes

The table shows the module each member owns and explains in the video. Where a
commit's account and its author differ, we record it here so the matrix matches
the code.

1. **Phase 2 services (PR #3, `089e514`, `5f995fc`)** were committed from
   Shanmugasundaram's account. The code was drafted by S Harish
   Sankaranarayanan, with an AI coding assistant, while Shanmugasundaram was
   unavailable. [Shanmugasundaram to confirm: reviewed the code and can explain it.]
2. **UI update `ce4c72e`** (quick actions, queue metrics, history lookup,
   responsive layout) was pushed from Shanmugasundaram's account but written by
   S Harish Sankaranarayanan. The UI is part of M4.
3. **PR #8 (`3040e72`, `08be1ee`)** was prepared by S Harish Sankaranarayanan
   with an AI coding assistant from the team plan while Shanmugasundaram was out
   of office. [Shanmugasundaram to confirm: reviewed, ran the tests and committed it.]
4. **Final fix PR** (by S Harish Sankaranarayanan): the Log quick action skips
   only active tree ids and shows its id (adjusting Naveen's `ui/quick_actions.py`
   and one of its tests); refusals name the tree instead of an internal id
   (`app/services/reassignment.py`); new evidence, README, report and this file.
5. **First-time-user PR** (by S Harish Sankaranarayanan, after Naveen's UI
   review): read-only tools `get_overview` and `get_tree` (M4), and the matching
   intents and the unanswered-question reply in `app/chat/nlu.py` and
   `app/chat/dialogue.py`, which are in Vinothini's module (M3).
6. Vinothini's original draft (tag `assignment-1` on `ecc28a3`, 6 Dec) was
   replaced by the layered design; `app/database.py` and the old `/chat` were
   removed in PR #6.

## Declaration

We declare that the contributions above are accurate, the evidence is
authentic, AI assistance is disclosed in `docs/ai_usage/`, and every member can
explain and reproduce the module they own.

| Member | Institutional email | Signature and date |
|---|---|---|
| S Harish Sankaranarayanan | 2025aa05227@wilp.bits-pilani.ac.in | [sign] |
| Naveen Kaviraj A. | 2025aa05031@wilp.bits-pilani.ac.in | [sign] |
| Shanmugasundaram M. | 2025aa05346@wilp.bits-pilani.ac.in | [sign] |
| Vinothini A. | 2025ab05176@wilp.bits-pilani.ac.in | [sign] |
