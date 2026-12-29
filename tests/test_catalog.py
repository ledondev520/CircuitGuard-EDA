import unittest

from circuitguard.bom_optimizer import bom_comparison, optimize
from circuitguard.catalog import material_rows, material_summary
from circuitguard.examples import example
from circuitguard.parsers import normalize


class Catalog(unittest.TestCase):
    def test_catalog_is_large_and_provenance_is_explicit(self):
        rows = material_rows()
        summary = material_summary()
        self.assertGreaterEqual(len(rows), 100)
        self.assertEqual(summary["total"], len(rows))
        self.assertEqual(summary["verified_snapshot"], 19)
        self.assertEqual(summary["automatic_substitution_rows"], 3)
        for row in rows:
            self.assertTrue(row["key"] and row["parameter_basis"] and row["safety_boundary"])
            if row["verification"] == "manual_review":
                self.assertFalse(row["lcsc"])
                self.assertFalse(row["automatic_substitution"])

    def test_comparison_has_per_item_boundary(self):
        raw = example("05-rs485")
        board = normalize(raw)
        result = optimize(board)
        comparison = bom_comparison(board, result)
        self.assertEqual(comparison["summary"]["changed_lines"], 3)
        changed = [row for row in comparison["items"] if row["changed"]]
        self.assertTrue(all(row["engineering_check"]["safety_boundary"] for row in changed))
        self.assertTrue(all(row["engineering_check"]["status"] == "candidate_requires_engineering_review" for row in changed))
        raw_comparison = bom_comparison(raw)
        self.assertEqual(raw_comparison["summary"], comparison["summary"])
