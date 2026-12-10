
import json
from pathlib import Path

from app.retrieval.vector_store import search_documents
from app.agent.answer_generator import generate_answer


BASE_DIR = Path(__file__).resolve().parents[2]
TEST_CASES_PATH = Path(__file__).with_name("test_cases.json")


def load_test_cases():
    with open(TEST_CASES_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def evaluate():
    test_cases = load_test_cases()

    retrieval_hits = 0
    answer_hits = 0

    for index, test_case in enumerate(test_cases, start=1):
        question = test_case["question"]

        print(f"\nTest Case {index}: {question}")

        # Use GENERAL access for the evaluation dataset.
        retrieved_sections = search_documents(
            query=question,
            allowed_teams=["GENERAL"],
            top_k=3
        )

        retrieved_text = " ".join(
            section.get("content", "").lower()
            + " "
            + section.get("section_title", "").lower()
            for section in retrieved_sections
        )

        retrieval_keywords = [
            keyword.lower()
            for keyword in test_case["retrieval_keywords"]
        ]

        retrieval_pass = any(
            keyword in retrieved_text
            for keyword in retrieval_keywords
        )

        if retrieval_pass:
            retrieval_hits += 1

        answer = generate_answer(
            question=question,
            retrieved_sections=retrieved_sections,
            allowed_teams=["GENERAL"],
        )

        answer_lower = answer.lower()

        answer_keywords = [
            keyword.lower()
            for keyword in test_case["answer_keywords"]
        ]

        matched_keywords = sum(
            keyword in answer_lower
            for keyword in answer_keywords
        )

        answer_score = (
            matched_keywords / len(answer_keywords)
            if answer_keywords else 0
        )

        if answer_score == 1:
            answer_hits += 1

        print("Retrieved sections:", len(retrieved_sections))
        print("Retrieval result:", "PASS" if retrieval_pass else "FAIL")
        print("Generated answer:", answer)
        print(f"Answer keyword accuracy: {answer_score * 100:.2f}%")

    total = len(test_cases)

    if total == 0:
        print("No evaluation test cases found.")
        return

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Total test cases: {total}")
    print(
        f"Retrieval accuracy: "
        f"{retrieval_hits / total * 100:.2f}%"
    )
    print(
        f"Answer accuracy: "
        f"{answer_hits / total * 100:.2f}%"
    )
    print("========================================")


if __name__ == "__main__":
    evaluate()
