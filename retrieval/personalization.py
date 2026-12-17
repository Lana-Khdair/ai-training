from collections import Counter

from restaurant.customer import load_customer_profile
from restaurant.menu import get_menu_items
from restaurant.orders import get_customer_order_history
from retrieval.search import get_profile_restrictions
from restaurant.menu import get_menu_item_by_name

# Initial recommendation weights
LIKED_INGREDIENT_WEIGHT = 2.0
DISLIKED_INGREDIENT_WEIGHT = -3.0
FAVORITE_CATEGORY_WEIGHT = 2.0
PREFERRED_FLAVOR_WEIGHT = 1.0
POPULARITY_WEIGHT = 0.5

RELEVANCE_WEIGHT = 0.7
PERSONALIZATION_WEIGHT = 0.3


def normalize(values):
    if isinstance(values, str):
        values = [values]

    return {
        value.strip().lower()
        for value in (values or [])
        if isinstance(value, str) and value.strip()
    }


def calculate_preference_score(payload, preferences):
    ingredients = normalize(payload.get("ingredients", []))

    category = str(
        payload.get("primary_category") or ""
    ).strip().lower()

    liked = normalize(
        preferences.get("liked_ingredients", [])
    )

    disliked = normalize(
        preferences.get("disliked_ingredients", [])
    )

    favorites = normalize(
        preferences.get("favorite_categories", [])
    )

    flavors = normalize(
        preferences.get("preferred_flavors", [])
    )

    item_text = " ".join([
        str(payload.get("name") or ""),
        str(payload.get("description") or ""),
        str(payload.get("tags") or "")
    ]).lower()

    score = 0.0

    # Reward liked ingredients
    score += (
        len(ingredients & liked)
        * LIKED_INGREDIENT_WEIGHT
    )

    # Penalize disliked ingredients
    score += (
        len(ingredients & disliked)
        * DISLIKED_INGREDIENT_WEIGHT
    )

    # Reward favorite categories
    if category in favorites:
        score += FAVORITE_CATEGORY_WEIGHT

    # Reward preferred flavors
    for flavor in flavors:
        if flavor in item_text:
            score += PREFERRED_FLAVOR_WEIGHT

    # Small popularity boost
    if payload.get("popular") is True:
        score += POPULARITY_WEIGHT

    return score

def rerank_results(
        search_result,
        customer_profile,
        limit=10,
        customer_id=None
):

    hits = search_result["hits"]

    if not hits:
        return search_result

    preferences = (
        customer_profile or {}
    ).get("preferences", {})

    original_query = search_result["original_query"]

    # Preserve explicit sorting and fallback ranking
    if (
        original_query.get("order_by")
        or search_result.get("fallback")
        or search_result.get("mode") == "nearest"
    ):
        return search_result

    ordered_items, ordered_categories = load_order_signals(
        customer_id
    )

    # No personalization data
    if not any(preferences.values()) and not ordered_items:
        return search_result

    preference_scores = []

    for hit in hits:

        payload = dict(hit["payload"])

        # Resolve the original SQLite menu ID
        if ordered_items:
            menu_item = get_menu_item_by_name(
                payload.get("name", "")
            )

            if menu_item:
                payload["id"] = menu_item["id"]

        # Conversation-based preferences
        score = calculate_preference_score(
            payload,
            preferences
        )

        # Order-history preferences
        score += calculate_order_score(
            payload,
            ordered_items,
            ordered_categories
        )

        preference_scores.append(score)

    min_score = min(preference_scores)
    max_score = max(preference_scores)

    ranked_hits = []

    for index, (hit, preference_score) in enumerate(
        zip(hits, preference_scores)
    ):

        relevance = 1 - index / max(len(hits) - 1, 1)

        normalized_preference = (
            (preference_score - min_score)
            / (max_score - min_score)
            if max_score != min_score
            else 0.5
        )

        final_score = (
            RELEVANCE_WEIGHT * relevance
            + PERSONALIZATION_WEIGHT
            * normalized_preference
        )

        ranked_hits.append({
            **hit,
            "preference_score": preference_score,
            "personalized_score": final_score
        })
    ranked_hits.sort(
        key=lambda hit: hit["personalized_score"],
        reverse=True
    )

    return {
        **search_result,
        "hits": ranked_hits[:limit]
    }

def load_order_signals(customer_id):

    ordered_items = Counter()
    ordered_categories = Counter()

    if customer_id is None:
        return ordered_items, ordered_categories

    menu_by_id = {
        item["id"]: item
        for item in get_menu_items()
    }

    history = get_customer_order_history(customer_id)

    for order in history:

        if order["status"] != "served":
            continue

        for order_item in order["items"]:

            item_id = order_item["menu_item_id"]

            ordered_items[item_id] += 1

            menu_item = menu_by_id.get(item_id)

            if menu_item:
                category = menu_item["primary_category"]
                ordered_categories[category] += 1

    return ordered_items, ordered_categories

def calculate_order_score(
        item,
        ordered_items,
        ordered_categories
):

    item_id = item.get("id")
    category = item.get("primary_category")

    item_score = min(
        ordered_items[item_id] * 2.0,
        6.0
    )

    category_score = min(
        ordered_categories[category] * 1.0,
        3.0
    )

    return item_score + category_score

def get_personalized_recommendations(
            customer_id,
            limit=4,
            extra_exclusions=None
    ):

    profile = load_customer_profile(customer_id)
    preferences = profile.get("preferences", {})

    menu_items = [
        item for item in get_menu_items()
        if not item.get("price_imputed")
    ]

    ordered_items, ordered_categories = load_order_signals(
        customer_id
    )

    excluded = (
            normalize(get_profile_restrictions(profile))
            | normalize(extra_exclusions)
    )

    personalized = (
        any(preferences.values())
        or bool(ordered_items)
        or bool(excluded)
    )

    ranked_items = []

    for item in menu_items:

        ingredients = normalize(
            item.get("ingredients", [])
        )

        if ingredients & excluded:
            continue

        if excluded and not ingredients:
            continue

        score = calculate_preference_score(
            item,
            preferences
        )

        score += calculate_order_score(
            item,
            ordered_items,
            ordered_categories
        )

        ranked_items.append({
            "item": item,
            "score": score
        })

    ranked_items.sort(
        key=lambda entry: entry["score"],
        reverse=True
    )

    if not personalized:
        ranked_items = [
            entry for entry in ranked_items
            if entry["item"].get("popular")
        ]

    return {
        "personalized": personalized,
        "items": [
            entry["item"]
            for entry in ranked_items[:limit]
        ]
    }