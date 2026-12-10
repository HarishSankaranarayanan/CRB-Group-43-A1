"""Streamlit chat UI (M4): a thin client of the FastAPI app.

It talks to the API over HTTP only (POST /chat, GET /queue, GET history). It
never imports the chat, tool or database code, so every action still goes
through the same path: UI -> FastAPI -> run_tool -> services -> SQLite.

Run (two terminals, from the repo root):
    uvicorn app.main:app --host 127.0.0.1 --port 8000
    streamlit run ui/streamlit_app.py
"""
import os
from datetime import datetime

import requests
import streamlit as st

from quick_actions import next_demo_tree_id

API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")
START_HINT = "uvicorn app.main:app --host 127.0.0.1 --port 8000"

# How each chat outcome is shown: colour, label, and a short hint under it.
OUTCOMES = {
    "SUCCESS": ("green", "SUCCESS", "Done and saved."),
    "SIMULATED": ("blue", "SIMULATED", "Recorded only; no real system was contacted."),
    "PENDING_APPROVAL": ("orange", "PENDING APPROVAL", "Waiting for a supervisor; nothing was dispatched."),
    "FAILED": ("red", "FAILED", ""),   # the message itself already says "Nothing was changed."
    "clarification": ("violet", "NEEDS A DETAIL", "Answer the question to continue."),
    "asked_for_tree": ("violet", "NEEDS A DETAIL", "Answer the question to continue."),
    "fallback": ("gray", "NOT UNDERSTOOD", "Try one of the quick actions."),
    "help": ("gray", "HELP", ""),
    "reset": ("gray", "CANCELLED", "The half-finished request was dropped."),
}

SEVERITY_ICON = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢"}

# Quick actions: (button label, message sent). The first action inserts its
# tree id when clicked; the other phrasings are sent unchanged.
QUICK_ACTIONS = [
    ("Log CRITICAL {tree}", "Log CRITICAL inspection for {tree} in Sector 7 near the "
                                     "school, finding: cracked branch over the footpath"),
    ("Show the queue", "Show the priority queue"),
    ("Assign it to Priya", "Reassign it to Priya because she covers Sector 7"),
    ("Mark it in progress", "Mark it in progress"),
    ("Show its history", "Show history for that"),
    ("Request a work order", "Create a work order for that"),
]


# ---------- API helpers ----------

def api(method: str, path: str, **kwargs):
    """Call the API. Returns (json, error_text); error_text is None on success."""
    try:
        response = requests.request(method, f"{API_URL}{path}", timeout=10, **kwargs)
        return response.json(), None
    except requests.ConnectionError:
        return None, f"Cannot reach the API at {API_URL}. Start it first: {START_HINT}"
    except (requests.RequestException, ValueError) as error:
        return None, f"API call failed: {error}"


def send(message: str):
    """Send one chat turn and store both sides in the session history."""
    message = message.strip()
    if not message:
        return
    now = datetime.now().strftime("%H:%M")
    st.session_state.history.append({"role": "user", "text": message, "time": now})
    with st.spinner("Working on it..."):
        data, error = api("POST", "/chat", json={
            "message": message, "session_id": st.session_state.session_id})
    if error:
        st.session_state.history.append(
            {"role": "assistant", "text": error, "status": "FAILED", "time": now})
        return
    st.session_state.session_id = data["session_id"]
    st.session_state.history.append({
        "role": "assistant", "text": data["reply"], "time": now,
        "status": data.get("state", {}).get("last_result"),
    })


def demo_tree_id() -> str:
    """The id the Log quick action will use, shown on the button before clicking."""
    data, error = api("GET", "/queue", params={"limit": 10000})
    items = [] if error else data.get("data", {}).get("items", [])
    return next_demo_tree_id([item["tree_id"] for item in items],
                             st.session_state.get("next_quick_tree_number", 14))


def queue_click(message: str, tree_id=None):
    """Button callback: runs BEFORE the page redraws, so the reply shows at once.

    For the Log action, a successful save moves the session counter past the id
    just used, so the next click offers the following one.
    """
    send(message)
    if tree_id and st.session_state.history[-1].get("status") == "SUCCESS":
        st.session_state.next_quick_tree_number = int(tree_id[2:]) + 1


# ---------- page pieces ----------

def show_outcome(status):
    """Coloured badge plus a one-line hint for a bot reply."""
    if status in OUTCOMES:
        colour, label, hint = OUTCOMES[status]
        st.markdown(f":{colour}-badge[{label}]" + (f" &nbsp; :gray[{hint}]" if hint else ""))


def show_chat():
    """Conversation, or a welcome card with quick actions when it is empty."""
    if not st.session_state.history:
        with st.container(border=True):
            st.markdown(
                "**Hi! I coordinate tree inspections.** Tell me what you found, and I "
                "will score it, rank it in the queue and keep the reason whenever work "
                "is reassigned. Try a quick action or type your own message.")
        return
    # A fixed-height box scrolls on its own, so the quick actions below stay in
    # view however long the conversation gets.
    box = st.container(height=520, border=False)
    for turn in st.session_state.history:
        is_user = turn["role"] == "user"
        with box.chat_message(turn["role"], avatar="🧑‍🌾" if is_user else "🌳"):
            if not is_user:
                show_outcome(turn.get("status"))
            st.text(turn["text"])   # st.text keeps the reply's line breaks exactly
            st.caption(turn["time"])


