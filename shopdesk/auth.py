"""Customer and staff accounts, and the API tokens they sign in with."""

import hashlib
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta

from .db import utcnow

TOKEN_LIFETIME = timedelta(days=30)
ROLES = ("customer", "staff")


class AuthError(Exception):
    """The token is missing, unknown or expired."""


@dataclass(frozen=True)
class User:
    id: int
    email: str
    name: str
    role: str

    @property
    def is_staff(self) -> bool:
        return self.role == "staff"


def hash_token(token: str) -> str:
    """Tokens are stored as SHA-256 digests, never in plain text."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_user(
    conn: sqlite3.Connection,
    email: str,
    name: str,
    role: str = "customer",
    now: datetime | None = None,
) -> User:
    email = email.strip().lower()
    name = name.strip()
    if "@" not in email or not name:
        raise ValueError("a valid email address and a name are required")
    if role not in ROLES:
        raise ValueError(f"role must be one of: {', '.join(ROLES)}")
    created_at = (now or utcnow()).isoformat()
    cur = conn.execute(
        "INSERT INTO users (email, name, role, created_at) VALUES (?, ?, ?, ?)",
        (email, name, role, created_at),
    )
    return User(cur.lastrowid, email, name, role)


def issue_token(conn: sqlite3.Connection, user_id: int, now: datetime | None = None) -> str:
    """Create a new API token for the user and return it.

    Only the hash is stored, so the returned value cannot be looked up again later.
    """
    now = now or utcnow()
    token = secrets.token_urlsafe(32)
    conn.execute(
        "INSERT INTO api_tokens (user_id, token_hash, expires_at, created_at) VALUES (?, ?, ?, ?)",
        (user_id, hash_token(token), (now + TOKEN_LIFETIME).isoformat(), now.isoformat()),
    )
    return token


def authenticate(conn: sqlite3.Connection, token: str, now: datetime | None = None) -> User:
    """Return the user a token belongs to, or raise AuthError."""
    if not token:
        raise AuthError("missing token")
    row = conn.execute(
        "SELECT u.id, u.email, u.name, u.role, t.expires_at "
        "FROM api_tokens t JOIN users u ON u.id = t.user_id "
        "WHERE t.token_hash = ?",
        (hash_token(token),),
    ).fetchone()
    if row is None:
        raise AuthError("unknown token")
    if datetime.fromisoformat(row["expires_at"]) <= (now or utcnow()):
        raise AuthError("token has expired")
    return User(row["id"], row["email"], row["name"], row["role"])


def revoke_token(conn: sqlite3.Connection, token: str) -> bool:
    cur = conn.execute("DELETE FROM api_tokens WHERE token_hash = ?", (hash_token(token),))
    return cur.rowcount > 0
