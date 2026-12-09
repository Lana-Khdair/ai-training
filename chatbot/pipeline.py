
from retrieval.search import search_always
from chatbot.answer_llm import generate_answer

from chatbot.memory import (
    init_db,
    get_or_create_session,
    load_memory,
    save_turn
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
    session_id: str | None = None
) -> dict:

    # 1. Initialize memory database
    init_db()

    # 2. Resume or create a session
    session_id = get_or_create_session(session_id)

    # 3. Load conversation memory
    memory = load_memory(session_id)

    # 4. Parse and retrieve using memory
    search_result = search_always(
        user_query,
        limit=10,
        memory=memory
    )

    # 5. Generate answer and updated summary
    result = generate_answer(
        user_query,
        search_result,
        memory=memory
    )

    answer = result["answer"]
    updated_summary = result["updated_summary"]

    # 6. Save the conversation
    save_turn(
        session_id=session_id,
        user_message=user_query,
        assistant_message=answer,
        updated_summary=updated_summary
    )

    # 7. Return answer and session ID
    return {
        "session_id": session_id,
        "answer": answer
    }
