
import io
import json
import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from report import main


class TestPrecision(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.file = self.root / "result.json"

        self.result = {
            "schema": 1,
            "run_id": "precision-001",
            "recipe": "precision-test",
            "comparison_key": "fixture-a",
            "treatment": "baseline",
            "execution": "completed",
            "evidence": "complete"
        }

    def write_fields(self, fields):
        content = json.dumps(self.result)
        content = content[:-1] + ", " + fields + "}"

        self.file.write_text(
            content,
            encoding="utf-8"
        )

    def write_gate(self, value, limit, operator="<="):
        fields = (
            '"gates": [{'
            '"name": "precision_test", '
            f'"value": {value}, '
            '"unit": "units", '
            f'"operator": "{operator}", '
            f'"limit": {limit}'
            '}]'
        )

        self.write_fields(fields)

    def run_report(self, output_format="json"):
        output = io.StringIO()
        errors = io.StringIO()

        with redirect_stdout(output):
            with redirect_stderr(errors):
                status = main([
                    str(self.root),
                    "--format",
                    output_format
                ])

        return status, output.getvalue(), errors.getvalue()

    def read_gate(self):
        status, output, errors = self.run_report()

        self.assertEqual(status, 0, errors)

        report = json.loads(output)

        self.assertEqual(report["report_schema"], 2)

        return report["attempts"][0]["gates"][0]

    def test_positive_underflow_gate(self):
        self.write_gate("1e-400", "0")

        gate = self.read_gate()

        self.assertEqual(gate["value"], "1E-400")
        self.assertEqual(gate["verdict"], "fail")

    def test_precision_boundary(self):
        self.write_gate(
            "0.100000000000000001",
            "0.1"
        )

        gate = self.read_gate()

        self.assertEqual(
            gate["value"],
            "0.100000000000000001"
        )

        self.assertEqual(gate["limit"], "0.1")
        self.assertEqual(gate["verdict"], "fail")

    def test_exact_equality(self):
        self.write_gate(
            "0.100000000000000001",
            "0.100000000000000001"
        )

        gate = self.read_gate()

        self.assertEqual(gate["verdict"], "pass")

    def test_negative_underflow_gate(self):
        self.write_gate("-1e-400", "0", ">=")

        gate = self.read_gate()

        self.assertEqual(gate["verdict"], "fail")

    def test_large_decimal_gate(self):
        self.write_gate("1e400", "1e399")

        gate = self.read_gate()

        self.assertEqual(gate["value"], "1E+400")
        self.assertEqual(gate["verdict"], "fail")

    def test_performance_underflow_rejected(self):
        self.write_fields(
            '"render_frame_ms": [1e-400]'
        )

        status, output, errors = self.run_report()

        self.assertEqual(status, 1)
        self.assertIn("underflows to zero", errors)

    def test_numeric_string_input_rejected(self):
        self.write_gate('"0.1"', "0.1")

        status, output, errors = self.run_report()

        self.assertEqual(status, 1)
        self.assertIn("Invalid gate number", errors)

    def test_precision_preserved_across_formats(self):
        self.write_gate(
            "0.100000000000000001",
            "0.1"
        )

        for output_format in ["text", "markdown", "json", "compact"]:
            with self.subTest(output_format=output_format):
                status, output, errors = self.run_report(
                    output_format
                )

                self.assertEqual(status, 0, errors)

                self.assertIn(
                    "0.100000000000000001",
                    output
                )

                self.assertIn("fail", output.lower())


if __name__ == "__main__":
    unittest.main()
