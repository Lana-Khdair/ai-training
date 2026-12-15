import json
import sqlite3

from contextlib import closing
from urllib.parse import urljoin
from config.settings import DB_PATH, BASE_URL


def serialize_item(row):
    item = dict(row)

    json_fields = [
        "categories",
        "tags",
        "ingredients",
        "modifier_groups"
    ]

    for field in json_fields:
        item[field] = json.loads(item[field] or "[]")

    item["popular"] = bool(item["popular"])
    item["price_imputed"] = bool(item["price_imputed"])
    item["calories_imputed"] = bool(item["calories_imputed"])

    if item["image"]:
        item["image"] = urljoin(
            BASE_URL.rstrip("/") + "/",
            item["image"]
        )

    return item


MENU_FIELDS = """
    id, name, primary_category, price,
    calories, description, image, popular,
    categories, tags, ingredients,
    modifier_groups, price_imputed,
    calories_imputed
"""


def get_menu_items(
    category=None,
    search=None,
    popular_only=False
):
    query = f"""
        SELECT {MENU_FIELDS}
        FROM items
        WHERE active = 1
    """

    params = []

    if category:
        query += " AND primary_category = ?"
        params.append(category)

    if search:
        query += """
            AND (
                name LIKE ?
                OR description LIKE ?
                OR ingredients LIKE ?
            )
        """

        search_term = f"%{search}%"

        params.extend([
            search_term,
            search_term,
            search_term
        ])

    if popular_only:
        query += " AND popular = 1"

    query += " ORDER BY popular DESC, name ASC"

    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute(
            query, params
        ).fetchall()

    return [serialize_item(row) for row in rows]


def get_menu_categories():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT
                primary_category AS name,
                COUNT(*) AS item_count
            FROM items
            WHERE active = 1
            GROUP BY primary_category
            ORDER BY primary_category
        """).fetchall()

    return [dict(row) for row in rows]


def get_menu_item_details(item_id):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row

        row = conn.execute(f"""
            SELECT {MENU_FIELDS}
            FROM items
            WHERE id = ? AND active = 1
        """, (item_id,)).fetchone()

    if row is None:
        raise ValueError("Menu item not found")

    return serialize_item(row)

def get_menu_item_by_name(name):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute(f"""
            SELECT {MENU_FIELDS}
            FROM items
            WHERE name = ? COLLATE NOCASE
            AND active = 1
        """, (name,)).fetchall()

    if len(rows) != 1:
        return None

    return serialize_item(rows[0])