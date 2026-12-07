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
