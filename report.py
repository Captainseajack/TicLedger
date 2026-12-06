
import argparse
import json
import math
import sys
from pathlib import Path
from statistics import median

from validation import validate_result


def calculate_tps(batches):
    total_steps = 0
    total_ms = 0

    for batch in batches:
        if batch["phase"] == "measured":
            total_steps += batch["steps"]
            total_ms += batch["elapsed_ms"]

    if total_ms <= 0:
        return None

    return total_steps / (total_ms / 1000)


def calculate_p95(frame_times):
    if not frame_times:
        return None

    ordered = sorted(frame_times)
    rank = math.ceil(len(ordered) * 0.95)

    return ordered[rank - 1]


def evaluate_gate(gate):
    if gate["operator"] == "<=":
        return gate["value"] <= gate["limit"]

    if gate["operator"] == ">=":
        return gate["value"] >= gate["limit"]

    raise ValueError("Unsupported gate operator")


def percentage_change(baseline, candidate):
    if baseline is None or candidate is None:
        return None

    if baseline == 0:
        return None

    return (candidate - baseline) / baseline * 100


def summarize_treatment(runs):
    eligible = [
        run for run in runs
        if run["execution"] == "completed"
        and run["evidence"] == "complete"
    ]

    tps_values = []
    p95_values = []

    for run in eligible:
        tps = calculate_tps(run.get("batches", []))
        p95 = calculate_p95(run.get("render_frame_ms", []))

        if tps is not None:
            tps_values.append(tps)

        if p95 is not None:
            p95_values.append(p95)

    return {
        "attempts": len(runs),
        "eligible": len(eligible),
        "tps_samples": len(tps_values),
        "p95_samples": len(p95_values),
        "median_tps": median(tps_values) if tps_values else None,
        "median_p95": median(p95_values) if p95_values else None
    }


def compare_experiments(results, baseline="baseline"):
    groups = {}
    seen_ids = set()

    for result in results:
        run_id = result["run_id"]

        if run_id in seen_ids:
            raise ValueError(f"Duplicate run ID: {run_id}")

        seen_ids.add(run_id)

        key = (
            result["recipe"],
            result["comparison_key"]
        )

        treatment = result["treatment"]

        if key not in groups:
            groups[key] = {}

        if treatment not in groups[key]:
            groups[key][treatment] = []

        groups[key][treatment].append(result)

    comparisons = []

    for key, treatments in sorted(groups.items()):
        summaries = {}

        for name, runs in sorted(treatments.items()):
            summaries[name] = summarize_treatment(runs)

        changes = {}

        if baseline in summaries:
            reference = summaries[baseline]

            for name, summary in summaries.items():
                if name == baseline:
                    continue

                changes[name] = {
                    "tps_change_pct": percentage_change(
                        reference["median_tps"],
                        summary["median_tps"]
                    ),
                    "p95_change_pct": percentage_change(
                        reference["median_p95"],
                        summary["median_p95"]
                    )
                }

        comparisons.append({
            "recipe": key[0],
            "comparison_key": key[1],
            "baseline": baseline,
            "treatments": summaries,
            "changes": changes
        })

    return comparisons


def format_metric(value):
    if value is None:
        return "Unavailable"

    return f"{value:.2f}"


def format_percentage(value):
    if value is None:
        return "Unavailable"

    return f"{value:+.2f}%"


def print_result(result):
    print("Experiment:", result["run_id"])
    print("Recipe:", result["recipe"])
    print("Treatment:", result["treatment"])
    print("Execution:", result["execution"])
    print("Evidence:", result["evidence"])

    tps = calculate_tps(result.get("batches", []))
    p95 = calculate_p95(result.get("render_frame_ms", []))

    print("Throughput:", format_metric(tps), "steps/s")
    print("P95 frame time:", format_metric(p95), "ms")

    for gate in result.get("gates", []):
        passed = evaluate_gate(gate)
        verdict = "PASS" if passed else "FAIL"

        print("Gate:", gate["name"])
        print("  Observed:", gate["value"], gate["unit"])
        print("  Limit:", gate["operator"], gate["limit"])
        print("  Verdict:", verdict)

    print("-" * 40)


def print_comparisons(comparisons):
    print("\nEXPERIMENT COMPARISONS")
    print("=" * 40)

    for comparison in comparisons:
        print("\nRecipe:", comparison["recipe"])
        print("Comparison key:", comparison["comparison_key"])
        print("Reference treatment:", comparison["baseline"])

        for name, summary in comparison["treatments"].items():
            print("\nTreatment:", name)
            print("  Total attempts:", summary["attempts"])
            print("  Eligible attempts:", summary["eligible"])
            print("  TPS samples:", summary["tps_samples"])
            print("  P95 samples:", summary["p95_samples"])
            print("  Median TPS:", format_metric(summary["median_tps"]))
            print("  Median p95:", format_metric(summary["median_p95"]))

        if not comparison["changes"]:
            print("\nComparison unavailable: missing reference or alternative treatment.")

        for name, change in comparison["changes"].items():
            print("\nChange relative to", comparison["baseline"] + ":", name)
            print("  TPS:", format_percentage(change["tps_change_pct"]))
            print("  P95:", format_percentage(change["p95_change_pct"]))

        print("-" * 40)



def load_results(results_directory):
    root = Path(results_directory).resolve()

    if not root.is_dir():
        raise ValueError(f"Directory does not exist: {root}")

    files = sorted(root.rglob("result.json"))

    if not files:
        raise ValueError("No result.json files found")

    results = []

    for file in files:
        try:
            if not file.resolve().is_relative_to(root):
                raise ValueError("File is outside the results directory")

            with file.open("r", encoding="utf-8") as source:
                result = json.load(source)

            validate_result(result)
            results.append(result)

        except (OSError, ValueError) as error:
            raise ValueError(f"{file}: {error}") from error

    return results


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Analyze and compare computational experiments."
    )

    parser.add_argument(
        "directory",
        nargs="?",
        default="examples",
        help="Directory containing experiment results"
    )

    parser.add_argument(
        "--baseline",
        default="baseline",
        help="Reference treatment for comparisons"
    )

    args = parser.parse_args(argv)

    try:
        results = load_results(args.directory)

        comparisons = compare_experiments(
            results,
            baseline=args.baseline
        )

    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    for result in results:
        print_result(result)

    print_comparisons(comparisons)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

