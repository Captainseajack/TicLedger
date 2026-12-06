
import unittest

from report import calculate_tps
from report import calculate_p95
from report import evaluate_gate


class TestReport(unittest.TestCase):

    def test_throughput(self):
        batches = [
            {
                "phase": "measured",
                "steps": 128,
                "elapsed_ms": 1000
            }
        ]

        self.assertEqual(calculate_tps(batches), 128)

    def test_exclude_warmup(self):
        batches = [
            {
                "phase": "warmup",
                "steps": 64,
                "elapsed_ms": 800
            },
            {
                "phase": "measured",
                "steps": 128,
                "elapsed_ms": 1000
            }
        ]

        self.assertEqual(calculate_tps(batches), 128)

    def test_multiple_batches(self):
        batches = [
            {
                "phase": "measured",
                "steps": 100,
                "elapsed_ms": 1000
            },
            {
                "phase": "measured",
                "steps": 600,
                "elapsed_ms": 3000
            }
        ]

        self.assertEqual(calculate_tps(batches), 175)

    def test_missing_throughput(self):
        self.assertIsNone(calculate_tps([]))

    def test_p95(self):
        self.assertEqual(calculate_p95([8, 9, 10, 20]), 20)

    def test_unsorted_frames(self):
        self.assertEqual(calculate_p95([20, 8, 10, 9]), 20)

    def test_missing_frames(self):
        self.assertIsNone(calculate_p95([]))

    def test_failed_gate(self):
        gate = {
            "value": 2.184,
            "operator": "<=",
            "limit": 0.1
        }

        self.assertFalse(evaluate_gate(gate))

    def test_gate_at_boundary(self):
        gate = {
            "value": 0.1,
            "operator": "<=",
            "limit": 0.1
        }

        self.assertTrue(evaluate_gate(gate))

    def test_minimum_gate(self):
        gate = {
            "value": 128,
            "operator": ">=",
            "limit": 100
        }

        self.assertTrue(evaluate_gate(gate))


if __name__ == "__main__":
    unittest.main()
