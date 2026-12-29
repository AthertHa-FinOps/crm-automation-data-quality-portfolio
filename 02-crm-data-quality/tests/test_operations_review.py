"""Regression and acceptance checks for the fictional operations review."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from operations_review import FIXTURE, review_cases


class OperationsReviewTests(unittest.TestCase):
    def setUp(self):
        self.original = FIXTURE.read_bytes()
        self.cases = json.loads(self.original)
        self.rows = review_cases(self.cases)
        self.by_id = {r["case"]["case_id"]: r for r in self.rows}

    def test_all_cases_preserved_and_pending(self):
        self.assertEqual(len(self.rows), 8)
        self.assertEqual([r["case"] for r in self.rows], self.cases)
        self.assertTrue(all(r["human_decision"] == "PENDING" for r in self.rows))
        self.assertEqual(FIXTURE.read_bytes(), self.original)
        self.assertEqual(review_cases(self.cases), self.rows)
        self.rows[0]["case"]["observed"]["amount_cents"] = 0
        self.assertEqual(self.cases, json.loads(self.original))

    def test_invoice_reconciliation(self):
        self.assertEqual(self.by_id["INV-01"]["flags"], [])
        self.assertEqual(self.by_id["INV-02"]["flags"], ["CONFLICT_AMOUNT_CENTS"])
        self.assertEqual(self.by_id["INV-02"]["rule_proposal"], "HOLD_FOR_REVIEW")

    def test_duplicate_invoice_keeps_both(self):
        for case_id in ("INV-03", "INV-04"):
            self.assertEqual(self.by_id[case_id]["flags"], ["POTENTIAL_DUPLICATE_INVOICE"])
        altered = copy.deepcopy(self.cases)
        altered[3]["observed"]["invoice_id"] = " i03 "
        self.assertIn("POTENTIAL_DUPLICATE_INVOICE", review_cases(altered)[3]["flags"])
        altered[3]["observed"]["vendor_id"] = "OTHER"
        self.assertNotIn("POTENTIAL_DUPLICATE_INVOICE", review_cases(altered)[2]["flags"])

    def test_document_and_onboarding_evidence(self):
        self.assertEqual(self.by_id["DOC-01"]["flags"], ["CONFLICT_VERSION"])
        self.assertEqual(self.by_id["DOC-02"]["flags"], ["CONFLICT_SIGNATURE_PRESENT"])
        self.assertEqual(self.by_id["ONB-01"]["flags"],
                         ["MISSING_IDENTITY_EVIDENCE_REF", "CONFLICT_FUNDS_EXPLANATION_RECORDED"])
        self.assertEqual(self.by_id["ONB-02"]["flags"], [])

    def test_challenge_over_and_under_flagging(self):
        self.assertEqual(self.by_id["INV-01"]["suggestion_check"], "CONSISTENT_WITH_RULES")
        self.assertEqual(self.by_id["INV-02"]["suggestion_check"], "REVIEW_DISAGREEMENT")
        self.assertEqual(self.by_id["ONB-02"]["suggestion_check"], "REVIEW_DISAGREEMENT")
        self.assertEqual(self.by_id["ONB-02"]["rule_proposal"], "PRELIMINARY_CLEAR")

    def test_invalid_money_and_missing_evidence(self):
        for invalid in (True, -1, "12500", 12500.0):
            cases = copy.deepcopy(self.cases)
            cases[0]["observed"]["amount_cents"] = invalid
            self.assertIn("INVALID_AMOUNT_CENTS", review_cases(cases)[0]["flags"])
        cases = copy.deepcopy(self.cases)
        del cases[0]["observed"]["receipt_ref"]
        self.assertIn("MISSING_RECEIPT_REF", review_cases(cases)[0]["flags"])

    def test_bad_identifiers_and_schema_rejected(self):
        for invalid_id in ("", " inv-01 "):
            cases = copy.deepcopy(self.cases)
            cases[1]["case_id"] = invalid_id
            with self.assertRaises(ValueError):
                review_cases(cases)
        cases = copy.deepcopy(self.cases)
        cases[0]["expected"]["amount_cents"] = "12500"
        with self.assertRaises(ValueError):
            review_cases(cases)
        cases = copy.deepcopy(self.cases)
        cases[0]["source_ref"] = ""
        with self.assertRaises(ValueError):
            review_cases(cases)


if __name__ == "__main__":
    unittest.main()
