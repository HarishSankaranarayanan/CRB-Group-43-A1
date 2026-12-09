"""FastAPI application entry point (M4).

Start with:  uvicorn app.main:app --host 127.0.0.1 --port 8000
API docs:    http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import router
from app.db import repository


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create the tables once at startup (safe to repeat: CREATE IF NOT EXISTS)."""
    repository.init_db()
    yield


app = FastAPI(
    title="Urban-tree inspection and remediation-priority coordinator",
    description="Group 43, Conversational AI Assignment 1 Phase I. "
                "Every endpoint goes through the tool layer (run_tool).",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(router)


@app.get("/")
def root():
    """Health check."""
    return {"service": "urban-tree coordinator", "status": "running", "docs": "/docs"}
