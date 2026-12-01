"""Offline unit tests for LMS Assist tools; no API key required."""
import json
import unittest

from src.lms_assist_agent import (
    compute_loan_impl, get_member_account_impl, search_policy_impl,
)


class TestLMSTools(unittest.TestCase):
    def test_account_requires_both_verification_fields(self):
        self.assertFalse(json.loads(get_member_account_impl("LMS-0457", "9999"))["verified"])
        self.assertFalse(json.loads(get_member_account_impl("LMS-0912", "4410"))["verified"])
        self.assertTrue(json.loads(get_member_account_impl("LMS-0457", "4410"))["verified"])

    def test_search_returns_clause_identifiers(self):
        results = json.loads(search_policy_impl("three months development loan", 5))
        self.assertTrue(results)
        self.assertTrue(all(item["clause"].startswith("A") for item in results))

    def test_retrieval_covers_membership_duration_for_recent_joiner(self):
        results = json.loads(search_policy_impl("I joined last month can I get a development loan", 8))
        clauses = {item["clause"] for item in results}
        self.assertIn("A2.1", clauses)
        self.assertIn("A2.2", clauses)
        self.assertIn("A2.3", clauses)

    def test_retrieval_covers_monthly_savings_for_joining_question(self):
        results = json.loads(search_policy_impl("How do I join LMS and what does it cost?", 8))
        clauses = {item["clause"] for item in results}
        self.assertIn("A1.1", clauses)
        self.assertIn("A1.2", clauses)
        self.assertIn("A1.3", clauses)

    def test_development_loan_reducing_balance(self):
        result = json.loads(compute_loan_impl("development", 6_000_000, 12, 2_400_000))
        self.assertTrue(result["eligible_by_product_limit"])
        self.assertEqual(result["interest_method"], "reducing")
        self.assertAlmostEqual(result["schedule"][0]["principal"], 500_000)
        self.assertGreater(result["schedule"][0]["payment"], result["schedule"][-1]["payment"])
        self.assertEqual(result["processing_fee"], 60_000)
        self.assertEqual(result["insurance"], 30_000)

    def test_school_fees_limit(self):
        result = json.loads(compute_loan_impl("school fees", 3_000_000, 12, 1_500_000))
        self.assertTrue(result["eligible_by_product_limit"])

    def test_emergency_loan_flat_rate(self):
        result = json.loads(compute_loan_impl("emergency", 1_000_000, 6))
        self.assertEqual(result["total_interest"], 120_000)
        self.assertEqual(result["monthly_payment_first_month"], 186_666.67)

    def test_product_limit_rejection(self):
        result = json.loads(compute_loan_impl("development", 8_000_000, 12, 2_400_000))
        self.assertFalse(result["eligible_by_product_limit"])


if __name__ == "__main__":
    unittest.main()
