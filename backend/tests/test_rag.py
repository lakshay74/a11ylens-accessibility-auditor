"""Focused tests for curated axe-to-WCAG retrieval mappings."""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.rag import RULE_TO_CRITERIA, load_criteria, retrieve_criteria


class RetrievalMappingTests(unittest.TestCase):
    def test_recorded_fixture_rules_keep_their_curated_wcag_references(self) -> None:
        run_path = Path(__file__).resolve().parents[2] / "evaluation" / "RUN_2026-11-28.json"
        with run_path.open(encoding="utf-8") as run_file:
            run = json.load(run_file)

        rules = run["fixtures"]["intentional-issues.html"]["violations"]
        available_criteria = {criterion["id"] for criterion in load_criteria()}
        with patch("backend.rag._get_vector_backend", return_value=None):
            for rule in rules:
                rule_id = rule["id"]
                with self.subTest(rule_id=rule_id):
                    self.assertIn(rule_id, RULE_TO_CRITERIA)
                    mapped = set(RULE_TO_CRITERIA[rule_id])
                    self.assertTrue(mapped <= available_criteria)

                    result = retrieve_criteria(rule_id, "Fixture rule description.")
                    returned = {criterion["id"] for criterion in result.criteria}
                    self.assertTrue(mapped <= returned)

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