def show_quick_actions():
    """A row of buttons that send common messages (they wrap on small screens).

    The Log button shows the tree id it will use. The other buttons say
    "it"/"that", so they act on the tree just logged or last mentioned.
    """
    st.caption("Quick actions")
    tree = demo_tree_id()
    columns = st.columns(3)
    for index, (label, message) in enumerate(QUICK_ACTIONS):
        message = message.format(tree=tree)
        columns[index % 3].button(
            label.format(tree=tree), key=f"qa{index}", on_click=queue_click,
            args=(message, tree if index == 0 else None), help=message, width="stretch")


def show_queue():
    """Live priority queue with headline numbers and a per-tree history lookup."""
    st.subheader("Priority queue")
    st.caption("Highest priority first. Scroll the table sideways to see why.")
    data, error = api("GET", "/queue", params={"limit": 50})
    if error:
        st.error(error)
        return
    items = data.get("data", {}).get("items", [])
    if not items:
        st.info("No active inspections yet. Log one in the chat, or load demo data "
                "with `python scripts/seed.py`.")
        return

    a, b, c = st.columns(3)
    a.metric("Active", len(items))
    b.metric("Critical", sum(i["severity"] == "CRITICAL" for i in items))
    c.metric("Unassigned", sum(not i.get("assigned_to") for i in items))

    st.dataframe(
        # Most important columns first, so they stay visible on narrow screens.
        [{
            "Tree": i["tree_id"],
            "Score": i["priority_score"],
            "Severity": f"{SEVERITY_ICON.get(i['severity'], '')} {i['severity']}",
            "Owner": i.get("assigned_to") or "—",
            "Status": i["status"].replace("_", " ").title(),
            "Why this score": i["explanation"],
        } for i in items],
        hide_index=True, width="stretch", height=min(38 + 35 * len(items), 360),
        column_config={
            "Tree": st.column_config.TextColumn(pinned=True),
            "Score": st.column_config.ProgressColumn(
                min_value=0, max_value=60, format="%d", width="small",
                help="Severity + public exposure + 1 point per 2 days open (max 10)"),
            "Why this score": st.column_config.TextColumn(width="large"),
        },
    )

    tree = st.selectbox("Who handled a tree, and why did it move?",
                        [i["tree_id"] for i in items], index=None,
                        placeholder="Pick a tree to see its history")
    if tree:
        history, error = api("GET", f"/inspections/{tree}/history")
        if error:
            st.error(error)
        elif not history["data"].get("history"):
            st.caption(f"{tree} has not been reassigned yet.")
        else:
            for entry in history["data"]["history"]:
                st.markdown(
                    f"- **{entry.get('previous_owner') or 'Unassigned'} → "
                    f"{entry['new_owner']}**: {entry['reason']}  \n"
                    f"  :gray[{entry.get('created_at', '')} by {entry.get('reassigned_by', '')}]")


def show_sidebar():
    with st.sidebar:
        st.markdown("### 🌳 Tree coordinator")
        health, error = api("GET", "/")
        if error:
            st.error("API offline")
            st.code(START_HINT, language=None)
        else:
            st.success("API connected")
        st.link_button("Open API docs", f"{API_URL}/docs", width="stretch")
        if st.button("New conversation", width="stretch"):
            st.session_state.history = []
            st.session_state.session_id = None
        st.caption(f"Session: `{(st.session_state.session_id or 'new')[:8]}`")
        with st.expander("What can I ask?"):
            st.markdown(
                "- **Log** an inspection: tree id (T-014), place (\"in …\"), "
                "severity, finding\n"
                "- **Show** the priority queue\n"
                "- **Reassign** a tree to someone, with a reason (\"because …\")\n"
                "- **Mark** it in progress, completed or cancelled\n"
                "- **History** of a tree\n"
                "- **Work order** for a tree\n\n"
                "Say \"it\" or \"that\" to mean the last tree you mentioned.")
        st.caption("Group 43 · Conversational AI Assignment 1")


# ---------- page ----------
st.set_page_config(page_title="Urban-tree coordinator", page_icon="🌳", layout="wide",
                   initial_sidebar_state="auto")   # sidebar folds away on phones

# st.session_state survives Streamlit's re-run of this script on every click.
if "history" not in st.session_state:
    st.session_state.history = []
    st.session_state.session_id = None

prompt = st.chat_input("Type a request, e.g. Reassign T-014 to Priya because Arun moved "
                       "to storm duty, or type 'help'")
if prompt:
    send(prompt)   # before drawing, so the queue below already shows this turn's change

show_sidebar()
st.title("Urban-tree inspection coordinator")

# Two columns on wide screens; Streamlit stacks them on narrow screens (phones).
chat_column, queue_column = st.columns([3, 2], gap="large")
with chat_column:
    show_chat()
    show_quick_actions()
with queue_column:
    show_queue()
