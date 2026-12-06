
import unittest

from assessment import assess_attempt


class TestAssessment(unittest.TestCase):

    def setUp(self):
        self.attempt = {
            "execution": "completed",
            "evidence": "complete",
            "tps": 128,
            "p95_ms": 20,
            "gates": [
                {
                    "name": "trajectory_error",
                    "verdict": "pass"
                }
            ]
        }

    def test_successful_attempt(self):
        result = assess_attempt(self.attempt)

        self.assertEqual(
            result["scientific_verdict"],
            "recorded_gates_pass"
        )

        self.assertTrue(result["comparison_eligible"])
        self.assertFalse(result["requires_review"])

    def test_failed_scientific_gate(self):
        self.attempt["gates"][0]["verdict"] = "fail"

        result = assess_attempt(self.attempt)

        self.assertEqual(
            result["scientific_verdict"],
            "outside_tolerance"
        )

        self.assertTrue(result["comparison_eligible"])
        self.assertTrue(result["requires_review"])

    def test_no_recorded_gates(self):
        self.attempt["gates"] = []

        result = assess_attempt(self.attempt)

        self.assertEqual(
            result["scientific_verdict"],
            "unknown"
        )

        self.assertIn(
            "scientific gates",
            result["unavailable_measurements"]
        )

    def test_partial_evidence(self):
        self.attempt["evidence"] = "partial"

        result = assess_attempt(self.attempt)

        self.assertEqual(
            result["scientific_verdict"],
            "unknown"
        )

        self.assertFalse(result["comparison_eligible"])
        self.assertTrue(result["requires_review"])

    def test_interrupted_attempt(self):
        self.attempt["execution"] = "interrupted"
        self.attempt["evidence"] = "partial"

        result = assess_attempt(self.attempt)

        self.assertFalse(result["comparison_eligible"])
        self.assertTrue(result["requires_review"])

        self.assertIn(
            "Execution status: interrupted",
            result["issues"]
        )

    def test_partial_evidence_with_failed_gate(self):
        self.attempt["evidence"] = "partial"
        self.attempt["gates"][0]["verdict"] = "fail"

        result = assess_attempt(self.attempt)

        self.assertEqual(
            result["scientific_verdict"],
            "outside_tolerance"
        )

        self.assertFalse(result["comparison_eligible"])

    def test_missing_optional_measurements(self):
        self.attempt["tps"] = None
        self.attempt["p95_ms"] = None

        result = assess_attempt(self.attempt)

        self.assertIn(
            "throughput",
            result["unavailable_measurements"]
        )

        self.assertIn(
            "frame timing",
            result["unavailable_measurements"]
        )

        self.assertFalse(result["requires_review"])


if __name__ == "__main__":
    unittest.main()
