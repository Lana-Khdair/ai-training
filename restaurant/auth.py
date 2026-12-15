import time
import jwt

from pwdlib import PasswordHash
from chatbot.memory import connect

from config.settings import (
    JWT_SECRET_KEY,
    JWT_ALGORITHM,
    CUSTOMER_TOKEN_EXPIRE_MINUTES,
    ADMIN_TOKEN_EXPIRE_MINUTES
)


password_hash = PasswordHash.recommended()


def init_auth_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """)


def create_admin(username, password):
    username = username.strip().lower()

    if not username:
        raise ValueError("Username is required")

    if len(password) < 12:
        raise ValueError(
            "Password must contain at least 12 characters"
        )

    hashed_password = password_hash.hash(password)

    with connect() as conn:
        cursor = conn.execute("""
            INSERT INTO admins (
                username, password_hash, created_at
            )
            VALUES (?, ?, ?)
            ON CONFLICT(username) DO NOTHING
        """, (
            username,
            hashed_password,
            time.time()
        ))

        if cursor.rowcount == 0:
            raise ValueError("Username already exists")

        return cursor.lastrowid


def authenticate_admin(username, password):
    with connect() as conn:
        admin = conn.execute("""
            SELECT *
            FROM admins
            WHERE username = ?
        """, (username.strip().lower(),)).fetchone()

    if admin is None:
        raise ValueError("Invalid username or password")

    if not password_hash.verify(
        password, admin["password_hash"]
    ):
        raise ValueError("Invalid username or password")

    return {
        "admin_id": admin["admin_id"],
        "username": admin["username"]
    }


def create_access_token(user_id, role, visit_id=None):

    if not JWT_SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY is not configured")

    if role == "admin":
        expire_minutes = ADMIN_TOKEN_EXPIRE_MINUTES

    elif role == "customer":
        expire_minutes = CUSTOMER_TOKEN_EXPIRE_MINUTES

        if not visit_id:
            raise ValueError("Customer visit is required")

    else:
        raise ValueError("Invalid role")

    now = int(time.time())

    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + expire_minutes * 60
    }

    if role == "customer":
        payload["visit_id"] = visit_id

    return jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM
    )


def decode_access_token(token):

    if not JWT_SECRET_KEY:
        raise RuntimeError("JWT_SECRET_KEY is not configured")

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={
                "require": ["sub", "role", "iat", "exp"]
            }
        )

    except jwt.ExpiredSignatureError:
        raise ValueError("Access token has expired")

    except jwt.InvalidTokenError:
        raise ValueError("Invalid access token")

    if payload["role"] not in ("customer", "admin"):
        raise ValueError("Invalid token role")

    if payload["role"] == "customer":
        if not payload.get("visit_id"):
            raise ValueError("Missing customer visit")

    return payload