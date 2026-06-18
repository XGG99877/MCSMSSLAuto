import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator

from .settings import DB_PATH, ensure_directories

SCHEMA = """
CREATE TABLE IF NOT EXISTS nodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    host TEXT NOT NULL,
    platform TEXT NOT NULL CHECK(platform IN ('linux', 'windows')),
    ssh_port INTEGER NOT NULL DEFAULT 22,
    username TEXT NOT NULL,
    cert_path TEXT NOT NULL,
    key_path TEXT NOT NULL,
    restart_command TEXT NOT NULL,
    enabled INTEGER NOT NULL DEFAULT 1,
    last_synced_at TEXT,
    cert_not_after TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    message TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    ensure_directories()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


def upsert_node(node: dict) -> None:
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO nodes (name, host, platform, ssh_port, username, cert_path, key_path,
                               restart_command, enabled, updated_at)
            VALUES (:name, :host, :platform, :ssh_port, :username, :cert_path, :key_path,
                    :restart_command, :enabled, :updated_at)
            ON CONFLICT(name) DO UPDATE SET
                host=excluded.host,
                platform=excluded.platform,
                ssh_port=excluded.ssh_port,
                username=excluded.username,
                cert_path=excluded.cert_path,
                key_path=excluded.key_path,
                restart_command=excluded.restart_command,
                enabled=excluded.enabled,
                updated_at=excluded.updated_at
            """,
            {**node, "updated_at": utc_now()},
        )


def update_node_status(name: str, status: str, message: str = "", cert_not_after: str | None = None, synced: bool = False) -> None:
    fields = ["status=?", "message=?", "updated_at=?"]
    values: list[object] = [status, message, utc_now()]
    if cert_not_after is not None:
        fields.append("cert_not_after=?")
        values.append(cert_not_after)
    if synced:
        fields.append("last_synced_at=?")
        values.append(utc_now())
    values.append(name)
    with connect() as conn:
        conn.execute(f"UPDATE nodes SET {', '.join(fields)} WHERE name=?", values)


def list_nodes() -> list[sqlite3.Row]:
    with connect() as conn:
        return conn.execute("SELECT * FROM nodes ORDER BY name").fetchall()


def get_node(name: str) -> sqlite3.Row | None:
    with connect() as conn:
        return conn.execute("SELECT * FROM nodes WHERE name=?", (name,)).fetchone()
