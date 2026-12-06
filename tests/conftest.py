"""Shared pytest fixtures: every test gets its own temporary database."""
import pytest

from app.db import repository


@pytest.fixture(autouse=True)
def temp_database_path(tmp_path, monkeypatch):
    """Point DATABASE_PATH at a fresh file for each test (file not created yet)."""
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))


@pytest.fixture
def db(temp_database_path):
    """Create the tables in the temporary database, for tests that need them."""
    repository.init_db()