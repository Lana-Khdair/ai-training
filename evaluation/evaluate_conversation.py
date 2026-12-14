
import argparse
import json
import time
from pathlib import Path

from chatbot.pipeline import ask_waiter_with_memory
from chatbot.memory import load_memory
import tempfile
from unittest.mock import patch

from evaluation.metrics import (
    evaluate_parsing,
    evaluate_retrieval_result,
    evaluate_response
)
BASE_DIR = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    BASE_DIR / "evaluation" / "datasets" / "conversations.json"
)

RESULTS_PATH = (
    BASE_DIR / "evaluation" / "results"
    / "conversation" / "conversation_results.json"
)

SLEEP = 12

with DATASET_PATH.open(encoding="utf-8") as file:
    CONVERSATIONS = json.load(file)



# ==========================================
# Interactive mode
# ==========================================

def interactive_mode():

    session_id = None

    print("AI Waiter - Conversation Test")
    print("Commands: exit, new, memory")

    while True:

        user_query = input("\nYou: ").strip()

        if not user_query:
            continue

        if user_query.lower() == "exit":
            break

        if user_query.lower() == "new":
            session_id = None
            print("New conversation started.")
            continue

        if user_query.lower() == "memory":

            if session_id:
                memory = load_memory(session_id)

                print("\nSession ID:", session_id)
                print("\nSummary:", memory["summary"])

                print("\nRecent history:")

                for message in memory["history"]:
                    print(
                        message["role"],
                        ":",
                        message["content"]
                    )

            else:
                print("No active conversation.")

            continue

        try:

            result = ask_waiter_with_memory(
                user_query,
                session_id=session_id
            )

            session_id = result["session_id"]

            print("\nWaiter:", result["answer"])

        except Exception as e:
            print("\nError:", e)


# ==========================================
# Save evaluation results
# ==========================================

def save_results(results):

    RESULTS_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(RESULTS_PATH, "w", encoding="utf-8") as f:

        json.dump(
            results,
            f,
            ensure_ascii=False,
            indent=4
        )


# ==========================================
# Entry point
# ==========================================
def evaluate_conversations(conversation_number=None):

    if RESULTS_PATH.exists():
        with RESULTS_PATH.open(encoding="utf-8") as file:
            results = json.load(file)
    else:
        results = {}

    selected = list(enumerate(CONVERSATIONS, start=1))

    if conversation_number is not None:
        selected = [
            (conversation_number,
             CONVERSATIONS[conversation_number - 1])
        ]

    with tempfile.TemporaryDirectory() as temp_dir:

        test_db = Path(temp_dir) / "evaluation.db"

        with patch("chatbot.memory.MEMORY_DB_PATH", test_db):

            for number, conversation in selected:

                case_id = conversation["id"]

                if (
                    conversation_number is None
                    and results.get(case_id, {}).get("status")
                    == "completed"
                ):
                    continue

                session_id = None

                print(f"\n{case_id}: {conversation['name']}")

                report = {
                    "name": conversation["name"],
                    "status": "running",
                    "turns": []
                }

                results[case_id] = report

                turns = conversation["turns"].copy()

                if "new_session_probe" in conversation:
                    turns.append({
                        **conversation["new_session_probe"],
                        "new_session": True
                    })

                for index, turn in enumerate(turns, start=1):

                    query = turn["query"]
                    previous_session = session_id

                    if turn.get("new_session"):
                        session_id = None

                    print(f"\nTurn {index}: {query}")

                    start = time.perf_counter()

                    try:
                        result = ask_waiter_with_memory(
                            query,
                            session_id=session_id,
                            debug=True
                        )

                        session_id = result["session_id"]
                        debug = result["debug"]
                        answer = result["answer"]

                        items = [
                            hit["payload"]
                            for hit in debug["retrieved_items"]
                        ]

                        parsing = evaluate_parsing(
                            turn.get("expected_parsing") or {},
                            debug["parsed_query"]
                        )

                        retrieval = evaluate_retrieval_result(
                            expected=turn.get(
                                "expected_retrieval"
                            ) or {},
                            items=items,
                            dropped=debug["dropped"],
                            margin=debug["margin"],
                            mode=debug["mode"]
                        )

                        response = evaluate_response(
                            turn.get("expected_response") or {},
                            answer
                        )

                        if turn.get("new_session"):
                            session_correct = (
                                session_id != previous_session
                            )
                        else:
                            session_correct = (
                                previous_session is None
                                or session_id == previous_session
                            )

                        memory = load_memory(session_id)

                        turn_result = {
                            "turn": index,
                            "query": query,
                            "expected_behavior": turn.get(
                                "expected_behavior"
                            ),
                            "answer": answer,
                            "session_id": session_id,
                            "session_correct": session_correct,
                            "parsing": parsing,
                            "retrieval": retrieval,
                            "response": response,
                            "actual_parsing": debug["parsed_query"],
                            "retrieved_items": items,
                            "summary": memory["summary"],
                            "critical_constraints": memory[
                                "critical_constraints"
                            ],
                            "response_time_seconds": round(
                                time.perf_counter() - start, 2
                            ),
                            "execution_status": "success"
                        }

                        for stage in [
                            "parsing", "retrieval", "response"
                        ]:
                            print(
                                f"{stage}: "
                                f"{turn_result[stage]['passed']}"
                            )

                        print("Session correct:", session_correct)

                    except Exception as error:

                        report["turns"].append({
                            "turn": index,
                            "query": query,
                            "execution_status": "error",
                            "error": str(error)
                        })

                        report["status"] = "incomplete"

                        save_results(results)

                        print(f"Error: {error}")
                        print("Partial results saved.")
                        return

                    report["turns"].append(turn_result)
                    save_results(results)

                    time.sleep(SLEEP)

                report["status"] = "completed"
                save_results(results)

    print(f"\nResults saved to: {RESULTS_PATH}")

    return results

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--evaluate",
        action="store_true",
        help="Run automated conversation evaluation"
    )

    parser.add_argument(
        "--conversation",
        type=int,
        choices=range(1, len(CONVERSATIONS) + 1),
        help="Evaluate a specific conversation"
    )

    args = parser.parse_args()

    if args.evaluate or args.conversation is not None:
        evaluate_conversations(args.conversation)

    else:
        interactive_mode()


if __name__ == "__main__":
    main()
