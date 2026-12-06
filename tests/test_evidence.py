
import io
import json
import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from report import main, load_results


class TestEvidence(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name) / "results"
        self.directory = self.root / "attempt-001"
        self.directory.mkdir(parents=True)

        self.file = self.directory / "result.json"

        self.result = {
            "schema": 1,
            "run_id": "001",
            "recipe": "test",
            "comparison_key": "fixture-a",
            "treatment": "candidate",
            "execution": "intervened",
            "evidence": "partial",
            "reason": "Private-memory growth forecast",
            "artifacts": [
                {
                    "kind": "outcome",
                    "path": "outcome.txt"
                },
                {
                    "kind": "telemetry",
                    "path": "sensors.jsonl"
                }
            ]
        }

        outcome = self.directory / "outcome.txt"
        outcome.write_text(
            "RAW_EVIDENCE_CONTENT",
            encoding="utf-8"
        )

    def write_result(self):
        self.file.write_text(
            json.dumps(self.result),
            encoding="utf-8"
        )

    def run_report(self, output_format):
        self.write_result()

        output = io.StringIO()
        errors = io.StringIO()

        with redirect_stdout(output):
            with redirect_stderr(errors):
                status = main([
                    str(self.root),
                    "--format",
                    output_format
                ])

        self.assertEqual(status, 0, errors.getvalue())

        return output.getvalue()

    def test_json_preserves_reason(self):
        report = json.loads(self.run_report("json"))

        attempt = report["attempts"][0]

        self.assertEqual(
            attempt["reason"],
            "Private-memory growth forecast"
        )

        self.assertEqual(
            report["review"][0]["reason"],
            attempt["reason"]
        )

    def test_human_reports_preserve_evidence(self):
        for output_format in ["text", "markdown"]:
            with self.subTest(output_format=output_format):
                output = self.run_report(output_format)

                self.assertIn(
                    "Private-memory growth forecast",
                    output
                )

                self.assertIn(
                    "attempt-001/outcome.txt",
                    output
                )

                self.assertNotIn(
                    "RAW_EVIDENCE_CONTENT",
                    output
                )

    def test_multiple_artifacts(self):
        report = json.loads(self.run_report("json"))

        artifacts = report["attempts"][0]["artifacts"]

        self.assertEqual(len(artifacts), 2)

        self.assertEqual(
            artifacts[0]["path"],
            "attempt-001/outcome.txt"
        )

        self.assertTrue(artifacts[0]["available"])

    def test_missing_artifact(self):
        report = json.loads(self.run_report("json"))

        artifact = report["attempts"][0]["artifacts"][1]

        self.assertFalse(artifact["available"])

    def test_legacy_record(self):
        del self.result["reason"]
        del self.result["artifacts"]

        report = json.loads(self.run_report("json"))
        attempt = report["attempts"][0]

        self.assertIsNone(attempt["reason"])
        self.assertEqual(attempt["artifacts"], [])

    def test_invalid_reason(self):
        self.result["reason"] = "invalid\nreason"
        self.write_result()

        with self.assertRaises(ValueError):
            load_results(self.root)

    def test_invalid_artifacts(self):
        self.result["artifacts"] = "outcome.txt"
        self.write_result()

        with self.assertRaises(ValueError):
            load_results(self.root)

    def test_unsafe_artifact_paths(self):
        paths = [
            "../outside.txt",
            "/outside.txt",
            "C:/outside.txt",
            "C:outside.txt",
            "\\\\server\\share\\file.txt",
            "logs/../../outside.txt"
        ]

        for path in paths:
            with self.subTest(path=path):
                self.result["artifacts"][0]["path"] = path
                self.write_result()

                with self.assertRaises(ValueError):
                    load_results(self.root)

    def test_artifact_is_directory(self):
        (self.directory / "logs").mkdir()

        self.result["artifacts"][0]["path"] = "logs"
        self.write_result()

        with self.assertRaises(ValueError):
            load_results(self.root)

    def test_external_artifact_symlink(self):
        outside = Path(self.temp.name) / "outside.txt"
        outside.write_text("external", encoding="utf-8")

        link = self.directory / "external-link.txt"

        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symbolic link creation unavailable")

        self.result["artifacts"][0]["path"] = link.name
        self.write_result()

        with self.assertRaisesRegex(
            ValueError,
            "outside the results directory"
        ):
            load_results(self.root)
    
    def test_compact_preserves_recovery_information(self):
        output = self.run_report("compact")

        for expected in [
            "001: intervened/partial",
            "Private-memory growth forecast",
            "attempt-001/outcome.txt",
            "attempt-001/sensors.jsonl [missing]",
            "NA: TPS"
        ]:
            self.assertIn(expected, output)

        self.assertNotIn(
            "RAW_EVIDENCE_CONTENT",
            output
        )

    def test_missing_artifact_requires_review(self):
        self.result["execution"] = "completed"
        self.result["evidence"] = "complete"

        report = json.loads(self.run_report("json"))
        attempt = report["attempts"][0]

        self.assertTrue(attempt["requires_review"])

        self.assertIn(
            "Missing artifact: attempt-001/sensors.jsonl",
            attempt["issues"]
        )

    def test_compact_missing_reference(self):
        output = self.run_report("compact")

        self.assertIn(
            "Comparison unavailable: reference absent",
            output
        )

    def test_compact_avoids_duplicate_findings(self):
        output = self.run_report("compact")

        self.assertEqual(
            output.count("001:"),
            1
        )

        self.assertEqual(
            output.count("attempt-001/sensors.jsonl"),
            1
        )

        self.assertIn(
            "attempt-001/sensors.jsonl [missing]",
            output
        )

    def test_compact_unknown_science_with_passing_gate(self):
        self.result["gates"] = [
            {
                "name": "accuracy",
                "value": 1,
                "unit": "units",
                "operator": "<=",
                "limit": 2
            }
        ]

        output = self.run_report("compact")

        self.assertIn("Science: unknown", output)

        self.assertNotIn("FAIL accuracy", output)

    def test_compact_preserves_additional_issues(self):
        from compact import render_attempt_findings

        report = json.loads(self.run_report("json"))
        attempt = report["attempts"][0]

        attempt["issues"].append(
            "Additional experimental concern"
        )

        output = "\n".join(
            render_attempt_findings(attempt)
        )

        self.assertIn(
            "Additional experimental concern",
            output
        )



if __name__ == "__main__":
    unittest.main()
