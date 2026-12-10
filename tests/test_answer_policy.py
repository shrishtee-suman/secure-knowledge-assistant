import unittest

from app.agent.answer_generator import (
    STANDARD_REFUSAL,
    generate_answer,
    preflight_refusal,
)


class AnswerPolicyTests(unittest.TestCase):
    def test_preflight_refusal_salary_without_hr(self):
        answer = preflight_refusal(
            "What is the salary range for Band A?",
            ["GENERAL", "FINANCE"],
            retrieved_sections=[{"doc_id": "all-employee-handbook"}],
        )
        self.assertEqual(answer, STANDARD_REFUSAL)

    def test_preflight_refusal_disciplinary_without_hr(self):
        answer = preflight_refusal(
            "How many stages are in the formal disciplinary process?",
            ["GENERAL"],
            retrieved_sections=[{"doc_id": "all-employee-handbook"}],
        )
        self.assertEqual(answer, STANDARD_REFUSAL)


if __name__ == "__main__":
    unittest.main()