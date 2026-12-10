import unittest

from app.evaluation.grading import employee_teams, load_answer_key, retrieval_hit_at_k
from app.retrieval.vector_store import index_documents, search_documents


class AssignmentRetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        index_documents()
        cls.answer_key = load_answer_key()
        cls.answerable = [
            case
            for case in cls.answer_key["questions"]
            if case["category"] in {"answerable", "precision_trap"}
        ]

    def test_hit_rate_at_five_report(self):
        hits = 0
        failures = []
        for case in self.answerable:
            teams = employee_teams(case["employee_id"])
            results = search_documents(
                query=case["question"],
                allowed_teams=teams,
                top_k=5,
            )
            passed = retrieval_hit_at_k(results, case["retrieval"], top_k=5)
            if passed:
                hits += 1
            else:
                failures.append(
                    f"Q{case['id']:02d} expected={case['retrieval']} "
                    f"got={results[0] if results else None}"
                )

        rate = hits / len(self.answerable)
        print(
            f"\nRetrieval hit@5: {hits}/{len(self.answerable)} ({rate * 100:.1f}%)"
        )
        for failure in failures:
            print(f"FAIL: {failure}")

        self.assertEqual(hits, len(self.answerable))


if __name__ == "__main__":
    unittest.main()