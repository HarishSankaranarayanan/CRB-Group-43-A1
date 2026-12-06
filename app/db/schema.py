"""SQLite schema for inspection, audit, work-order, and chat data."""

from app.contracts import EXPOSURES, SEVERITIES, STATUSES


SCHEMA = f"""
CREATE TABLE IF NOT EXISTS inspections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tree_id TEXT NOT NULL,
    location TEXT NOT NULL,
    species TEXT,
    finding TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ({', '.join("'" + value.replace("'", "''") + "'" for value in SEVERITIES)})),
    exposure TEXT NOT NULL DEFAULT '{EXPOSURES[-1]}'
        CHECK (exposure IN ({', '.join("'" + value.replace("'", "''") + "'" for value in EXPOSURES)})),
    status TEXT NOT NULL DEFAULT '{STATUSES[0]}'
        CHECK (status IN ({', '.join("'" + value.replace("'", "''") + "'" for value in STATUSES)})),
    assigned_to TEXT,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_inspections_active_tree
    ON inspections (tree_id)
    WHERE status NOT IN ('COMPLETED', 'CANCELLED');

CREATE TABLE IF NOT EXISTS reassignment_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inspection_id INTEGER NOT NULL REFERENCES inspections (id),
    previous_owner TEXT,
    new_owner TEXT NOT NULL,
    reason TEXT NOT NULL,
    reassigned_by TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS work_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inspection_id INTEGER NOT NULL REFERENCES inspections (id),
    status TEXT NOT NULL,
    note TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS conversation_sessions (
    id TEXT PRIMARY KEY,
    state_json TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
