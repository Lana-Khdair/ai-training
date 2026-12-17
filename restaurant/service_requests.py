import time

from chatbot.memory import connect
from restaurant.visits import init_restaurant_db


def init_service_requests_db():
    init_restaurant_db()

    with connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS service_requests (
                request_id INTEGER PRIMARY KEY AUTOINCREMENT,
                visit_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'completed')),
                created_at REAL NOT NULL,

                FOREIGN KEY (visit_id)
                    REFERENCES visits(visit_id)
            );

            CREATE UNIQUE INDEX IF NOT EXISTS idx_pending_request
                ON service_requests(visit_id)
                WHERE status = 'pending';
        """)


def create_service_request(visit_id):
    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")

        visit = conn.execute("""
            SELECT status FROM visits
            WHERE visit_id = ?
        """, (visit_id,)).fetchone()

        if not visit or visit["status"] != "active":
            raise ValueError("Invalid or inactive visit")

        conn.execute("""
            INSERT INTO service_requests (visit_id, created_at)
            VALUES (?, ?)
            ON CONFLICT(visit_id) WHERE status = 'pending'
            DO NOTHING
        """, (visit_id, time.time()))

        request = conn.execute("""
            SELECT * FROM service_requests
            WHERE visit_id = ? AND status = 'pending'
        """, (visit_id,)).fetchone()

        return dict(request)


def get_pending_requests():
    with connect() as conn:
        rows = conn.execute("""
            SELECT sr.*, t.table_number
            FROM service_requests sr
            JOIN visits v ON sr.visit_id = v.visit_id
            JOIN restaurant_tables t ON v.table_id = t.table_id
            WHERE sr.status = 'pending'
              AND v.status = 'active'
            ORDER BY sr.created_at
        """).fetchall()

        return [dict(row) for row in rows]


def complete_service_request(request_id):
    with connect() as conn:
        cursor = conn.execute("""
            UPDATE service_requests
            SET status = 'completed'
            WHERE request_id = ?
        """, (request_id,))

        if cursor.rowcount == 0:
            raise ValueError("Service request not found")