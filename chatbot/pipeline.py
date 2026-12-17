import re
from retrieval.search import search_always
from chatbot.answer_llm import generate_answer
import time
from retrieval.personalization import (
    rerank_results,
    get_personalized_recommendations
)
from chatbot.memory import (
    init_db,
    get_or_create_session,
    load_memory,
    save_turn
)
from restaurant.customer import (
    load_customer_profile,
    merge_profile_updates
)

# Existing single-turn pipeline
def ask_waiter(user_query: str) -> str:

    search_result = search_always(
        user_query,
        limit=10
    )

    answer = generate_answer(
        user_query,
        search_result
    )

    return answer


# New conversation-aware pipeline
def ask_waiter_with_memory(
            user_query: str,
            session_id: str | None = None,
            debug: bool = False,
            customer_id: int | None = None
    ) -> dict:

    # 1. Initialize memory database
    init_db()

    # 2. Resume or create a session
    session_id = get_or_create_session(
        session_id=session_id,
        customer_id=customer_id
    )
    # 3. Load conversation memory
    memory = load_memory(session_id)
    # Load persistent customer profile
    customer_profile = (
        load_customer_profile(customer_id)
        if customer_id is not None
        else None
    )
    # 4. Parse and retrieve using memory
    search_start = time.perf_counter()

    search_result = search_always(
        user_query,
        limit=10,
        memory=memory,
        customer_profile=customer_profile
    )

    # Existing personalization
    parsed_query = search_result["original_query"]

    # Check whether the request is a general recommendation
    general_recommendation = (
            parsed_query.get("recommendation_intent")
            and not parsed_query.get("semantic_text")
            and not parsed_query.get("category")
            and not parsed_query.get("include_ingredients")
            and not parsed_query.get("popular_only")
            and not parsed_query.get("order_by")
            and all(
        parsed_query.get(field) is None
        for field in (
            "price_min",
            "price_max",
            "calories_min",
            "calories_max"
        )
    )
    )

    if general_recommendation and customer_id is not None:

        recommendations = get_personalized_recommendations(
            customer_id=customer_id,
            limit=4,
            extra_exclusions=parsed_query.get(
                "exclude_ingredients", []
            )
        )

        items = recommendations["items"]

        search_result = {
            **search_result,
            "mode": "filters",
            "query": parsed_query,
            "hits": [
                {
                    "id": item["id"],
                    "score": None,
                    "payload": item
                }
                for item in items
            ],
            "fallback": None if items else "No results found.",
            "dropped": [],
            "margin": None
        }

    else:

        # Normal search personalization
        search_result = rerank_results(
            search_result,
            customer_profile,
            limit=10,
            customer_id=customer_id
        )

    search_time = time.perf_counter() - search_start

    # Get the combined persistent restrictions
    critical_constraints = search_result["original_query"][
        "critical_constraints"
    ]

    # Make updated restrictions available to answer generation
    generation_memory = {
        **memory,
        "critical_constraints": critical_constraints
    }

    # 5. Generate answer and updated summary
    generation_start = time.perf_counter()

    result = generate_answer(
        user_query,
        search_result,
        memory=generation_memory,
        customer_profile=customer_profile
    )

    generation_time = time.perf_counter() - generation_start

    answer = result["answer"]

    # Detect saved and newly declared allergies
    saved_allergies = (
        (customer_profile or {}).get("allergies", [])
    )

    new_allergies = parsed_query.get(
        "profile_updates", {}
    ).get("allergies", [])

    has_allergies = bool(saved_allergies or new_allergies)

    # Always provide a safety notice with allergy-related recommendations
    if has_allergies and (
            search_result["hits"] or new_allergies
    ):
        arabic_count = len(re.findall(
            r"[\u0621-\u063A\u0641-\u064A]", user_query
        ))
        english_count = len(re.findall(
            r"[a-zA-Z]", user_query
        ))

        if arabic_count > 0 and arabic_count >= english_count:
            warning = (
                "تنبيه: يرجى التأكد من المكونات الكاملة "
                "واحتمالية التلامس مع مسببات الحساسية "
                "مع موظفي المطعم قبل الطلب."
            )
        else:
            warning = (
                "Allergy notice: Please confirm the full "
                "ingredients and possible cross-contact "
                "with restaurant staff before ordering."
            )

        answer += "\n\n" + warning

    updated_summary = result["updated_summary"].strip()
    # Preserve previous memory if summary is empty
    if not updated_summary:
        updated_summary = memory["summary"]

    # 6. Save the conversation
    save_turn(
        session_id=session_id,
        user_message=user_query,
        assistant_message=answer,
        updated_summary=updated_summary,
        critical_constraints=critical_constraints
    )
    # Save long-term preferences extracted by the parser
    profile_updates = parsed_query.get("profile_updates", {})

    if customer_id is not None and any(profile_updates.values()):
        merge_profile_updates(
            customer_id,
            profile_updates
        )
    # 7. Prepare response
    response = {
        "session_id": session_id,
        "answer": answer,
        "recommended_item_ids": result.get(
            "recommended_item_ids", []
        ),
        "retrieved_items": [
            hit["payload"]
            for hit in search_result["hits"]
        ],
        "fallback": search_result["fallback"],
        "mode": search_result["mode"]
    }

    # Include diagnostics only when requested
    if debug:
        response["debug"] = {
            "memory_before": memory,
            "parsed_query": search_result["original_query"],
            "search_query": search_result["query"],
            "mode": search_result["mode"],
            "fallback": search_result["fallback"],
            "dropped": search_result["dropped"],
            "margin": search_result["margin"],
            "retrieved_items": search_result["hits"],
            "generated_summary": result["updated_summary"],
            "profile_updates": profile_updates,
            "timing": {
                "parsing_and_retrieval_seconds": round(
                    search_time, 2
                ),
                "generation_seconds": round(
                    generation_time, 2
                )
            }
        }

    return response
