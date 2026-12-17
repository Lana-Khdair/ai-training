import time
import uuid
import secrets

from chatbot.memory import connect
from restaurant.customer import init_customer_db

def init_restaurant_db():
    init_customer_db()

    with connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS restaurant_tables (
                table_id INTEGER PRIMARY KEY AUTOINCREMENT,
                table_number INTEGER NOT NULL UNIQUE,
                qr_token TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS visits (
                visit_id TEXT PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                table_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active', 'completed')),
                started_at REAL NOT NULL,
                ended_at REAL,

                FOREIGN KEY (customer_id)
                    REFERENCES customers(customer_id),

                FOREIGN KEY (table_id)
                    REFERENCES restaurant_tables(table_id)
            );

            CREATE INDEX IF NOT EXISTS idx_visits_customer
                ON visits(customer_id);

            CREATE INDEX IF NOT EXISTS idx_visits_table
                ON visits(table_id);
        """)


def create_table(table_number):
    with connect() as conn:
        conn.execute("""
            INSERT INTO restaurant_tables (
                table_number, qr_token
            )
            VALUES (?, ?)
            ON CONFLICT(table_number) DO NOTHING
        """, (
            table_number,
            secrets.token_urlsafe(24)
        ))

        table = conn.execute("""
            SELECT *
            FROM restaurant_tables
            WHERE table_number = ?
        """, (table_number,)).fetchone()

        return dict(table)


def get_table_by_token(qr_token):
    with connect() as conn:
        table = conn.execute("""
            SELECT *
            FROM restaurant_tables
            WHERE qr_token = ?
        """, (qr_token,)).fetchone()

    if table is None:
        raise ValueError("Invalid table QR code")

    return dict(table)


def create_visit(customer_id, table_id):
    visit_id = str(uuid.uuid4())

    with connect() as conn:
        conn.execute("""
            INSERT INTO visits (
                visit_id,
                customer_id,
                table_id,
                started_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            visit_id,
            customer_id,
            table_id,
            time.time()
        ))

    return visit_id


def get_visit(visit_id):
    with connect() as conn:
        visit = conn.execute("""
            SELECT *
            FROM visits
            WHERE visit_id = ?
        """, (visit_id,)).fetchone()

    if visit is None:
        raise ValueError("Visit not found")

    return dict(visit)


def complete_visit(visit_id):
    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")

        visit = conn.execute("""
            SELECT status
            FROM visits
            WHERE visit_id = ?
        """, (visit_id,)).fetchone()

        if visit is None:
            raise ValueError("Visit not found")

        if visit["status"] == "completed":
            return

        unfinished_order = conn.execute("""
            SELECT order_id
            FROM orders
            WHERE visit_id = ?
              AND status IN ('pending', 'preparing')
            LIMIT 1
        """, (visit_id,)).fetchone()

        if unfinished_order:
            raise ValueError(
                "Complete or cancel unfinished orders first"
            )

        conn.execute("""
            UPDATE visits
            SET status = 'completed',
                ended_at = ?
            WHERE visit_id = ?
        """, (time.time(), visit_id))

        conn.execute("""
            UPDATE service_requests
            SET status = 'completed'
            WHERE visit_id = ?
              AND status = 'pending'
        """, (visit_id,))

def get_all_tables():
    with connect() as conn:
        tables = conn.execute("""
            SELECT table_id, table_number
            FROM restaurant_tables
            ORDER BY table_number
        """).fetchall()

        visits = conn.execute("""
            SELECT visit_id, customer_id,
                   table_id, started_at
            FROM visits
            WHERE status = 'active'
            ORDER BY started_at
        """).fetchall()

    result = []

    for table in tables:
        active_visits = [
            dict(visit)
            for visit in visits
            if visit["table_id"] == table["table_id"]
        ]

        result.append({
            "table_id": table["table_id"],
            "table_number": table["table_number"],
            "status": "active" if active_visits else "available",
            "active_visits": active_visits
        })

    return result