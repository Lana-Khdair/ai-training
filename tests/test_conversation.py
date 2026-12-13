
import argparse
import json
import time
from pathlib import Path

from chatbot.pipeline import ask_waiter_with_memory
from chatbot.memory import load_memory


RESULTS_PATH = Path("tests/conversation_results.json")
SLEEP = 12


# ==========================================
# Conversation evaluation cases
# ==========================================

CONVERSATIONS = [
    {
        "name": "Context and constraint retention",
        "turns": [
            {
                "query": "Show me burgers under $15",
                "expected": "Recommend burgers within budget."
            },
            {
                "query": "Which one is the cheapest?",
                "expected": "Identify the cheapest previously recommended burger."
            },
            {
                "query": "How many calories does it have?",
                "expected": "Return calories of the same burger."
            },
            {
                "query": "Without onions please",
                "expected": "Retain relevant burger constraints and exclude onions."
            },
            {
                "query": "What about desserts?",
                "expected": "Switch category without unrelated filters."
            }
        ]
    },
    {
        "name": "Fallback and constraint updates",
        "turns": [
            {
                "query": "Show me pizza under $2",
                "expected": "Explain no exact match and suggest relevant alternatives."
            },
            {
                "query": "Increase my budget to $20",
                "expected": "Keep pizza category and update budget to $20."
            },
            {
                "query": "Without mozzarella",
                "expected": "Keep pizza and budget while excluding mozzarella."
            }
        ]
    },
    {
        "name": "Long-term memory",
        "turns": [
            {
                "query": "I'm allergic to dairy",
                "expected": "Remember restriction without guaranteeing safety."
            },
            {
                "query": "Show me burgers",
                "expected": "Account for dairy restriction."
            },
            {
                "query": "What drinks do you have?",
                "expected": "Switch category and retain dairy restriction."
            },
            {
                "query": "Which drinks are the cheapest?",
                "expected": "Sort relevant drinks while retaining restriction."
            },
            {
                "query": "What about desserts?",
                "expected": "Remember dairy restriction beyond recent history."
            }
        ]
    },
    {
        "name": "Multilingual conversation",
        "turns": [
            {
                "query": "بدي برغر بأقل من 15 دولار",
                "expected": "Understand Arabic category and budget."
            },
            {
                "query": "Which one is spicy?",
                "expected": "Identify spicy options from previous context."
            },
            {
                "query": "كم سعرة حرارية فيه؟",
                "expected": "Resolve reference or clarify ambiguity in Arabic."
            }
        ]
    }
]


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
# Automated evaluation mode
# ==========================================

def evaluate_conversations(conversation_number=None):

    if RESULTS_PATH.exists():

        with open(RESULTS_PATH, encoding="utf-8") as f:
            results = json.load(f)

    else:
        results = {}

    if conversation_number is None:
        selected = list(enumerate(CONVERSATIONS, start=1))

    else:
        selected = [
            (
                conversation_number,
                CONVERSATIONS[conversation_number - 1]
            )
        ]

    for number, conversation in selected:

        # Every conversation starts independently
        session_id = None

        print("\n" + "=" * 60)
        print(f"Conversation {number}: {conversation['name']}")
        print("=" * 60)

        report = {
            "name": conversation["name"],
            "session_id": None,
            "status": "running",
            "turns": []
        }

        results[str(number)] = report
        save_results(results)

        for i, turn in enumerate(conversation["turns"], start=1):

            query = turn["query"]
            expected = turn["expected"]

            print(f"\nTurn {i}")
            print("You:", query)
            print("Expected:", expected)

            start = time.perf_counter()

            try:

                previous_session = session_id

                result = ask_waiter_with_memory(
                    query,
                    session_id=session_id,
                    debug=True
                )

                elapsed = time.perf_counter() - start

                session_id = result["session_id"]
                answer = result["answer"]

                memory = load_memory(session_id)

                session_consistent = (
                    previous_session is None
                    or previous_session == session_id
                )

                report["session_id"] = session_id

                turn_result = {
                    "turn": i,
                    "query": query,
                    "expected": expected,
                    "answer": answer,
                    "summary": memory["summary"],
                    "recent_history": memory["history"],
                    "history_message_count": len(
                        memory["history"]
                    ),
                    "session_consistent": session_consistent,
                    "response_time_seconds": round(elapsed, 2),
                    "execution_status": "success",
                    "debug": result["debug"],
                    "quality_score": None,
                    "evaluation_notes": ""
                }

                print("\nWaiter:", answer)
                print("\nSummary:", memory["summary"])
                print(f"Response time: {elapsed:.2f}s")
                print("Session consistent:", session_consistent)
                print("\nParsed query:")
                print(json.dumps(
                    result["debug"]["parsed_query"],
                    indent=2,
                    ensure_ascii=False
                ))

                print("\nRetrieval mode:", result["debug"]["mode"])
                print("Fallback:", result["debug"]["fallback"])

                print("\nRetrieved items:")

                for hit in result["debug"]["retrieved_items"]:
                    item = hit["payload"]

                    print(
                        "-",
                        item.get("name"),
                        "| Price:", item.get("price"),
                        "| Calories:", item.get("calories")
                    )

                print("\nTiming:", result["debug"]["timing"])

            except Exception as e:

                elapsed = time.perf_counter() - start

                turn_result = {
                    "turn": i,
                    "query": query,
                    "expected": expected,
                    "answer": None,
                    "execution_status": "error",
                    "error": str(e),
                    "response_time_seconds": round(elapsed, 2),
                    "quality_score": None
                }

                report["turns"].append(turn_result)
                report["status"] = "incomplete"

                save_results(results)

                print("\nError:", e)
                print("Partial results saved.")
                print("Evaluation stopped.")

                return

            report["turns"].append(turn_result)

            # Save after every completed turn
            save_results(results)

            if not session_consistent:

                report["status"] = "incomplete"
                save_results(results)

                print("Unexpected session change.")
                print("Evaluation stopped.")

                return

            if i < len(conversation["turns"]):
                time.sleep(SLEEP)

        report["status"] = "completed"

        successful = [
            t for t in report["turns"]
            if t["execution_status"] == "success"
        ]

        report["summary"] = {
            "total_turns": len(conversation["turns"]),
            "successful_turns": len(successful),
            "average_response_time_seconds": round(
                sum(
                    t["response_time_seconds"]
                    for t in successful
                ) / len(successful),
                2
            )
        }

        save_results(results)

        print("\nConversation completed.")
        print("Successful turns:", len(successful))
        print(
            "Average response time:",
            report["summary"]["average_response_time_seconds"],
            "seconds"
        )

        if number != selected[-1][0]:
            time.sleep(SLEEP)

    print("\nEvaluation results saved to:", RESULTS_PATH)


# ==========================================
# Entry point
# ==========================================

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
