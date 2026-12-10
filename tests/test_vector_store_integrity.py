import unittest

from app.retrieval.vector_store import (
    find_document_section,
    index_documents,
    verify_collection_integrity,
)


class VectorStoreIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.indexed_chunks = index_documents()

    def test_index_non_zero_chunk_count(self):
        self.assertGreater(self.indexed_chunks, 0)

    def test_collection_integrity(self):
        report = verify_collection_integrity()
        self.assertEqual(report["source_markdown_count"], 12)
        self.assertEqual(report["active_source_document_count"], 11)
        self.assertEqual(report["indexed_document_count"], 11)
        self.assertEqual(report["issues"], [], report["issues"])

    def test_leave_policy_v1_not_in_index(self):
        report = verify_collection_integrity()
        self.assertNotIn(
            "hr_leave_policy_v1.md",
            str(report),
        )
        leave = find_document_section(
            document_name="hr_leave_policy_v2.md",
            section_title="Annual Leave",
            allowed_teams=["HR"],
        )
        self.assertIsNotNone(leave)
        self.assertEqual(leave["doc_id"], "hr-leave-policy")
        self.assertEqual(leave["version"], "2.0")

    def test_handbook_subsection_by_heading_path(self):
        section = find_document_section(
            document_name="employee_handbook.md",
            section_title="1. Welcome and Company Overview",
            allowed_teams=["GENERAL"],
            heading_path=(
                "1. Welcome and Company Overview > 1.1 A Message to New Colleagues"
            ),
        )
        self.assertIsNotNone(section)
        self.assertIn("Welcome to the Company", section["content"])

    def test_handbook_subsection_by_subsection_title(self):
        section = find_document_section(
            document_name="employee_handbook.md",
            section_title="1. Welcome and Company Overview",
            allowed_teams=["GENERAL"],
            subsection_title="1.1 A Message to New Colleagues",
        )
        self.assertIsNotNone(section)
        self.assertEqual(
            section["heading_path"],
            "1. Welcome and Company Overview > 1.1 A Message to New Colleagues",
        )

    def test_section_title_alone_does_not_match_subsection_chunk(self):
        section = find_document_section(
            document_name="employee_handbook.md",
            section_title="1. Welcome and Company Overview",
            allowed_teams=["GENERAL"],
        )
        self.assertIsNone(section)


if __name__ == "__main__":
    unittest.main()