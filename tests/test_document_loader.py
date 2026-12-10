import unittest
from pathlib import Path

from app.ingestion.document_loader import (
    REQUIRED_FRONT_MATTER_FIELDS,
    discover_markdown_files,
    load_all_documents,
    load_document,
    normalize_team,
    parse_front_matter,
    summarize_documents,
)

EXPECTED_METADATA = {
    "documents/FINANCE/finance_audit_checklist.md": {
        "title": "Internal Audit Checklist",
        "doc_id": "finance-audit-checklist",
        "team": "finance",
        "date": "2026-04-05",
        "version": "1.0",
    },
    "documents/FINANCE/finance_budget_approval.md": {
        "title": "Budget and Purchase Approval Guideline",
        "doc_id": "finance-budget-approval",
        "team": "finance",
        "date": "2025-11-20",
        "version": "1.4",
    },
    "documents/FINANCE/finance_expense_policy.md": {
        "title": "Travel and Expense Policy",
        "doc_id": "finance-expense-policy",
        "team": "finance",
        "date": "2026-02-01",
        "version": "2.0",
    },
    "documents/GENERAL/all_code_of_conduct.md": {
        "title": "Code of Conduct",
        "doc_id": "all-code-of-conduct",
        "team": "all",
        "date": "2026-01-05",
        "version": "3.0",
    },
    "documents/GENERAL/all_incident_runbook.md": {
        "title": "Incident Response Runbook",
        "doc_id": "all-incident-runbook",
        "team": "all",
        "date": "2026-03-20",
        "version": "2.0",
    },
    "documents/GENERAL/all_it_security_handbook.md": {
        "title": "IT Security Handbook",
        "doc_id": "all-it-security-handbook",
        "team": "all",
        "date": "2026-05-12",
        "version": "2.2",
    },
    "documents/GENERAL/all_office_holiday_list.md": {
        "title": "Office Hours and Holiday List 2026",
        "doc_id": "all-office-holiday-list",
        "team": "all",
        "date": "2026-01-02",
        "version": "1.0",
    },
    "documents/GENERAL/employee_handbook.md": {
        "title": "Employee Handbook 2026",
        "doc_id": "all-employee-handbook",
        "team": "all",
        "date": "2026-01-10",
        "version": "4.0",
    },
    "documents/HR/hr_disciplinary_process.md": {
        "title": "Disciplinary Process",
        "doc_id": "hr-disciplinary-process",
        "team": "hr",
        "date": "2025-06-10",
        "version": "1.2",
    },
    "documents/HR/hr_leave_policy_v1.md": {
        "title": "Leave Policy",
        "doc_id": "hr-leave-policy",
        "team": "hr",
        "date": "2024-02-01",
        "version": "1.0",
    },
    "documents/HR/hr_leave_policy_v2.md": {
        "title": "Leave Policy",
        "doc_id": "hr-leave-policy",
        "team": "hr",
        "date": "2026-01-15",
        "version": "2.0",
    },
    "documents/HR/hr_salary_bands.md": {
        "title": "Salary Bands and Compensation",
        "doc_id": "hr-salary-bands",
        "team": "hr",
        "date": "2026-03-01",
        "version": "3.1",
    },
}


class DocumentLoaderTests(unittest.TestCase):
    def test_discovers_twelve_markdown_files(self):
        files = discover_markdown_files()
        self.assertEqual(len(files), 12)

    def test_all_twelve_front_matter_metadata(self):
        files = discover_markdown_files()
        paths = {str(path) for path in files}
        self.assertEqual(paths, set(EXPECTED_METADATA.keys()))

        for path_str, expected in EXPECTED_METADATA.items():
            text = Path(path_str).read_text(encoding="utf-8")
            metadata, body = parse_front_matter(text)
            for field in REQUIRED_FRONT_MATTER_FIELDS:
                self.assertIn(field, metadata)
                self.assertTrue(str(metadata[field]).strip())
            for field, value in expected.items():
                self.assertEqual(metadata[field], value)
            self.assertTrue(body.strip())

    def test_leave_policy_keeps_latest_version_only_in_index_chunks(self):
        documents = load_all_documents()
        leave_chunks = [
            chunk for chunk in documents if chunk["doc_id"] == "hr-leave-policy"
        ]
        self.assertTrue(leave_chunks)
        self.assertTrue(all(chunk["version"] == "2.0" for chunk in leave_chunks))
        self.assertNotIn("20 days", " ".join(c["content"] for c in leave_chunks))

    def test_team_from_front_matter_not_folder(self):
        handbook = load_document(Path("documents/GENERAL/employee_handbook.md"))
        self.assertTrue(handbook)
        self.assertEqual(handbook[0]["team"], "GENERAL")

    def test_handbook_has_subsection_chunks(self):
        handbook = load_document(Path("documents/GENERAL/employee_handbook.md"))
        numbered = [
            chunk
            for chunk in handbook
            if chunk["subsection_title"].startswith("1.1")
        ]
        self.assertEqual(len(numbered), 1)
        self.assertIn("Welcome to the Company", numbered[0]["content"])
        self.assertEqual(
            numbered[0]["heading_path"],
            "1. Welcome and Company Overview > 1.1 A Message to New Colleagues",
        )

    def test_version_filter_summary(self):
        summaries, skipped = summarize_documents()
        self.assertEqual(len(summaries), 11)
        self.assertTrue(
            any("hr_leave_policy_v1.md" in path for path in skipped)
        )

    def test_code_of_conduct_standard_yaml(self):
        metadata, _ = parse_front_matter(
            Path("documents/GENERAL/all_code_of_conduct.md").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(metadata["doc_id"], "all-code-of-conduct")
        self.assertEqual(normalize_team(metadata["team"]), "GENERAL")


if __name__ == "__main__":
    unittest.main()