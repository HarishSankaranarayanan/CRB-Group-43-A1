# AI assistance disclosure: Naveen Kaviraj A. (M1, data layer)

## Phase 1: schema, repository and seed (PR #2, `0d3b4a6`)
[Naveen to complete: which assistant was used, the prompts (the plan's prompts
1.1 to 1.4 or your own), and what you changed after reviewing the output.]

## Phase 6: demo seed, interface fix, quick-action ids (PR #10)
* `a17a3a2` seed and `88e93dd` `get_inspection`: code from section 1 of the
  team's final-day plan, which was drafted with an AI coding assistant. I
  reviewed it, ran the tests and committed it.
* `0a7ff1e` quick-action tree ids (`ui/quick_actions.py` and its tests):
  [Naveen to complete: written by hand or with an assistant, and the prompt.]
* `f99ee5c` evidence: test output from my laptop
  (`evidence/test-results-local-naveen.txt`, macOS, Python 3.13) and the API
  walkthrough output.

## Verification
`python -m pytest -q` passed before each commit. I can explain the schema, the
partial unique index, the repository functions and the seed script.
