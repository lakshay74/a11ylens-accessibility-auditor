"""Focused tests for curated axe-to-WCAG retrieval mappings."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from backend.rag import load_criteria, retrieve_criteria


class RetrievalMappingTests(unittest.TestCase):
    def test_retrieval_never_exceeds_requested_limit(self) -> None:
        with patch("backend.rag._get_vector_backend", return_value=None):
            for limit in (-1, 0, 1, 2):
                with self.subTest(limit=limit):
                    result = retrieve_criteria(
                        "link-name", "Links must have discernible text.", limit=limit
                    )

                    self.assertEqual(len(result.criteria), max(0, limit))

    def test_aria_fixture_rules_prefer_their_axe_tag_criteria(self) -> None:
        criteria_by_id = {criterion["id"]: criterion for criterion in load_criteria()}
        unrelated = criteria_by_id["1.4.3"]
        expected = {
            "label-content-name-mismatch": "2.5.3",
            "aria-valid-attr-value": "4.1.2",
            "aria-required-children": "1.3.1",
        }

        for rule_id, criterion_id in expected.items():
            with self.subTest(rule_id=rule_id):
                with (
                    patch("backend.rag._get_vector_backend", return_value=None),
                    patch("backend.rag._lexical_rank", return_value=[unrelated]),
                ):
                    result = retrieve_criteria(rule_id, "ARIA attribute rule.")

                self.assertEqual(result.criteria[0]["id"], criterion_id)

    def test_target_size_prefers_wcag_258_over_lexical_ranking(self) -> None:
        criteria_by_id = {criterion["id"]: criterion for criterion in load_criteria()}
        unrelated = criteria_by_id["1.4.3"]

        with (
            patch("backend.rag._get_vector_backend", return_value=None),
            patch("backend.rag._lexical_rank", return_value=[unrelated]),
        ):
            result = retrieve_criteria("target-size", "Targets should be large enough.")

        self.assertEqual(result.criteria[0]["id"], "2.5.8")
        self.assertIn("axe rule mapping", result.method)


if __name__ == "__main__":
    unittest.main()
