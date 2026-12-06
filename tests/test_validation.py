
import unittest

from validation import validate_result


class TestValidation(unittest.TestCase):

    def setUp(self):
        self.result = {
            "schema": 1,
            "run_id": "test-001",
            "recipe": "test",
            "comparison_key": "fixture-a",
            "treatment": "baseline",
            "execution": "completed",
            "evidence": "complete"
        }

    def test_valid_result(self):
        validate_result(self.result)

    def test_unsupported_schema(self):
        self.result["schema"] = 99

        with self.assertRaises(ValueError):
            validate_result(self.result)

    def test_missing_run_id(self):
        del self.result["run_id"]

        with self.assertRaises(ValueError):
            validate_result(self.result)

    def test_invalid_execution(self):
        self.result["execution"] = "probably fine"

        with self.assertRaises(ValueError):
            validate_result(self.result)

    def test_invalid_evidence(self):
        self.result["evidence"] = "unknown status"

        with self.assertRaises(ValueError):
            validate_result(self.result)

    def test_refused_without_measurements(self):
        self.result["execution"] = "refused"
        self.result["evidence"] = "partial"

        validate_result(self.result)

    def test_negative_steps(self):
        self.result["batches"] = [
            {
                "phase": "measured",
                "steps": -100,
                "elapsed_ms": 1000
            }
        ]

        with self.assertRaises(ValueError):
            validate_result(self.result)

    def test_zero_duration(self):
        self.result["batches"] = [
            {
                "phase": "measured",
                "steps": 100,
                "elapsed_ms": 0
            }
        ]

        with self.assertRaises(ValueError):
            validate_result(self.result)

    def test_infinite_frame_time(self):
        self.result["render_frame_ms"] = [float("inf")]

        with self.assertRaises(ValueError):
            validate_result(self.result)

    def test_nan_frame_time(self):
        self.result["render_frame_ms"] = [float("nan")]

        with self.assertRaises(ValueError):
            validate_result(self.result)

    def test_boolean_frame_time(self):
        self.result["render_frame_ms"] = [True]

        with self.assertRaises(ValueError):
            validate_result(self.result)

    def test_invalid_gate_operator(self):
        self.result["gates"] = [
            {
                "name": "error",
                "value": 1,
                "unit": "joules",
                "operator": "approximately",
                "limit": 2
            }
        ]

        with self.assertRaises(ValueError):
            validate_result(self.result)


if __name__ == "__main__":
    unittest.main()
