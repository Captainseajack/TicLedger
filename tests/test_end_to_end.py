
import json
import os
import subprocess
import sys
import tempfile
import unittest

from pathlib import Path


REPORT_SCRIPT = (
    Path(__file__).resolve().parent.parent / "report.py"
)


class TestEndToEnd(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

        self.create_run(
            "001", "baseline", 100, 20, gate=0.2
        )

        self.create_run(
            "002", "baseline", 120, 24, gate=0.05
        )

        self.create_run(
            "003", "candidate", 130, 16, gate=0.08
        )

        self.create_run(
            "004", "candidate", 150, 18, gate=0.09
        )

        self.create_run(
            "005", "candidate", 900,
            execution="intervened",
            evidence="partial"
        )

        self.create_run(
            "006", "candidate",
            execution="interrupted",
            evidence="partial"
        )

        self.create_run(
            "007", "candidate",
            execution="refused",
            evidence="partial"
        )

        self.create_run(
            "008", "candidate",
            execution="failed",
            evidence="partial",
            gate=0.5
        )

        self.create_run(
            "009", "candidate", 1000,
            comparison_key="fixture-b"
        )

    def create_run(
        self,
        run_id,
        treatment,
        tps=None,
        p95=None,
        execution="completed",
        evidence="complete",
        gate=None,
        comparison_key="fixture-a"
    ):
        result = {
            "schema": 1,
            "run_id": run_id,
            "recipe": "throughput-test",
            "comparison_key": comparison_key,
            "treatment": treatment,
            "execution": execution,
            "evidence": evidence
        }

        if tps is not None:
            result["batches"] = [
                {
                    "phase": "measured",
                    "steps": tps,
                    "elapsed_ms": 1000
                }
            ]

        if p95 is not None:
            result["render_frame_ms"] = [
                p95 / 2,
                p95
            ]

        if gate is not None:
            result["gates"] = [
                {
                    "name": "trajectory_error",
                    "value": gate,
                    "unit": "world lengths",
                    "operator": "<=",
                    "limit": 0.1
                }
            ]

        directory = self.root / run_id
        directory.mkdir()

        file = directory / "result.json"

        file.write_text(
            json.dumps(result),
            encoding="utf-8"
        )

    def run_report(self, output_format, *extra):
        environment = os.environ.copy()
        environment["PYTHONIOENCODING"] = "utf-8"

        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(REPORT_SCRIPT),
                str(self.root),
                "--format",
                output_format,
                *extra
            ],
            capture_output=True,
            encoding="utf-8",
            env=environment,
            timeout=10
        )

    def test_complete_investigation(self):
        process = self.run_report("json")

        self.assertEqual(
            process.returncode, 0, process.stderr
        )

        report = json.loads(process.stdout)
        summary = report["summary"]

        self.assertEqual(summary["attempts"], 9)
        self.assertEqual(summary["partial_evidence"], 4)

        self.assertEqual(summary["execution"], {
            "completed": 5,
            "refused": 1,
            "intervened": 1,
            "failed": 1,
            "interrupted": 1
        })

        self.assertEqual(summary["scientific_verdicts"], {
            "recorded_gates_pass": 3,
            "outside_tolerance": 2,
            "unknown": 4
        })

        self.assertEqual(
            summary["attempts_requiring_review"], 5
        )

        self.assertEqual(summary["passed_gates"], 3)
        self.assertEqual(summary["failed_gates"], 2)

        groups = {
            group["comparison_key"]: group
            for group in report["comparisons"]
        }

        self.assertEqual(len(groups), 2)

        group = groups["fixture-a"]
        baseline = group["treatments"]["baseline"]
        candidate = group["treatments"]["candidate"]

        self.assertEqual(baseline["median_tps"], 110)
        self.assertEqual(baseline["median_p95"], 22)

        self.assertEqual(candidate["attempts"], 6)
        self.assertEqual(candidate["eligible"], 2)
        self.assertEqual(candidate["median_tps"], 140)
        self.assertEqual(candidate["median_p95"], 17)

        change = group["changes"]["candidate"]

        self.assertAlmostEqual(
            change["tps_change_pct"], 27.27272727
        )

        self.assertAlmostEqual(
            change["p95_change_pct"], -22.72727273
        )

        self.assertEqual(
            groups["fixture-b"]["changes"], {}
        )

        review_ids = {
            item["run_id"] for item in report["review"]
        }

        self.assertEqual(
            review_ids,
            {"001", "005", "006", "007", "008"}
        )

    def test_markdown_investigation(self):
        process = self.run_report("markdown")

        self.assertEqual(
            process.returncode, 0, process.stderr
        )

        output = process.stdout

        for expected in [
            "Total attempts: 9",
            "Failed gates: 2",
            "Attempts requiring review: 5",
            "+27.27%",
            "-22.73%",
            "Comparison unavailable",
            "Execution status: intervened",
            "Execution status: interrupted",
            "Execution status: refused"
        ]:
            self.assertIn(expected, output)

    def test_compact_investigation(self):
        process = self.run_report("compact")

        self.assertEqual(
            process.returncode, 0, process.stderr
        )

        output = process.stdout

        for expected in [
            "9 attempts:",
            "5 completed",
            "1 intervened",
            "1 interrupted",
            "1 refused",
            "1 failed",
            "Review: 5",
            "partial evidence: 4",
            "baseline [2/2]",
            "candidate [2/6]",
            "TPS 140",
            "delta=+27.27%",
            "delta=-22.73%",
            "001: FAIL trajectory_error",
            "FAIL trajectory_error",
            "005: intervened/partial",
            "006: interrupted/partial",
            "007: refused/partial",
            "Reason not recorded",
            "Comparison unavailable: reference absent"
        ]:
            self.assertIn(
                "008: failed/partial; Reason not recorded; FAIL trajectory_error",
                output
            )
            self.assertIn(expected, output)

    def test_compact_output_smaller_than_full_reports(self):
        compact = self.run_report("compact")
        markdown = self.run_report("markdown")
        structured = self.run_report("json")

        for process in [compact, markdown, structured]:
            self.assertEqual(
                process.returncode, 0, process.stderr
            )

        compact_size = len(compact.stdout.encode("utf-8"))
        markdown_size = len(markdown.stdout.encode("utf-8"))
        json_size = len(structured.stdout.encode("utf-8"))

        self.assertLess(compact_size, markdown_size)
        self.assertLess(compact_size, json_size)

    def test_targeted_text_report(self):
        process = self.run_report(
            "text", "--run", "005"
        )

        self.assertEqual(
            process.returncode, 0, process.stderr
        )

        self.assertIn("Experiment: 005", process.stdout)
        self.assertIn(
            "Execution: intervened", process.stdout
        )

        self.assertNotIn("Experiment: 001", process.stdout)
        self.assertNotIn("Experiment: 009", process.stdout)
        self.assertNotIn(
            "EXPERIMENT COMPARISONS", process.stdout
        )

    def test_targeted_json_report(self):
        process = self.run_report(
            "json", "--run", "005"
        )

        self.assertEqual(
            process.returncode, 0, process.stderr
        )

        report = json.loads(process.stdout)

        self.assertEqual(report["scope"], {
            "type": "attempt",
            "run_id": "005"
        })

        self.assertEqual(
            report["summary"]["attempts"], 1
        )

        self.assertEqual(len(report["attempts"]), 1)
        self.assertEqual(
            report["attempts"][0]["run_id"], "005"
        )

        self.assertEqual(report["comparisons"], [])

        self.assertFalse(
            report["attempts"][0]["comparison_eligible"]
        )

    def test_targeted_unknown_run(self):
        process = self.run_report(
            "text", "--run", "nonexistent"
        )

        self.assertEqual(process.returncode, 1)

        self.assertIn(
            "Run ID not found", process.stderr
        )

    def test_targeted_duplicate_run_ids(self):
        file = self.root / "009" / "result.json"

        result = json.loads(
            file.read_text(encoding="utf-8")
        )

        result["run_id"] = "005"

        file.write_text(
            json.dumps(result),
            encoding="utf-8"
        )

        process = self.run_report(
            "text", "--run", "005"
        )

        self.assertEqual(process.returncode, 1)

        self.assertIn(
            "Duplicate run ID", process.stderr
        )

    def test_targeted_invalid_format(self):
        process = self.run_report(
            "compact", "--run", "005"
        )

        self.assertEqual(process.returncode, 2)

        self.assertIn(
            "--run requires text or json output",
            process.stderr
        )

    def test_targeted_evidence_recovery(self):
        directory = self.root / "005"
        file = directory / "result.json"

        result = json.loads(
            file.read_text(encoding="utf-8")
        )

        result["reason"] = "Private-memory growth forecast"

        result["artifacts"] = [
            {
                "kind": "outcome",
                "path": "outcome.txt"
            }
        ]

        file.write_text(
            json.dumps(result),
            encoding="utf-8"
        )

        (directory / "outcome.txt").write_text(
            "RAW_DIAGNOSTIC_DATA",
            encoding="utf-8"
        )

        process = self.run_report(
            "text", "--run", "005"
        )

        self.assertEqual(
            process.returncode, 0, process.stderr
        )

        self.assertIn(
            "Private-memory growth forecast",
            process.stdout
        )

        self.assertIn(
            "005/outcome.txt [available]",
            process.stdout
        )

        self.assertNotIn(
            "RAW_DIAGNOSTIC_DATA",
            process.stdout
        )

    def test_source_files_unchanged(self):
        before = {
            file: file.read_bytes()
            for file in self.root.rglob("result.json")
        }

        for output_format in ["text", "markdown", "json", "compact"]:
            process = self.run_report(output_format)

            self.assertEqual(
                process.returncode, 0, process.stderr
            )

        after = {
            file: file.read_bytes()
            for file in self.root.rglob("result.json")
        }

        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
