from retrieval.search import search_always
from chatbot.answer_llm import generate_answer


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