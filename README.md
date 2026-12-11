# Urban-tree inspection and remediation-priority coordinator

BITS Pilani WILP · Conversational AI · Assignment 1 Phase I · **Group 43**

A task-oriented conversational assistant for city tree inspections. Arborists
log findings in plain English; the assistant scores each finding, ranks the
work queue, moves work between crews **with a recorded reason**, tracks status,
and requests work orders. Every action reports an honest status:
`SUCCESS`, `SIMULATED`, `FAILED` or `PENDING_APPROVAL`.

| Member | ID | Module |
|---|---|---|
| S Harish Sankaranarayanan (coordinator) | 2025aa05227 | Contracts, tool layer, REST API, Streamlit UI |
| Naveen Kaviraj A. | 2025aa05031 | Data layer: schema, repository, seed data |
| Shanmugasundaram M. | 2025aa05346 | Services: priority scoring, queue, reassignment rules |
| Vinothini A. | 2025ab05176 | Conversation manager: NLU, dialogue state, replies |

## Architecture

```text
 Streamlit UI (ui/)        Swagger /docs, curl
          \                    /
           v                  v
        FastAPI  app/api/routes.py   (POST /chat, REST endpoints)
           |                   \
           v                    v
  Chat  app/chat/           Tool layer  app/tools/registry.py
  nlu -> dialogue -> responses   run_tool(name, args) -> ToolResult
           \___________________/   (never raises; maps errors to FAILED)
                     |
                     v
        Services  app/services/   priority.py, reassignment.py
                     |
                     v
        Repository  app/db/repository.py  ->  SQLite (DATABASE_PATH)
```

* The chat and the REST API both call **one** entry point, `run_tool`, so they
  always behave the same.
* The dialogue state (intent, slots, last tree, last result) is stored per
  session in SQLite, so "it" and "that" work across messages.
* Business rules live in the services, not in the database or the chat.
* `app/contracts.py` holds the shared types: `ExecutionStatus`, `ToolResult`,
  `NotFound`, `RuleViolation`, and the allowed severities, exposures and statuses.

## Requirements

* Python 3.10 or newer
* No API keys or secrets. Optional settings are in `.env.example`
  (`DATABASE_PATH` defaults to `urban_trees.db`).

