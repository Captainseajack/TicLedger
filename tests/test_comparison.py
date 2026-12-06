
import unittest

from report import compare_experiments
from report import percentage_change


def make_run(run_id, treatment, steps=128):
    return {
        "schema": 1,
        "run_id": run_id,
        "recipe": "throughput-test",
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
        ],
        "render_frame_ms": [8, 9, 10, 20]
    }


class TestComparison(unittest.TestCase):

    def test_expected_comparison(self):
        baseline = make_run("001", "baseline", 128)
        candidate = make_run("002", "candidate", 160)
        candidate["render_frame_ms"] = [7, 8, 9, 16]

        results = compare_experiments([baseline, candidate])
        change = results[0]["changes"]["candidate"]

        self.assertEqual(change["tps_change_pct"], 25)
        self.assertEqual(change["p95_change_pct"], -20)

    def test_different_comparison_keys(self):
        baseline = make_run("001", "baseline")
        candidate = make_run("002", "candidate")
        candidate["comparison_key"] = "fixture-b"

        results = compare_experiments([baseline, candidate])

        self.assertEqual(len(results), 2)

        for result in results:
            self.assertEqual(result["changes"], {})

    def test_different_recipes(self):
        baseline = make_run("001", "baseline")
        candidate = make_run("002", "candidate")
        candidate["recipe"] = "different-test"

        results = compare_experiments([baseline, candidate])

        self.assertEqual(len(results), 2)

        for result in results:
            self.assertEqual(result["changes"], {})

    def test_exclude_incomplete_attempts(self):
        baseline = make_run("001", "baseline", 128)

        partial = make_run("002", "baseline", 999)
        partial["evidence"] = "partial"

        refused = make_run("003", "baseline")
        refused["execution"] = "refused"
        refused["batches"] = []

        results = compare_experiments([
            baseline,
            partial,
            refused
        ])

        summary = results[0]["treatments"]["baseline"]

        self.assertEqual(summary["attempts"], 3)
        self.assertEqual(summary["eligible"], 1)
        self.assertEqual(summary["median_tps"], 128)

    def test_replicate_median(self):
        runs = [
            make_run("001", "baseline", 100),
            make_run("002", "baseline", 200),
            make_run("003", "baseline", 900)
        ]

        results = compare_experiments(runs)
        summary = results[0]["treatments"]["baseline"]

        self.assertEqual(summary["median_tps"], 200)
        self.assertEqual(summary["tps_samples"], 3)

    def test_missing_measurements(self):
        baseline = make_run("001", "baseline")
        baseline["batches"] = []

        candidate = make_run("002", "candidate", 160)

        results = compare_experiments([baseline, candidate])
        change = results[0]["changes"]["candidate"]

        self.assertIsNone(change["tps_change_pct"])

    def test_zero_baseline(self):
        self.assertIsNone(percentage_change(0, 100))

    def test_duplicate_run_ids(self):
        baseline = make_run("001", "baseline")
        candidate = make_run("001", "candidate")

        with self.assertRaises(ValueError):
            compare_experiments([baseline, candidate])


if __name__ == "__main__":
    unittest.main()
