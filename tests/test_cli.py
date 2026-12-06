
import io
import json
import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from report import main


class TestCLI(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

    def create_result(self, run_id, treatment, steps=128):
        directory = self.root / treatment
        directory.mkdir(exist_ok=True)

        result = {
            "schema": 1,
            "run_id": run_id,
            "recipe": "test",
            "comparison_key": "fixture-a",
            "treatment": treatment,
            "execution": "completed",
            "evidence": "complete",
            "batches": [
                {
                    "phase": "measured",
                    "steps": steps,
                    "elapsed_ms": 1000
                }
            ]
        }

        file = directory / "result.json"

        file.write_text(
            json.dumps(result),
            encoding="utf-8"
        )

    def run_cli(self, *arguments):
        output = io.StringIO()
        errors = io.StringIO()

        with redirect_stdout(output):
            with redirect_stderr(errors):
                status = main(list(arguments))

        return status, output.getvalue(), errors.getvalue()

    def test_valid_directory(self):
        self.create_result("001", "baseline")

        status, output, errors = self.run_cli(str(self.root))

        self.assertEqual(status, 0)
        self.assertIn("128.00", output)
        self.assertEqual(errors, "")

    def test_custom_baseline(self):
        self.create_result("001", "baseline", 128)
        self.create_result("002", "candidate", 160)

        status, output, errors = self.run_cli(
            str(self.root),
            "--baseline",
            "candidate"
        )

        self.assertEqual(status, 0)
        self.assertIn("-20.00%", output)
        self.assertIn("Reference treatment: candidate", output)

    def test_missing_directory(self):
        status, output, errors = self.run_cli(
            str(self.root / "missing")
        )

        self.assertEqual(status, 1)
        self.assertIn("Directory does not exist", errors)

    def test_empty_directory(self):
        status, output, errors = self.run_cli(str(self.root))

        self.assertEqual(status, 1)
        self.assertIn("No result.json files found", errors)

    def test_malformed_json(self):
        file = self.root / "result.json"
        file.write_text("{invalid json", encoding="utf-8")

        status, output, errors = self.run_cli(str(self.root))

        self.assertEqual(status, 1)
        self.assertIn("Error:", errors)

    def test_unsupported_schema(self):
        file = self.root / "result.json"
        file.write_text('{"schema": 99}', encoding="utf-8")

        status, output, errors = self.run_cli(str(self.root))

        self.assertEqual(status, 1)
        self.assertIn("Unsupported schema version", errors)

    def test_duplicate_run_ids(self):
        self.create_result("001", "baseline")
        self.create_result("001", "candidate")

        status, output, errors = self.run_cli(str(self.root))

        self.assertEqual(status, 1)
        self.assertIn("Duplicate run ID", errors)


if __name__ == "__main__":
    unittest.main()
