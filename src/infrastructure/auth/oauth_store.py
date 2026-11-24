import hashlib
import json
import os
import secrets
import sqlite3
import threading
import time
from contextlib import closing

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    client_id TEXT PRIMARY KEY,
    data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pending_logins (
    request_id TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    params TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS auth_codes (
    code_hash TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    data TEXT NOT NULL,
    bridge TEXT NOT NULL,
    bridge_expires_at REAL NOT NULL,
    expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS access_tokens (
    token_hash TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    scopes TEXT NOT NULL,
    resource TEXT,
    subject TEXT,
    bridge TEXT NOT NULL,
    refresh_hash TEXT,
    expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS refresh_tokens (
    token_hash TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    scopes TEXT NOT NULL,
    resource TEXT,
    subject TEXT,
    bridge TEXT NOT NULL,
    expires_at REAL NOT NULL
);
"""


def token_hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


class OAuthStore:
    def __init__(self, path: str):
        directory = os.path.dirname(os.path.abspath(path))
        os.makedirs(directory, exist_ok=True)
        self._path = path
        self._lock = threading.Lock()
        with self._lock, closing(self._connect()) as conn:
            conn.executescript(SCHEMA)
            conn.commit()

    def _connect(self):
        conn = sqlite3.connect(self._path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def _execute(self, sql, params=()):
        with self._lock, closing(self._connect()) as conn:
            cursor = conn.execute(sql, params)
            conn.commit()
            return cursor.rowcount

    def _fetch_one(self, sql, params=()):
        with self._lock, closing(self._connect()) as conn:
            return conn.execute(sql, params).fetchone()

    def upsert_client(self, client_id: str, data: dict):
        self._execute(
            "INSERT INTO clients (client_id, data) VALUES (?, ?) "
            "ON CONFLICT(client_id) DO UPDATE SET data = excluded.data",
            (client_id, json.dumps(data)),
        )

    def get_client(self, client_id: str):
        row = self._fetch_one("SELECT data FROM clients WHERE client_id = ?", (client_id,))
        return json.loads(row["data"]) if row else None

    def create_pending(self, client_id: str, params: dict, ttl: int = 600) -> str:
        request_id = secrets.token_urlsafe(24)
        self._execute(
            "INSERT INTO pending_logins (request_id, client_id, params, expires_at) VALUES (?, ?, ?, ?)",
            (request_id, client_id, json.dumps(params), time.time() + ttl),
        )
        return request_id

    def get_pending(self, request_id: str):
        row = self._fetch_one(
            "SELECT client_id, params, attempts FROM pending_logins WHERE request_id = ? AND expires_at > ?",
            (request_id, time.time()),
        )
        if not row:
            return None
        return {"client_id": row["client_id"], "params": json.loads(row["params"]), "attempts": row["attempts"]}

    def add_pending_attempt(self, request_id: str):
        self._execute("UPDATE pending_logins SET attempts = attempts + 1 WHERE request_id = ?", (request_id,))

    def delete_pending(self, request_id: str):
        self._execute("DELETE FROM pending_logins WHERE request_id = ?", (request_id,))

    def create_code(self, client_id: str, data: dict, bridge: str, bridge_expires_at: float, ttl: int = 300) -> str:
        code = secrets.token_urlsafe(32)
        self._execute(
            "INSERT INTO auth_codes (code_hash, client_id, data, bridge, bridge_expires_at, expires_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (token_hash(code), client_id, json.dumps(data), bridge, bridge_expires_at, time.time() + ttl),
        )
        return code

    def get_code(self, code: str):
        row = self._fetch_one(
            "SELECT client_id, data, bridge, bridge_expires_at FROM auth_codes WHERE code_hash = ? AND expires_at > ?",
            (token_hash(code), time.time()),
        )
        if not row:
            return None
        return {
            "client_id": row["client_id"],
            "data": json.loads(row["data"]),
            "bridge": row["bridge"],
            "bridge_expires_at": row["bridge_expires_at"],
        }

    def delete_code(self, code: str) -> bool:
        return self._execute("DELETE FROM auth_codes WHERE code_hash = ?", (token_hash(code),)) == 1

    def issue_tokens(self, client_id, scopes, resource, subject, bridge, access_ttl, refresh_expires_at):
        access = secrets.token_urlsafe(32)
        refresh = secrets.token_urlsafe(32)
        now = time.time()
        access_expires_at = min(now + access_ttl, refresh_expires_at)
        self._execute(
            "INSERT INTO refresh_tokens (token_hash, client_id, scopes, resource, subject, bridge, expires_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (token_hash(refresh), client_id, json.dumps(scopes), resource, subject, bridge, refresh_expires_at),
        )
        self._execute(
            "INSERT INTO access_tokens (token_hash, client_id, scopes, resource, subject, bridge, refresh_hash, expires_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (token_hash(access), client_id, json.dumps(scopes), resource, subject, bridge, token_hash(refresh), access_expires_at),
        )
        return access, refresh, int(access_expires_at - now)

    def get_access(self, token: str):
        row = self._fetch_one(
            "SELECT client_id, scopes, resource, subject, bridge, expires_at FROM access_tokens "
            "WHERE token_hash = ? AND expires_at > ?",
            (token_hash(token), time.time()),
        )
        return dict(row) if row else None

    def get_refresh(self, token: str):
        row = self._fetch_one(
            "SELECT client_id, scopes, resource, subject, bridge, expires_at FROM refresh_tokens "
            "WHERE token_hash = ? AND expires_at > ?",
            (token_hash(token), time.time()),
        )
        return dict(row) if row else None

    def delete_refresh_family(self, refresh_token: str):
        digest = token_hash(refresh_token)
        self._execute("DELETE FROM access_tokens WHERE refresh_hash = ?", (digest,))
        self._execute("DELETE FROM refresh_tokens WHERE token_hash = ?", (digest,))

    def delete_access(self, token: str):
        self._execute("DELETE FROM access_tokens WHERE token_hash = ?", (token_hash(token),))
