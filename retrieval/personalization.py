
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


def rerank_results(search_result, customer_profile, limit=10):
    hits = search_result["hits"]

    if not customer_profile or not hits:
        return search_result

    preferences = customer_profile.get("preferences", {})

    if not any(preferences.values()):
        return search_result

    original_query = search_result["original_query"]

    # Preserve price/calorie sorting and fallback ranking
    if (
        original_query.get("order_by")
        or search_result.get("fallback")
        or search_result.get("mode") == "nearest"
    ):
        return search_result

    preference_scores = [
        calculate_preference_score(
            hit["payload"], preferences
        )
        for hit in hits
    ]

    min_score = min(preference_scores)
    max_score = max(preference_scores)

    ranked_hits = []

    for index, (hit, preference_score) in enumerate(
        zip(hits, preference_scores)
    ):
        # Preserve original retrieval order as relevance
        relevance = 1 - index / max(len(hits) - 1, 1)

        # Normalize preference scores to [0, 1]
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
