# app/app/services/auth.py
"""
Authentication service: bcrypt password hashing + JWT token management.

The admin password is stored as a bcrypt hash in SQLite.
You can change the seed password without code changes using environment variables:
- CATALOGUE_ADMIN_PASSWORD (plain text; hashed before storage)
- CATALOGUE_ADMIN_PASSWORD_HASH (bcrypt hash; preferred for production)
"""
import os
import time
from typing import Optional

import bcrypt
import jwt

from .db import _connect, _LOCK

# JWT config
JWT_SECRET = os.environ.get("JWT_SECRET", "catalogue-poc-secret-key-change-in-prod")
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_SECONDS = 60 * 60 * 8  # 8 hours

# Default admin credentials (password will be bcrypt-hashed before storage)
DEFAULT_ADMIN_USER = os.environ.get("CATALOGUE_ADMIN_USER", "admin")
DEFAULT_ADMIN_PASSWORD = os.environ.get("CATALOGUE_ADMIN_PASSWORD", "Admin123@()")
DEFAULT_ADMIN_PASSWORD_HASH = os.environ.get("CATALOGUE_ADMIN_PASSWORD_HASH")


def _hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _check_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def init_auth_table() -> None:
    """Create the users table and seed the default admin account."""
    with _LOCK, _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'admin',
                created_at REAL NOT NULL
            )
            """
        )
        # Seed admin if not exists
        row = conn.execute("SELECT username FROM users WHERE username=?", (DEFAULT_ADMIN_USER,)).fetchone()
        if not row:
            hashed = DEFAULT_ADMIN_PASSWORD_HASH or _hash_password(DEFAULT_ADMIN_PASSWORD)
            conn.execute(
                "INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
                (DEFAULT_ADMIN_USER, hashed, "admin", time.time()),
            )
        elif os.environ.get("CATALOGUE_FORCE_SYNC_ADMIN_PASSWORD", "").strip().lower() in {"1", "true", "yes"}:
            # Optional one-time admin password rotation from env without deleting the DB.
            hashed = DEFAULT_ADMIN_PASSWORD_HASH or _hash_password(DEFAULT_ADMIN_PASSWORD)
            conn.execute(
                "UPDATE users SET password_hash=? WHERE username=?",
                (hashed, DEFAULT_ADMIN_USER),
            )
        conn.commit()


def verify_credentials(username: str, password: str) -> bool:
    """Check username/password against the database."""
    with _LOCK, _connect() as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE username=?", (username,)
        ).fetchone()
    if not row:
        return False
    return _check_password(password, row["password_hash"])


def update_password(username: str, new_password: str) -> bool:
    """Update a user's password hash."""
    if not new_password:
        return False
    hashed = _hash_password(new_password)
    with _LOCK, _connect() as conn:
        cur = conn.execute(
            "UPDATE users SET password_hash=? WHERE username=?",
            (hashed, username),
        )
        conn.commit()
        return cur.rowcount > 0


def create_token(username: str) -> str:
    """Create a signed JWT token."""
    payload = {
        "sub": username,
        "iat": int(time.time()),
        "exp": int(time.time()) + JWT_EXPIRY_SECONDS,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> Optional[str]:
    """Decode and validate a JWT. Returns the username or None if invalid/expired."""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload.get("sub")
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None
