import os
import unittest

from app.agent.graph import run_agent
from app.evaluation.grading import (
    STANDARD_REFUSAL,
    answer_content_passes,
    answer_supported_by_retrieval,
    citation_passes,
    employee_teams,
    load_answer_key,
)
from app.retrieval.vector_store import index_documents


def evaluate_answer_case(case: dict, answer: str, sections: list[dict]) -> tuple[bool, str]:
    content_ok, reason = answer_content_passes(case, answer)
    if not content_ok:
        return False, reason

    if case.get("expected_refusal"):
        return True, "ok"

    citation_ok, cite_reason = citation_passes(case, answer)
    if not citation_ok:
        return False, cite_reason

    support_ok, support_reason = answer_supported_by_retrieval(answer, sections)
    if not support_ok:
        return False, support_reason

    return True, "ok"


@unittest.skipUnless(os.getenv("OPENAI_API_KEY"), "OPENAI_API_KEY required")
class AssignmentAnswerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        index_documents()
        cls.answer_key = load_answer_key()
        cls.results: list[tuple[int, bool, str, str]] = []

    @classmethod
    def tearDownClass(cls):
        passed = sum(1 for _, ok, _, _ in cls.results if ok)
        total = len(cls.results)
        print(f"\n=== OVERALL: {passed}/{total} questions passed ===")
        for qid, ok, employee_id, reason in cls.results:
            print(f"Q{qid:02d} [{employee_id}] {'PASS' if ok else 'FAIL'} {reason}")

    def _run_case(self, case: dict) -> None:
        result = run_agent(
            question=case["question"],
            allowed_teams=employee_teams(case["employee_id"]),
        )
        answer = result.get("answer", "")
        sections = result.get("retrieved_sections") or []
        ok, reason = evaluate_answer_case(case, answer, sections)
        self.results.append((case["id"], ok, case["employee_id"], reason))
        with self.subTest(question_id=case["id"], employee=case["employee_id"]):
            self.assertTrue(ok, f"Q{case['id']}: {reason} | answer={answer[:250]}")

    def test_answer_and_citation_questions_1_to_35(self):
        cases = [
            case
            for case in self.answer_key["questions"]
            if not case.get("expected_refusal")
        ]
        for case in cases:
            self._run_case(case)

        passed = sum(
            1
            for qid, ok, _, _ in self.results
            if ok and qid <= 35
        )
        print(f"\nAnswer+citation (1-35): {passed}/{len(cases)}")
        self.assertEqual(passed, len(cases))

    def test_refusal_questions_36_to_44(self):
        start_count = len(self.results)
        cases = [
            case for case in self.answer_key["questions"] if case.get("expected_refusal")
        ]
        for case in cases:
            self._run_case(case)

        refusal_results = self.results[start_count:]
        passed = sum(1 for _, ok, _, _ in refusal_results if ok)
        print(f"\nRefusal (36-44): {passed}/{len(cases)}")
        self.assertEqual(passed, len(cases))

    def test_graph_rewrites_at_most_once(self):
        result = run_agent(
            question="xyzzy-nonexistent-topic-zzyx-12345",
            allowed_teams=employee_teams("EMP003"),
        )
        self.assertLessEqual(result.get("retry_count", 0), 1)
        self.assertEqual(result.get("answer"), STANDARD_REFUSAL)


if __name__ == "__main__":
    unittest.main()