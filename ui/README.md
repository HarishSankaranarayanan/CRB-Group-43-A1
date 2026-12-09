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
