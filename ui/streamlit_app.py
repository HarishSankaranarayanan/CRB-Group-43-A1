"""Streamlit chat UI (M4): a thin client of the FastAPI app.

It talks to the API over HTTP only (POST /chat, GET /queue). It never imports
the chat, tool or database code, so every action still goes through the same
path: UI -> FastAPI -> run_tool -> services -> SQLite.

Run (two terminals, from the repo root):
    uvicorn app.main:app --host 127.0.0.1 --port 8000
    streamlit run ui/streamlit_app.py
"""
import os

import requests
import streamlit as st

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")

# Colour for each tool status, plus the two non-tool outcomes of a chat turn.
BADGES = {
    "SUCCESS": ("green", "SUCCESS"),
    "SIMULATED": ("blue", "SIMULATED"),
    "PENDING_APPROVAL": ("orange", "PENDING APPROVAL"),
    "FAILED": ("red", "FAILED"),
    "clarification": ("gray", "NEEDS DETAIL"),
    "asked_for_tree": ("gray", "NEEDS DETAIL"),
    "fallback": ("gray", "NOT UNDERSTOOD"),
}

# Phrasings the current NLU understands (tree ids must look like T-014).
EXAMPLES = [
    "Log CRITICAL inspection for T-014 in Sector 7 near the school, finding: cracked branch over the footpath",
    "Show the priority queue",
    "Reassign T-014 to Priya because Arun moved to storm duty",
    "Mark it in progress",
    "Show history for that",
    "Create a work order for that",
    "Mark T-014 completed",
    "Reassign T-014 to Ravi because extra hands needed",
]


def api(method: str, path: str, **kwargs):
    """Call the API. Returns (json, error_text); error_text is None on success."""
    try:
        response = requests.request(method, f"{API_URL}{path}", timeout=10, **kwargs)
        return response.json(), None
    except requests.ConnectionError:
        return None, (f"Cannot reach the API at {API_URL}. Start it first: "
                      "uvicorn app.main:app --host 127.0.0.1 --port 8000")
    except (requests.RequestException, ValueError) as error:
        return None, f"API call failed: {error}"


def badge(status):
    """Small coloured label for a status, e.g. :green-badge[SUCCESS]."""
    if status in BADGES:
        colour, label = BADGES[status]
        st.markdown(f":{colour}-badge[{label}]")


def send(message: str):
    """Send one chat turn and store both sides in the session history."""
    st.session_state.history.append({"role": "user", "text": message})
    data, error = api("POST", "/chat", json={
        "message": message, "session_id": st.session_state.session_id})
    if error:
        st.session_state.history.append({"role": "assistant", "text": error, "status": "FAILED"})
        return
    st.session_state.session_id = data["session_id"]
    st.session_state.history.append({
        "role": "assistant",
        "text": data["reply"],
        "status": data.get("state", {}).get("last_result"),
    })


def show_queue():
    """Right-hand panel: live priority queue from GET /queue."""
    st.subheader("Priority queue")
    data, error = api("GET", "/queue", params={"limit": 10})
    if error:
        st.error(error)
        return
    items = data.get("data", {}).get("items", [])
    if not items:
        st.info("No active inspections. Seed demo data with: python scripts/seed.py")
        return
    st.dataframe(
        [{
            "Tree": i["tree_id"], "Severity": i["severity"], "Status": i["status"],
            "Owner": i.get("assigned_to") or "-", "Score": i["priority_score"],
            "Why": i["explanation"],
        } for i in items],
        hide_index=True, width="stretch",
    )


# ---------- page ----------
st.set_page_config(page_title="Urban-tree coordinator", page_icon="🌳", layout="wide")
st.title("🌳 Urban-tree inspection coordinator")
st.caption(f"Group 43 · chat client of the API at {API_URL} · API docs at {API_URL}/docs")

# st.session_state survives Streamlit's re-run of this script on every click.
if "history" not in st.session_state:
    st.session_state.history = []
    st.session_state.session_id = None

with st.sidebar:
    if st.button("New conversation"):
        st.session_state.history = []
        st.session_state.session_id = None
    st.caption(f"Session: {st.session_state.session_id or 'new'}")
    with st.expander("Example messages"):
        for example in EXAMPLES:
            st.code(example, language=None)

prompt = st.chat_input("Log an inspection, show the queue, reassign, update status...")
if prompt:
    send(prompt)   # before drawing, so the queue below already shows this turn's change

chat_column, queue_column = st.columns([3, 2], gap="large")
with chat_column:
    for turn in st.session_state.history:
        with st.chat_message(turn["role"], avatar="🧑‍🌾" if turn["role"] == "user" else "🌳"):
            if turn["role"] == "assistant":
                badge(turn.get("status"))
            st.text(turn["text"])   # st.text keeps the reply's line breaks exactly
with queue_column:
    show_queue()
