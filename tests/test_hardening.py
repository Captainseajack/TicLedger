
import json
import tempfile
import unittest

from pathlib import Path

from report import calculate_tps
from report import percentage_change
from report import summarize_treatment
from report import load_results


class TestHardening(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.file = self.root / "result.json"

        self.result = {
            "schema": 1,
            "run_id": "test-001",
            "recipe": "test",
            "comparison_key": "fixture-a",
            "treatment": "baseline",
            "execution": "completed",
            "evidence": "complete"
        }

    def write_result(self):
        self.file.write_text(
            json.dumps(self.result),
            encoding="utf-8"
        )

    def write_extra_field(self, field):
        content = json.dumps(self.result)
        content = content[:-1] + ", " + field + "}"

        self.file.write_text(
            content,
            encoding="utf-8"
        )

    def test_duplicate_json_key(self):
        self.write_extra_field('"run_id": "duplicate"')

        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            load_results(self.root)

    def test_nested_duplicate_key(self):
        self.write_extra_field(
            '"extra": {"value": 1, "value": 2}'
        )

        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            load_results(self.root)

    def test_nan_in_json(self):
        self.write_extra_field('"extra": NaN')

        with self.assertRaises(ValueError):
            load_results(self.root)

    def test_infinity_in_json(self):
        self.write_extra_field('"extra": Infinity')

        with self.assertRaises(ValueError):
            load_results(self.root)

    def test_overflowing_json_number(self):
        self.write_extra_field('"extra": 1e400')

        with self.assertRaises(ValueError):
            load_results(self.root)

    def test_control_character_in_identifier(self):
        self.result["run_id"] = "test-\x1b[31m"
        self.write_result()

        with self.assertRaises(ValueError):
            load_results(self.root)

    def test_control_character_in_gate(self):
        self.result["gates"] = [
            {
                "name": "error",
                "unit": "joules\nfake report",
                "operator": "<=",
                "value": 1,
                "limit": 2
            }
        ]

        self.write_result()

        with self.assertRaises(ValueError):
            load_results(self.root)

    def test_throughput_overflow(self):
        batches = [
            {
                "phase": "measured",
                "steps": 100,
                "elapsed_ms": 1e-310
            }
        ]

        with self.assertRaises(ValueError):
            calculate_tps(batches)

    def test_duration_underflow(self):
        batches = [
            {
                "phase": "measured",
                "steps": 100,
                "elapsed_ms": 5e-324
            }
        ]

        with self.assertRaises(ValueError):
            calculate_tps(batches)

    def test_accumulated_duration_overflow(self):
        batches = [
            {
                "phase": "measured",
                "steps": 100,
                "elapsed_ms": 1e308
            },
            {
                "phase": "measured",
                "steps": 100,
                "elapsed_ms": 1e308
            }
        ]

        with self.assertRaises(ValueError):
            calculate_tps(batches)

    def test_percentage_overflow(self):
        with self.assertRaises(ValueError):
            percentage_change(1e-308, 1e308)

    def test_median_overflow(self):
        self.result["render_frame_ms"] = [1e308]

        second = self.result.copy()
        second["run_id"] = "test-002"

        with self.assertRaises(ValueError):
            summarize_treatment([self.result, second])


if __name__ == "__main__":
    unittest.main()
