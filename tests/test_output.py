
import json
import unittest

from report import build_report
from report import compare_experiments
from report import render_markdown
from report import markdown_text


class TestOutput(unittest.TestCase):

    def setUp(self):
        self.result = {
            "schema": 1,
            "run_id": "test-001",
            "recipe": "test",
            "comparison_key": "fixture-a",
            "treatment": "baseline",
            "execution": "completed",
            "evidence": "complete",
            "batches": [
                {
                    "phase": "measured",
                    "steps": 128,
                    "elapsed_ms": 1000
                }
            ],
            "render_frame_ms": [8, 9, 10, 20],
            "gates": [
                {
                    "name": "trajectory_error",
                    "value": 2.184,
                    "unit": "world lengths",
                    "operator": "<=",
                    "limit": 0.1
                }
            ]
        }

    def create_report(self):
        results = [self.result]
        comparisons = compare_experiments(results)

        return build_report(results, comparisons)

    def test_summary_counts(self):
        report = self.create_report()

        self.assertEqual(report["summary"]["attempts"], 1)
        self.assertEqual(report["summary"]["execution"]["completed"], 1)
        self.assertEqual(report["summary"]["failed_gates"], 1)
        self.assertEqual(report["summary"]["passed_gates"], 0)

    def test_structured_metrics(self):
        report = self.create_report()
        attempt = report["attempts"][0]

        self.assertEqual(attempt["tps"], 128)
        self.assertEqual(attempt["p95_ms"], 20)
        self.assertEqual(attempt["gates"][0]["verdict"], "fail")

    def test_json_serialization(self):
        report = self.create_report()

        encoded = json.dumps(report, allow_nan=False)
        decoded = json.loads(encoded)

        self.assertEqual(decoded, report)

    def test_markdown_output(self):
        report = self.create_report()
        output = render_markdown(report)

        self.assertIn("# Experiment Report", output)
        self.assertIn("Failed gates: 1", output)
        self.assertIn("128.00", output)
        self.assertIn("**FAIL**", output)

    def test_missing_evidence(self):
        self.result["execution"] = "refused"
        self.result["evidence"] = "partial"

        self.result.pop("batches")
        self.result.pop("render_frame_ms")
        self.result.pop("gates")

        report = self.create_report()
        attempt = report["attempts"][0]

        self.assertIsNone(attempt["tps"])
        self.assertIsNone(attempt["p95_ms"])
        self.assertEqual(report["summary"]["partial_evidence"], 1)
        self.assertEqual(report["summary"]["execution"]["refused"], 1)

        output = render_markdown(report)

        self.assertIn("Verdict unknown", output)
        self.assertIn("Unavailable", output)

    def test_markdown_escaping(self):
        self.assertEqual(markdown_text("a|b"), "a\\|b")
        self.assertEqual(markdown_text("a\nb"), "a b")


if __name__ == "__main__":
    unittest.main()
