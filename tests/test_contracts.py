"""Tests for app.config and app.contracts."""
from app.config import get_database_path
from app.contracts import ExecutionStatus, ToolResult


def test_enum_values_equal_names():
    """Each ExecutionStatus value must equal its name."""
    for member in ExecutionStatus:
        assert member.value == member.name


def test_tool_result_data_defaults_to_empty_dict():
    """data defaults to {} and is not shared between instances."""
    a = ToolResult(ExecutionStatus.SUCCESS, "ok")
    b = ToolResult(ExecutionStatus.FAILED, "no")
    assert a.data == {}
    a.data["x"] = 1
    assert b.data == {}


def test_database_path_follows_env(monkeypatch):
    """get_database_path re-reads the environment on every call."""
    monkeypatch.delenv("DATABASE_PATH", raising=False)
    assert get_database_path() == "urban_trees.db"
    monkeypatch.setenv("DATABASE_PATH", "/tmp/a.db")
    assert get_database_path() == "/tmp/a.db"
    monkeypatch.setenv("DATABASE_PATH", "/tmp/b.db")
    assert get_database_path() == "/tmp/b.db"

def test_each_test_gets_its_own_database_path():
    """The autouse fixture sets a temp path, never the default file."""
    assert get_database_path() != "urban_trees.db"
    assert get_database_path().endswith("test.db")
