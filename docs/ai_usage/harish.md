# AI usage log: S Harish Sankaranarayanan (M4, tool layer)

Assistant: Claude Code (Claude Opus 5.5), run inside the cloned repository.
Prompts come from the team plan, tab "Implementation and prompts". I reviewed
every change, ran the checks myself, and can explain each function.

## Phase 3: tool layer (`feat/p3-tools-harish`)

Files: `app/tools/registry.py`, `tests/test_tools.py`, `tests/test_tools_end_to_end.py`.
Context block and the Phase 3 interface table were pasted first.

### Prompt 3.1: dispatcher, error mapping, create-inspection and queue tools
> Implement run_tool(name, args) -> ToolResult and two tools: create_inspection and
> get_queue. Write tests/test_tools.py using monkeypatch fakes. TOOLS maps a name to a
> function; run_tool never lets an exception escape. Unknown tool -> FAILED unknown_tool;
> missing args -> FAILED missing_args with the list; NotFound -> not_found; RuleViolation
> -> rule_violation with its message; anything else -> internal, logged, generic message.
> create_inspection: required tree_id, location, finding, severity; optional species,
> exposure (default LOW), assigned_to, notes; upper-case tree_id and severity; create,
> score, find rank in get_queue(100). get_queue: optional limit (default 3).

### Prompt 3.2: reassign, status and history tools
> Add reassign_inspection, update_status and get_history. Find by get_active_inspection
> (get_history uses get_latest_inspection); None -> not_found naming the tree.
> reassign_inspection default reassigned_by "chat user"; message has old owner, new
> owner and reason. update_status upper-cases status. get_history returns newest first
> with a count. Tests: success, not_found, rule_violation passed through, missing args.

### Prompt 3.3: work-order tool
> CRITICAL -> store PENDING_APPROVAL and return PENDING_APPROVAL ("waiting for supervisor
> approval, nothing sent"); otherwise store SIMULATED and return SIMULATED ("simulation,
> no real system contacted"). Never SUCCESS.

### Prompt 3.4: wording rules
> One parametrized test running every tool with valid and invalid args: FAILED says
> "nothing was changed", SIMULATED says "simulation", PENDING_APPROVAL says "approval",
> SUCCESS is not empty.

### Prompt 3.5: end-to-end (after Phases 1 and 2 merged)
> tests/test_tools_end_to_end.py on the real repository and services: T-100 CRITICAL/HIGH
> owner Arun -> queue first -> reassign to Priya -> IN_PROGRESS -> one history entry ->
> work order PENDING_APPROVAL -> COMPLETED -> reassign fails with rule_violation ->
> create_inspection for T-100 succeeds again.

### Decisions I made while reviewing the AI's output
- **Finished trees give rule_violation, not not_found.** After COMPLETED the tree has no
  active inspection, so a strict "active only" lookup would return not_found, but prompt
  3.5 expects rule_violation. reassign_inspection and update_status therefore fall back
  to the latest inspection and let the service explain why it cannot change.
  create_work_order stays strict (active only), as prompt 3.3 says.
- **Score is checked before saving.** create_inspection calls score_inspection first so
  a bad severity or exposure saves nothing.
- **Status text is normalised.** "in progress" and "in-progress" become IN_PROGRESS.
- **Blank values count as missing**, and `args=None` is treated as `{}`.

## Phase 5: API, wiring and chat UI
Prompts 5.1, 5.2 and 5.3 as written in the plan, plus one prompt of my own:
"Add a Streamlit chat UI that talks to the API over HTTP only, shows a status
badge per reply and the live priority queue."

Decisions taken during review:

1. **Request fields are Optional in the Pydantic models.** A missing field then
   reaches run_tool, which answers `missing_args` (HTTP 422) in our own
   {"status", "message", "data"} shape with "Nothing was changed.", instead
   of FastAPI's generic validation error.
2. **One mapping helper, `to_response`,** turns every ToolResult into HTTP:
   SUCCESS, SIMULATED and PENDING_APPROVAL give 200 (201 for a new
   inspection); FAILED gives 404, 409, 422 or 500 depending on `data["error"]`.
3. **Old draft removed.** Only the old `app/main.py` and `tests/test_api.py`
   imported `app/database.py`; both were rewritten, then it was deleted.
4. **Prompt 5.3's curl script became `scripts/api_walkthrough.py` (httpx).** curl JSON
   quoting differs between PowerShell and Linux; the Python script runs the
   same walk-through on Windows and on Prayogshala.
5. **Streamlit, not Chainlit:** installing Chainlit would have upgraded our
   pinned FastAPI (0.115 to 0.166) and uvicorn. The UI is a separate client
   with its own `requirements-ui.txt`, so the API install stays small.
6. **Integration issues found while testing the UI** (reported to owners):
   seed ids `SEED-001` are not recognised by the chat NLU (it reads only
   `T-<number>`), and a message whose tree id it cannot read silently reuses
   the previous tree; answering a clarifying question with a bare value
   ("Lake View Road") does not fill the slot.

## Phase 6: final fix
Drafted with Claude after a full review of `main`: the Log quick action skips
only active tree ids and shows its id; refusals name the tree instead of the
internal id; new evidence scripts and files (`scripts/chat_transcripts.py`);
README, `CONTRIBUTIONS.md` and the technical report rewritten for the final
design. I reviewed every change and ran the full test suite (237 passed).

## Phase 6: first-time-user help (after the first UI review)
Drafted with Claude after a teammate's question, "how many trees are
available?", got "Which tree should I use?". Added two read-only tools
(`get_overview`, `get_tree`), the matching intents in `app/chat/nlu.py` and
`app/chat/dialogue.py` (Vinothini's module; she was told about the change), a
clearer reply when a pending question is not answered, and a first-visit guide in
the UI (purpose line, three steps, Ask/Act buttons, label and score guides).
8 new tests; the full suite passed (245).