## Install

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1     Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt            # API, chat and tests
pip install -r requirements-ui.txt         # optional: adds the Streamlit UI
```

## Run

```bash
python scripts/seed.py --reset                          # fresh database with 12 demo trees
uvicorn app.main:app --host 127.0.0.1 --port 8000       # API; docs at http://127.0.0.1:8000/docs
streamlit run ui/streamlit_app.py                       # second terminal; UI at http://localhost:8501
```

Try in the chat: `How many trees are there?`, `Which trees are critical?`, `Tell me about T-001`, then `Log CRITICAL inspection for T-014 in Sector 7 near the school,
finding: cracked branch over the footpath`, then `Show the priority queue`,
`Reassign it to Priya because Arun moved to storm duty`, `Mark it in progress`,
`Show history for that`, `Create a work order for that`. Type `help` for more,
or `never mind` to drop a half-finished request. Tree ids look like `T-014`.

## REST endpoints

| Method and path | Tool | Success code |
|---|---|---|
| `POST /inspections` | `create_inspection` | 201 |
| `GET /queue?limit=3` | `get_queue` | 200 |
| `PATCH /inspections/{tree_id}/reassign` | `reassign_inspection` | 200 |
| `PATCH /inspections/{tree_id}/status` | `update_status` | 200 |
| `GET /inspections/{tree_id}/history` | `get_history` | 200 |
| `POST /work-orders` | `create_work_order` | 200 (`PENDING_APPROVAL` or `SIMULATED`) |
| `POST /chat` | conversation manager (also answers "how many trees" and "tell me about T-001" with the read-only tools `get_overview` and `get_tree`) | 200 |

Failures return `{"status": "FAILED", "message": "... Nothing was changed.", "data": {"error": ...}}`
with 404 (not found), 409 (rule violation), 422 (missing details) or 500.

## Test

```bash
python -m pytest -q        # 324 tests; each uses its own temporary database
```

## Reproduce the evidence

With the API running on freshly seeded data:

```bash
python -m pytest -q > evidence/test-results.txt
python scripts/chat_transcripts.py > evidence/chat-transcripts.txt
python scripts/api_walkthrough.py > evidence/api-walkthrough.txt
python scripts/nlu_eval.py > evidence/nlu-eval.txt      # no server needed
```

## Run on BITS Prayogshala

```bash
git clone https://github.com/HarishSankaranarayanan/CRB-Group-43-A1.git
cd CRB-Group-43-A1 && python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q
python scripts/seed.py --reset
uvicorn app.main:app --host 127.0.0.1 --port 8000 &
python scripts/api_walkthrough.py
pip install -r requirements-ui.txt
streamlit run ui/streamlit_app.py    # open it through the JupyterLab proxy: <lab URL>/proxy/8501/
```

Screenshots of this run are in `evidence/screenshots/prayogshala-*.png`.

## Expected input and output

Type requests in plain English, in the Streamlit chat or with `POST /chat`:

| Input | Output |
|---|---|
| `How many trees are there?` | `[SUCCESS]` counts by severity and status, and which tree to fix first |
| `Log CRITICAL inspection for T-014 in Sector 7 near the school, finding: cracked branch` | `[SUCCESS]` saved with score 50 and its rank in the queue |
| `Reassign T-014 to Priya because Arun moved to storm duty` | `[SUCCESS]` new owner and the reason, kept in the history |
| `Mark T-014 completed` (while it is still OPEN) | `[FAILED]` with the allowed next statuses; nothing changed |
| `Create a work order for T-001` | `[PENDING_APPROVAL]` (critical) or `[SIMULATED]`; never SUCCESS |

More in `evidence/chat-transcripts.txt`.

## Limitations

Rule-based NLU (phrasing outside the patterns gets a help message; one request
per message), exposure inferred from a short list of place words, simulated
work orders with no approval step yet, no login or roles, one SQLite file,
English only. Details and the Phase II plan are in the report, sections 9 and 10.

## Team ownership

Each member owns one module (table at the top). Files, functions, commits,
video timestamps and the challenge each member solved are in `CONTRIBUTIONS.md`.

## Repository layout

```text
app/contracts.py, app/config.py   shared types and settings
app/db/                           schema and repository (SQLite)
app/services/                     priority and reassignment rules
app/tools/registry.py             run_tool and the eight tools
app/chat/                         nlu, dialogue, responses
app/api/routes.py, app/main.py    FastAPI app
ui/                               Streamlit client (talks to the API over HTTP)
scripts/                          seed, API walkthrough, chat transcripts
tests/                            324 pytest tests (labelled NLU set in tests/data/)
evidence/                         test output, transcripts, screenshots
report/                           technical report (Markdown and PDF)
```

## Links

* Repository: https://github.com/HarishSankaranarayanan/CRB-Group-43-A1 (tag `assignment-1`)
* Video: [Group 43 recording (Microsoft Stream)](https://wilpbitspilaniacin0-my.sharepoint.com/:v:/g/personal/2025aa05031_wilp_bits-pilani_ac_in/IQA1XkJ7QnVfRpsyBf16mpyeATpY-0vdL00aT1s06i8X6LA?nav=eyJyZWZlcnJhbEluZm8iOnsicmVmZXJyYWxBcHAiOiJPbmVEcml2ZUZvckJ1c2luZXNzIiwicmVmZXJyYWxBcHBQbGF0Zm9ybSI6IldlYiIsInJlZmVycmFsTW9kZSI6InZpZXciLCJyZWZlcnJhbFZpZXciOiJNeUZpbGVzTGlua0NvcHkifX0&e=DwQ5of) (BITS sign-in; also in `STREAM_LINK.txt`)
* Contribution matrix: `CONTRIBUTIONS.md`

## AI assistance

An AI coding assistant was used to draft parts of the code, tests and
documentation from the team's own design and prompts. Every change was
reviewed, run and tested before it was committed. One paragraph per member is in
`CONTRIBUTIONS.md` ("AI assistance").
