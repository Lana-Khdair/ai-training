import json
import sqlite3
import time

from contextlib import closing
from decimal import Decimal, ROUND_HALF_UP

from chatbot.memory import connect
from config.settings import DB_PATH
from restaurant.visits import init_restaurant_db


def init_orders_db():
    init_restaurant_db()

    with connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                visit_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN (
                        'pending', 'preparing',
                        'served', 'cancelled'
                    )),
                source TEXT NOT NULL
                    CHECK (source IN ('manual', 'chatbot', 'mixed')),
                total_amount INTEGER NOT NULL,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,

                FOREIGN KEY (visit_id)
                    REFERENCES visits(visit_id)
            );

            CREATE TABLE IF NOT EXISTS order_items (
                order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                menu_item_id TEXT NOT NULL,
                item_name TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK (quantity > 0),
                unit_price INTEGER NOT NULL,
                modifiers TEXT NOT NULL DEFAULT '[]',
                notes TEXT NOT NULL DEFAULT '',

                FOREIGN KEY (order_id)
                    REFERENCES orders(order_id)
                    ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_orders_visit
                ON orders(visit_id);

            CREATE INDEX IF NOT EXISTS idx_orders_status
                ON orders(status);

            CREATE INDEX IF NOT EXISTS idx_order_items_order
                ON order_items(order_id);
        """)

def to_cents(value):
    return int(
        (Decimal(str(value)) * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def get_menu_item(item_id):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row

        row = conn.execute("""
            SELECT *
            FROM items
            WHERE id = ? AND active = 1
        """, (item_id,)).fetchone()

    if row is None:
        raise ValueError(f"Menu item unavailable: {item_id}")

    item = dict(row)

    if item["price_imputed"]:
        raise ValueError("Item price requires restaurant confirmation")

    item["modifier_groups"] = json.loads(
        item["modifier_groups"]
    )

    return item

def validate_modifiers(item, selections=None):
    selections = selections or {}

    groups = {
        group["id"]: group
        for group in item["modifier_groups"]
    }

    if set(selections) - set(groups):
        raise ValueError("Invalid modifier group")

    selected_modifiers = []
    extra_price = 0

    for group_id, group in groups.items():

        options = {
            option["id"]: option
            for option in group.get("options", [])
        }

        selected_ids = selections.get(
            group_id,
            [
                option["id"]
                for option in options.values()
                if option.get("default")
            ]
        )

        if not isinstance(selected_ids, list):
            raise ValueError("Modifier selections must be a list")

        if len(selected_ids) != len(set(selected_ids)):
            raise ValueError("Duplicate modifier selections")

        minimum = group.get(
            "minSelections",
            1 if group.get("required") else 0
        )

        maximum = group.get(
            "maxSelections",
            len(options)
        )

        if not minimum <= len(selected_ids) <= maximum:
            raise ValueError(
                f"Invalid selections for {group['name']}"
            )

        for option_id in selected_ids:
            if option_id not in options:
                raise ValueError("Invalid modifier option")

            option = options[option_id]

            price_delta = to_cents(
                option.get("priceDelta", 0)
            )

            extra_price += price_delta

            selected_modifiers.append({
                "group_id": group_id,
                "group_name": group["name"],
                "option_id": option_id,
                "option_name": option["name"],
                "price_delta": price_delta / 100
            })

    return selected_modifiers, extra_price

def create_order(visit_id, items, source="manual"):

    if not items:
        raise ValueError("Order cannot be empty")

    if source not in ("manual", "chatbot", "mixed"):
        raise ValueError("Invalid order source")

    order_items = []
    total_amount = 0

    for requested_item in items:

        quantity = requested_item.get("quantity", 1)

        if type(quantity) is not int or quantity <= 0:
            raise ValueError("Invalid quantity")

        menu_item = get_menu_item(
            requested_item["menu_item_id"]
        )

        modifiers, extra_price = validate_modifiers(
            menu_item,
            requested_item.get("modifiers")
        )

        unit_price = (
            to_cents(menu_item["price"]) + extra_price
        )

        if unit_price < 0:
            raise ValueError("Invalid item price")

        total_amount += unit_price * quantity

        order_items.append({
            "menu_item_id": menu_item["id"],
            "item_name": menu_item["name"],
            "quantity": quantity,
            "unit_price": unit_price,
            "modifiers": modifiers,
            "notes": requested_item.get("notes", "")
        })

    now = time.time()

    with connect() as conn:

        conn.execute("BEGIN IMMEDIATE")

        visit = conn.execute("""
            SELECT status
            FROM visits
            WHERE visit_id = ?
        """, (visit_id,)).fetchone()

        if visit is None or visit["status"] != "active":
            raise ValueError("An active visit is required")

        cursor = conn.execute("""
            INSERT INTO orders (
                visit_id, source, total_amount,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            visit_id,
            source,
            total_amount,
            now,
            now
        ))

        order_id = cursor.lastrowid

        conn.executemany("""
            INSERT INTO order_items (
                order_id, menu_item_id, item_name,
                quantity, unit_price, modifiers, notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            (
                order_id,
                item["menu_item_id"],
                item["item_name"],
                item["quantity"],
                item["unit_price"],
                json.dumps(item["modifiers"], ensure_ascii=False),
                item["notes"]
            )
            for item in order_items
        ])

    return get_order(order_id)

def get_order(order_id):
    with connect() as conn:

        order = conn.execute("""
            SELECT
                o.*,
                v.customer_id,
                t.table_number
            FROM orders o
            JOIN visits v ON o.visit_id = v.visit_id
            JOIN restaurant_tables t
                ON v.table_id = t.table_id
            WHERE o.order_id = ?
        """, (order_id,)).fetchone()

        if order is None:
            raise ValueError("Order not found")

        rows = conn.execute("""
            SELECT *
            FROM order_items
            WHERE order_id = ?
            ORDER BY order_item_id
        """, (order_id,)).fetchall()

    result = dict(order)
    result["total_amount"] /= 100
    result["items"] = []

    for row in rows:
        item = dict(row)
        item["unit_price"] /= 100
        item["modifiers"] = json.loads(item["modifiers"])
        result["items"].append(item)

    return result


def get_visit_orders(visit_id):
    with connect() as conn:
        rows = conn.execute("""
            SELECT order_id
            FROM orders
            WHERE visit_id = ?
            ORDER BY created_at DESC
        """, (visit_id,)).fetchall()

    return [
        get_order(row["order_id"])
        for row in rows
    ]


def get_customer_order_history(customer_id):
    with connect() as conn:
        rows = conn.execute("""
            SELECT o.order_id
            FROM orders o
            JOIN visits v ON o.visit_id = v.visit_id
            WHERE v.customer_id = ?
              AND v.status = 'completed'
            ORDER BY o.created_at DESC
        """, (customer_id,)).fetchall()

    return [
        get_order(row["order_id"])
        for row in rows
    ]


def get_all_orders():
    with connect() as conn:
        rows = conn.execute("""
            SELECT order_id
            FROM orders
            ORDER BY created_at DESC
        """).fetchall()

    return [
        get_order(row["order_id"])
        for row in rows
    ]

def update_order_status(order_id, new_status):

    allowed_transitions = {
        "pending": {"preparing", "cancelled"},
        "preparing": {"served", "cancelled"},
        "served": set(),
        "cancelled": set()
    }

    with connect() as conn:

        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute("""
            SELECT status
            FROM orders
            WHERE order_id = ?
        """, (order_id,)).fetchone()

        if row is None:
            raise ValueError("Order not found")

        current_status = row["status"]

        if new_status != current_status:

            if new_status not in allowed_transitions[current_status]:
                raise ValueError("Invalid order status transition")

            conn.execute("""
                UPDATE orders
                SET status = ?, updated_at = ?
                WHERE order_id = ?
            """, (new_status, time.time(), order_id))

    return get_order(order_id)