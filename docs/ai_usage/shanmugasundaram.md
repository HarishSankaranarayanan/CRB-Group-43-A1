# AI assistance disclosure: Shanmugasundaram M. (M2, services)

## Phase 2: priority and reassignment services (PR #3, `089e514`, `5f995fc`)
The code was drafted by S Harish Sankaranarayanan with an AI coding assistant,
from the plan's prompts 2.1 to 2.4, while I was unavailable, and committed from
my account (see `CONTRIBUTIONS.md`, note 1).
[Shanmugasundaram to confirm: reviewed it and can explain `score_inspection`,
`get_queue`, `ALLOWED_MOVES`, `reassign` and `change_status`.]

## Phase 6: queue rank and reply duplicates (PR #8, `3040e72`, `08be1ee`)
Prepared by S Harish Sankaranarayanan with an AI coding assistant from section 3
of the team plan while I was out of office.
[Shanmugasundaram to confirm: reviewed it, ran the tests and committed it.]

1. `get_queue` adds `rank` and `days_open` to each item. The rank is assigned
   after sorting, so it matches the order users see.
2. `responses.py` adds a prefix or a listing only when the tool message does not
   already contain it, which removed duplicated queue and history lines.
