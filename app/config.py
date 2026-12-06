"""Runtime configuration for the Urban Tree app."""
import os


def get_database_path() -> str:
    """Return the SQLite file path from DATABASE_PATH, or 'urban_trees.db'.

    Read on EVERY call (not once at import) so tests can point the app at a
    temporary database just by changing the environment variable.
    """
    return os.environ.get("DATABASE_PATH", "urban_trees.db")
