# Chat UI (Streamlit)

A thin client of the API: it calls `POST /chat` and `GET /queue` over HTTP and
contains no business logic.

```
pip install -r requirements-ui.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000      # terminal 1
streamlit run ui/streamlit_app.py                      # terminal 2, opens http://localhost:8501
```

Set `API_URL` if the API runs elsewhere. Tree ids must look like `T-014`;
the "Example messages" panel in the sidebar lists phrasings the bot understands.

## What the page shows
- **Chat** with a coloured badge per reply: SUCCESS, SIMULATED, PENDING APPROVAL,
  FAILED, or NEEDS A DETAIL when the bot asks a clarifying question.
- **Quick actions**: one click sends a ready-made message (hover to see it).
- **Priority queue** (GET /queue): counts, score bars, and why each tree scored
  what it did; pick a tree to see its reassignment history.
- **Sidebar**: API status, link to /docs, "New conversation", and a short
  "What can I ask?" guide. On a phone the sidebar folds away and the queue
  moves below the chat.

`.streamlit/config.toml` sets the green theme and hides the Deploy button.
