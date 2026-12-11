"""Replay the report's chat scenarios against a RUNNING API and print transcripts.

Start fresh first:   python scripts/seed.py --reset
                     uvicorn app.main:app --host 127.0.0.1 --port 8000
Then run:            python scripts/chat_transcripts.py > evidence/chat-transcripts.txt

Each scenario uses its own chat session (POST /chat), so multi-turn context is
shown exactly as a user would see it. Every reply is printed with the status
label from state["last_result"].
"""
import os
import sys
from datetime import datetime

import httpx

BASE_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")

# (id, title, messages). Run in this order on freshly seeded data.
SCENARIOS = [
    ("UC1-UC6", "Main use cases in one conversation (log, queue, reassign, status, history, work order)", [
        "Log CRITICAL inspection for T-014 in Sector 7 near the school, finding: cracked branch over the footpath",
        "Show the priority queue",
        "Reassign T-014 to Priya because Arun moved to storm duty",
        "Mark it in progress",
        "Show history for that",
        "Create a work order for that",
    ]),
    ("M1", "Multi-turn: a missing reason is asked for and the tree from turn 1 is reused", [
        "Reassign T-002 to Arun",
        "because the crew changed",
    ]),
    ("M2", "Multi-turn: bare answers fill the slot that was asked", [
        "Log a new inspection for T-021",
        "Park Lane garden",
        "medium",
        "dead branch",
    ]),
    ("R1", "Graceful recovery: the user abandons a half-finished request", [
        "Log a new inspection for T-022",
        "never mind",
        "Show the priority queue",
    ]),
    ("N1", "Negative: 'it' with no earlier tree in this session", [
        "Reassign it to Ravi because extra hands needed",
    ]),
    ("N2", "Negative: a second active inspection for the same tree", [
        "Log CRITICAL inspection for T-014 in Sector 7, finding: second crack",
    ]),
    ("N3", "Negative: a completed inspection cannot be reassigned", [
        "Mark T-014 completed",
        "Reassign T-014 to Ravi because extra hands needed",
    ]),
    ("N4", "Negative: a status jump the state machine does not allow", [
        "Mark T-012 completed",
    ]),
    ("N5", "Negative: unknown tree; the conversation keeps working", [
        "Mark T-999 completed",
        "Show the priority queue",
    ]),
    ("Q1", "Read-only questions: counts, a filter, one tree", [
        "How many trees are there?",
        "Which trees are critical?",
        "Tell me about T-002",
    ]),
    ("P1", "Varied phrasing: the same tasks in everyday words", [
        "Show me the top 5 priorities",
        "Transfer T-004 to Ravi since Arun is on leave",
        "I found a leaning trunk on T-030 at MG Road, high severity",
        "assign it to Priya because she covers MG Road",
        "start work on t30",
        "why was T-004 reassigned?",
        "how is the score calculated?",
        "thanks",
    ]),
    ("N6", "Edge: greeting and an unsupported request", [
        "hi",
        "book a crane",
    ]),
]


def main() -> int:
    try:
        client = httpx.Client(base_url=BASE_URL, timeout=10)
        client.get("/")
    except httpx.ConnectError:
        print(f"Cannot reach {BASE_URL}. Start the API first: "
              "uvicorn app.main:app --host 127.0.0.1 --port 8000")
        return 1

    print("Chat transcripts: Group 43 urban-tree coordinator")
    print(f"Generated {datetime.now():%Y-%m-%d %H:%M} against {BASE_URL} (POST /chat)")
    for scenario_id, title, messages in SCENARIOS:
        print(f"\n{'=' * 78}\n{scenario_id}: {title}\n{'=' * 78}")
        session_id = None
        for message in messages:
            reply = client.post("/chat", json={"session_id": session_id, "message": message}).json()
            session_id = reply["session_id"]
            label = reply.get("state", {}).get("last_result")
            print(f"\nUser: {message}")
            print(f"Bot [{label}]: " + reply["reply"].replace("\n", "\n    "))
    return 0


if __name__ == "__main__":
    sys.exit(main())
