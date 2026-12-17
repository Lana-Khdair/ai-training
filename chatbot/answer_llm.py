import json
import logging

from groq import Groq
from config.settings import (
    GROQ_API_KEY,
    GROQ_GENERATION_MODEL,
    GENERATION_TEMPERATURE,
    GENERATION_REASONING_EFFORT,
)
from prompts.generation_prompt import (
    SYSTEM,
    MEMORY_OUTPUT,
    FINAL_VALIDATION,
)
import re
from restaurant.menu import get_menu_item_by_name
logger = logging.getLogger(__name__)

client = Groq(api_key=GROQ_API_KEY)

#This function prepares the retrieved information for the generation LLM.
def build_context(search_result: dict) -> dict:
    items = []

    for hit in search_result["hits"]:
        item = dict(hit["payload"])

        menu_item = get_menu_item_by_name(
            item.get("name", "")
        )

        if menu_item:
            item["id"] = menu_item["id"]

        items.append(item)

    return {
        "original_query": search_result["original_query"],
        "search_query": search_result["query"],
        "mode": search_result["mode"],
        "items": items,
        "fallback": search_result["fallback"],
        "dropped": search_result["dropped"],
        "margin": search_result["margin"],
    }

def detect_response_language(text: str) -> str:

    arabic_count = len(
        re.findall(r"[\u0621-\u063A\u0641-\u064A]", text)
    )

    english_count = len(
        re.findall(r"[a-zA-Z]", text)
    )

    if arabic_count > 0 and arabic_count >= english_count:
        return "Arabic"

    return "English"

def generate_answer(
            user_query: str,
            search_result: dict,
            memory: dict | None = None,
            customer_profile: dict | None = None
    ) -> str | dict:
    context = build_context(search_result)

    request_data = {
        "customer_message": user_query,
        "response_language": detect_response_language(user_query),
        "menu_context": context
    }

    if memory is not None:
        request_data["conversation_memory"] = memory

    if memory is not None and customer_profile is not None:
        request_data["customer_profile"] = {
            "allergies": customer_profile.get("allergies", []),
            "dietary_restrictions": customer_profile.get(
                "dietary_restrictions", []
            ),
            "preferences": customer_profile.get("preferences", {})
        }

    user_message = json.dumps(
        request_data,
        ensure_ascii=False
    )

    options = {}

    if memory is not None:
        options["response_format"] = {
            "type": "json_object"
        }

    system_prompt = SYSTEM

    if memory is not None:
        system_prompt += "\n\n" + MEMORY_OUTPUT

    system_prompt += "\n\n" + FINAL_VALIDATION
    response = client.chat.completions.create(
        model=GROQ_GENERATION_MODEL,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_message
            }
        ],
        temperature=GENERATION_TEMPERATURE,
        reasoning_effort=GENERATION_REASONING_EFFORT,
        **options
    )

    if response.usage:
        logger.info(
            "Generation LLM tokens used: %s",
            response.usage.total_tokens
        )

    content = response.choices[0].message.content

    if not content or not content.strip():
        raise ValueError(
            "Generation LLM returned an empty response"
        )

    # Existing single-turn behavior
    if memory is None:
        return content.strip()

    # Conversation memory behavior
    result = json.loads(content)

    if not isinstance(result, dict):
        raise ValueError("Expected a JSON object")

    answer = result.get("answer")
    summary = result.get("updated_summary")

    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Invalid generated answer")

    if not isinstance(summary, str):
        raise ValueError(
            f"Invalid conversation summary. "
            f"LLM returned: {content!r}"
        )

    valid_ids = {
        item["id"]
        for item in context["items"]
        if isinstance(item.get("id"), str)
    }

    recommended_ids = result.get(
        "recommended_item_ids", []
    )

    if not isinstance(recommended_ids, list):
        recommended_ids = []

    recommended_ids = list(dict.fromkeys(
        item_id
        for item_id in recommended_ids
        if isinstance(item_id, str)
        and item_id in valid_ids
    ))

    output = {
        "answer": answer.strip(),
        "updated_summary": summary.strip(),
        "recommended_item_ids": recommended_ids
    }

    return output