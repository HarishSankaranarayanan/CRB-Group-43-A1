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
    "SUCCESS": ("green", "SUCCESS", "Done."),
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
# "Ask" buttons only read; {top} becomes the tree at the top of the queue.
ASK_ACTIONS = [
    ("How many trees?", "How many trees are there?"),
    ("Which are critical?", "Which trees are critical?"),
    ("About {top}", "Tell me about {top}"),
]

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
    """Conversation, or a welcome card that explains the app when it is empty."""
    if not st.session_state.history:
        with st.container(border=True):
            st.markdown("#### 👋 New here? Start with a question")
            st.markdown(
                "City inspectors find damaged trees every day. This assistant keeps them "
                "in one **priority queue**, so crews fix the most dangerous tree first, "
                "and it records **why** work moves from one crew to another. Every tree "
                "has an id like **T-001**.")
            a, b, c = st.columns(3)
            a.markdown("**1 · Ask**  \nHow many trees are there? What about T-001?")
            b.markdown("**2 · Act**  \nLog a finding, assign it with a reason, mark progress.")
            c.markdown("**3 · Check**  \nThe queue on the right shows what to fix first, and why.")
            st.caption("Each reply gets a coloured label that says what really happened. "
                       "The guide in the left sidebar explains the labels and the score.")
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


def show_ask_actions():
    """Read-only starter questions: safe for a first-time user to click."""
    data, error = api("GET", "/queue", params={"limit": 1})
    items = [] if error else data.get("data", {}).get("items", [])
    top = items[0]["tree_id"] if items else "T-001"
    st.caption("Ask (read only, changes nothing)")
    columns = st.columns(3)
    for index, (label, message) in enumerate(ASK_ACTIONS):
        message = message.format(top=top)
        columns[index].button(label.format(top=top), key=f"ask{index}", on_click=queue_click,
                              args=(message,), help=message, width="stretch")


def show_quick_actions():
    """A row of buttons that send common messages (they wrap on small screens).

    The Log button shows the tree id it will use. The other buttons say
    "it"/"that", so they act on the tree just logged or last mentioned.
    """
    st.caption("Act (changes data)")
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
        with st.expander("📖 How it works", expanded=not st.session_state.history):
            st.markdown(
                "**What it is for.** Decide which damaged tree to fix first, see why, and "
                "never lose the reason when work moves between crews.\n\n"
                "**What you can type**\n"
                "- *How many trees are there?* · *Which trees are critical?*\n"
                "- *Tell me about T-001*\n"
                "- *Log CRITICAL inspection for T-014 in Sector 7, finding: cracked branch*\n"
                "- *Reassign T-014 to Priya because Arun moved to storm duty*\n"
                "- *Mark it in progress* · *Show history for that* · *Create a work order for that*\n\n"
                "\"it\" and \"that\" mean the last tree you named. If the bot asks a "
                "question, answer it in a few words, or say **never mind**. Type **help** any time.")
        with st.expander("🏷️ What the labels mean"):
            st.markdown(
                ":green-badge[SUCCESS] done (an answer, or a change that was saved)  \n"
                ":blue-badge[SIMULATED] recorded only; no real system contacted  \n"
                ":orange-badge[PENDING APPROVAL] waits for a supervisor  \n"
                ":red-badge[FAILED] refused; nothing was changed  \n"
                ":violet-badge[NEEDS A DETAIL] the bot asked you a question")
        with st.expander("🧮 How the score works"):
            st.markdown(
                "**Score = severity + public exposure + aging**\n\n"
                "- Severity: CRITICAL 40 · HIGH 30 · MEDIUM 20 · LOW 10\n"
                "- Exposure: HIGH 10 · MEDIUM 5 · LOW 0 (\"road\", \"school\", "
                "\"footpath\" mean HIGH)\n"
                "- Aging: 1 point per 2 days open, at most 10\n\n"
                "Ties: older first, then lower id.\n\n"
                "**Status flow:** OPEN → ASSIGNED → IN PROGRESS → COMPLETED; any active "
                "one can be CANCELLED. A finished tree can't be reassigned.")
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
st.caption("Decide which damaged tree to fix first, see why, and keep the reason every "
           "time work moves between crews.")

# Two columns on wide screens; Streamlit stacks them on narrow screens (phones).
chat_column, queue_column = st.columns([3, 2], gap="large")
with chat_column:
    show_chat()
    show_ask_actions()
    show_quick_actions()
with queue_column:
    show_queue()
