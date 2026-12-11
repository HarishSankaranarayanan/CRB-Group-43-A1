# Evidence index

All files were generated from the code in this repository. Regenerate them with
the commands in the main README ("Reproduce the evidence").

| File | What it shows | How it was produced |
|---|---|---|
| `test-results.txt` | Full `pytest -q` run (324 passed) | `python -m pytest -q`, Linux, Python 3.13.18 |
| `test-results-local-naveen.txt` | Earlier full test run on a member's laptop (macOS, Python 3.13) | `python -m pytest -q` |
| `chat-transcripts.txt` | UC1-UC6, multi-turn M1-M2, recovery R1, negative N1-N6 and everyday phrasing P1 through `POST /chat` | `python scripts/chat_transcripts.py` on freshly seeded data |
| `nlu-eval.txt` | Intent accuracy, per-intent precision and recall, and slot accuracy on 72 labelled messages | `python scripts/nlu_eval.py` |
| `api-walkthrough.txt` | Every REST endpoint, plus one 404, one 409 and one 422 | `python scripts/api_walkthrough.py` |
| `screenshots/local-01-ui-welcome.png` | Streamlit UI on seeded data | local run |
| `screenshots/local-02-ui-use-cases.png` | Log, reassign, status, work order, history lookup | local run |
| `screenshots/local-03-ui-recovery-and-error.png` | "never mind" recovery and an unknown-tree error | local run |
| `screenshots/prayogshala-*.png` | BITS Prayogshala run on 11 Dec 2026: 01 tests (324 passed), 02 seed and API server, 03 Streamlit start, 04 first-visit UI, 05 reassignment, 06 "how many trees" | see README, "Run on BITS Prayogshala" |
