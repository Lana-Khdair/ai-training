
import json
import time
import phonenumbers
from chatbot.memory import connect


def init_customer_db():
    with connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS customers (
                customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone_number TEXT NOT NULL UNIQUE,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );

            CREATE TABLE IF NOT EXISTS customer_profiles (
                customer_id INTEGER PRIMARY KEY,
                allergies TEXT NOT NULL DEFAULT '[]',
                dietary_restrictions TEXT NOT NULL DEFAULT '[]',
                preferences TEXT NOT NULL DEFAULT '{}',
                updated_at REAL NOT NULL,

                FOREIGN KEY (customer_id)
                    REFERENCES customers(customer_id)
                    ON DELETE CASCADE
            );
        """)

def normalize_phone_number(phone_number, region="PS"):
    if not isinstance(phone_number, str):
        raise ValueError("Phone number is required")

    try:
        number = phonenumbers.parse(
            phone_number.strip(),
            region
        )

    except phonenumbers.NumberParseException:
        raise ValueError("Invalid phone number")

    if not phonenumbers.is_valid_number(number):
        raise ValueError("Invalid phone number")

    return phonenumbers.format_number(
        number,
        phonenumbers.PhoneNumberFormat.E164
    )


def identify_customer(phone_number):
    normalized_phone = normalize_phone_number(
        phone_number
    )

    return get_or_create_customer(normalized_phone)

def get_or_create_customer(phone_number):
    phone_number = phone_number.strip()

    if not phone_number:
        raise ValueError("Phone number is required")

    now = time.time()

    with connect() as conn:
        conn.execute("""
            INSERT INTO customers (
                phone_number,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?)
            ON CONFLICT(phone_number) DO NOTHING
        """, (phone_number, now, now))

        customer = conn.execute("""
            SELECT customer_id
            FROM customers
            WHERE phone_number = ?
        """, (phone_number,)).fetchone()

        customer_id = customer["customer_id"]

        conn.execute("""
            INSERT INTO customer_profiles (
                customer_id,
                updated_at
            )
            VALUES (?, ?)
            ON CONFLICT(customer_id) DO NOTHING
        """, (customer_id, now))

    return customer_id


def load_customer_profile(customer_id):
    with connect() as conn:
        profile = conn.execute("""
            SELECT *
            FROM customer_profiles
            WHERE customer_id = ?
        """, (customer_id,)).fetchone()

    if profile is None:
        raise ValueError("Customer profile not found")

    return {
        "customer_id": customer_id,
        "allergies": json.loads(profile["allergies"]),
        "dietary_restrictions": json.loads(
            profile["dietary_restrictions"]
        ),
        "preferences": json.loads(profile["preferences"])
    }


def update_customer_profile(
    customer_id,
    allergies=None,
    dietary_restrictions=None,
    preferences=None
):
    with connect() as conn:
        profile = conn.execute("""
            SELECT *
            FROM customer_profiles
            WHERE customer_id = ?
        """, (customer_id,)).fetchone()

        if profile is None:
            raise ValueError("Customer profile not found")

        conn.execute("""
            UPDATE customer_profiles
            SET allergies = ?,
                dietary_restrictions = ?,
                preferences = ?,
                updated_at = ?
            WHERE customer_id = ?
        """, (
            json.dumps(allergies, ensure_ascii=False)
            if allergies is not None
            else profile["allergies"],

            json.dumps(dietary_restrictions, ensure_ascii=False)
            if dietary_restrictions is not None
            else profile["dietary_restrictions"],

            json.dumps(preferences, ensure_ascii=False)
            if preferences is not None
            else profile["preferences"],

            time.time(),
            customer_id
        ))


def merge_profile_updates(customer_id, updates):
    if not isinstance(updates, dict):
        return

    profile = load_customer_profile(customer_id)
    preferences = profile["preferences"]

    def clean_values(values):
        if not isinstance(values, list):
            return []

        return [
            value.strip().lower()
            for value in values
            if isinstance(value, str) and value.strip()
        ]

    def merge_values(existing, new):
        return list(dict.fromkeys(
            clean_values(existing) + clean_values(new)
        ))

    preference_fields = [
        "liked_ingredients",
        "disliked_ingredients",
        "favorite_categories",
        "preferred_flavors"
    ]

    for field in preference_fields:
        new_values = clean_values(updates.get(field, []))

        if new_values:
            preferences[field] = merge_values(
                preferences.get(field, []),
                new_values
            )

    # Resolve conflicting ingredient preferences.
    # The latest explicit preference takes priority.
    new_likes = clean_values(
        updates.get("liked_ingredients", [])
    )

    new_dislikes = clean_values(
        updates.get("disliked_ingredients", [])
    )

    if new_likes:
        preferences["disliked_ingredients"] = [
            value
            for value in preferences.get(
                "disliked_ingredients", []
            )
            if value.lower() not in new_likes
        ]

    if new_dislikes:
        preferences["liked_ingredients"] = [
            value
            for value in preferences.get(
                "liked_ingredients", []
            )
            if value.lower() not in new_dislikes
        ]

    # Merge explicitly declared allergies
    allergies = merge_values(
        profile["allergies"],
        updates.get("allergies", [])
    )

    # Merge persistent dietary restrictions
    dietary_restrictions = merge_values(
        profile["dietary_restrictions"],
        updates.get("dietary_restrictions", [])
    )

    # Save the updated customer profile
    update_customer_profile(
        customer_id,
        allergies=allergies,
        dietary_restrictions=dietary_restrictions,
        preferences=preferences
    )
