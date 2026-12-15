
import json
import sqlite3
import time
import uuid
from pathlib import Path
from contextlib import contextmanager

MEMORY_DB_PATH = Path("data/chat_history.db")

SESSION_TIMEOUT = 30 * 60
HISTORY_TURNS = 3


@contextmanager
def connect():

    MEMORY_DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    conn = sqlite3.connect(MEMORY_DB_PATH)

    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")

        yield conn

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()
def init_db():
    from restaurant.customer import init_customer_db
    init_customer_db()

    with connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                customer_id INTEGER REFERENCES customers(customer_id),
                summary TEXT NOT NULL DEFAULT '',
                critical_constraints TEXT NOT NULL DEFAULT '[]',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                message_id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at REAL NOT NULL,
                FOREIGN KEY (session_id)
                    REFERENCES sessions(session_id)
                    ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_messages_session
            ON messages(session_id, message_id);
        """)

        # Migrate existing sessions table
        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(sessions)"
            )
        }

        if "customer_id" not in columns:
            conn.execute("""
                ALTER TABLE sessions
                ADD COLUMN customer_id INTEGER
                REFERENCES customers(customer_id)
            """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_customer
            ON sessions(customer_id)
        """)

def create_session(customer_id=None):
    session_id = str(uuid.uuid4())
    now = time.time()

    with connect() as conn:
        conn.execute("""
            INSERT INTO sessions (
                session_id,
                customer_id,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?)
        """, (session_id, customer_id, now, now))

    return session_id

#Checks whether an existing session is still active or creates a new one.
def get_or_create_session(
    session_id=None,
    customer_id=None
):
    if session_id:
        with connect() as conn:
            session = conn.execute("""
                SELECT updated_at, customer_id
                FROM sessions
                WHERE session_id = ?
            """, (session_id,)).fetchone()

            if session:
                # Prevent access to another customer's session
                if session["customer_id"] != customer_id:
                    raise ValueError(
                        "Session does not belong to this customer"
                    )

                inactivity = (
                    time.time() - session["updated_at"]
                )

                if inactivity < SESSION_TIMEOUT:
                    return session_id

    return create_session(customer_id)

#Loads the summary, persistent constraints and last six messages.
def load_memory(session_id):
    with connect() as conn:
        session = conn.execute("""
            SELECT summary, critical_constraints
            FROM sessions
            WHERE session_id = ?
        """, (session_id,)).fetchone()

        if session is None:
            raise ValueError("Session not found")

        messages = conn.execute("""
            SELECT role, content
            FROM messages
            WHERE session_id = ?
            ORDER BY message_id DESC
            LIMIT ?
        """, (session_id, HISTORY_TURNS * 2)).fetchall()

    return {
        "summary": session["summary"],
        "critical_constraints": json.loads(
            session["critical_constraints"]
        ),
        "history": [
            dict(message)
            for message in reversed(messages)
        ]
    }

#Loads the summary, persistent constraints and last six messages.
def save_turn(
    session_id,
    user_message,
    assistant_message,
    updated_summary,
    critical_constraints=None
):
    now = time.time()

    with connect() as conn:
        session = conn.execute("""
            SELECT critical_constraints
            FROM sessions
            WHERE session_id = ?
        """, (session_id,)).fetchone()

        if session is None:
            raise ValueError("Session not found")

        if critical_constraints is None:
            critical_constraints = json.loads(
                session["critical_constraints"]
            )

        conn.executemany("""
            INSERT INTO messages (
                session_id,
                role,
                content,
                created_at
            )
            VALUES (?, ?, ?, ?)
        """, [
            (session_id, "user", user_message, now),
            (session_id, "assistant", assistant_message, now)
        ])

        conn.execute("""
            UPDATE sessions
            SET summary = ?,
                critical_constraints = ?,
                updated_at = ?
            WHERE session_id = ?
        """, (
            updated_summary,
            json.dumps(
                critical_constraints,
                ensure_ascii=False
            ),
            now,
            session_id
        ))
