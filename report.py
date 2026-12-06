
import argparse
import json
import math
import sys
from pathlib import Path
from statistics import median
from validation import gate_number
from validation import validate_result, load_json, is_finite_number
from assessment import assess_attempt
from evidence import resolve_artifacts
from compact import render_compact


def checked_metric(value):
    if not is_finite_number(value):
        raise ValueError("Calculated metric exceeds finite range")

    return value


def calculate_tps(batches):
    total_steps = 0
    total_ms = 0

    for batch in batches:
        if batch["phase"] == "measured":
            total_steps += batch["steps"]
            total_ms += batch["elapsed_ms"]

    if total_ms <= 0:
        return None

    checked_metric(total_ms)

    seconds = total_ms / 1000

    if seconds == 0:
        raise ValueError("Measured duration is too small")

    return checked_metric(total_steps / seconds)



def calculate_p95(frame_times):
    if not frame_times:
        return None

    ordered = sorted(frame_times)
    rank = math.ceil(len(ordered) * 0.95)

    return ordered[rank - 1]



def evaluate_gate(gate):
    value = gate_number(gate["value"])
    limit = gate_number(gate["limit"])

    if gate["operator"] == "<=":
        return value <= limit

    if gate["operator"] == ">=":
        return value >= limit

    raise ValueError("Unsupported gate operator")




def percentage_change(baseline, candidate):
    if baseline is None or candidate is None:
        return None

    if baseline == 0:
        return None

    change = (candidate - baseline) / baseline * 100

    return checked_metric(change)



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
        "median_tps": checked_metric(median(tps_values)) if tps_values else None,
        "median_p95": checked_metric(median(p95_values)) if p95_values else None
    }


def index_results(results):
    indexed = {}

    for result in results:
        run_id = result["run_id"]

        if run_id in indexed:
            raise ValueError(f"Duplicate run ID: {run_id}")

        indexed[run_id] = result

    return indexed


def select_result(results, run_id):
    indexed = index_results(results)

    if run_id not in indexed:
        raise ValueError(f"Run ID not found: {run_id}")

    return indexed[run_id]


def compare_experiments(results, baseline="baseline"):
    groups = {}

    for result in index_results(results).values():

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



def print_result(attempt):
    print("Experiment:", attempt["run_id"])
    print("Recipe:", attempt["recipe"])
    print("Comparison key:", attempt["comparison_key"])
    print("Treatment:", attempt["treatment"])
    print("Execution:", attempt["execution"])
    print("Evidence:", attempt["evidence"])

    print(
        "Throughput:",
        format_metric(attempt["tps"]),
        "steps/s"
    )

    print(
        "P95 frame time:",
        format_metric(attempt["p95_ms"]),
        "ms"
    )

    for gate in attempt["gates"]:
        print("Gate:", gate["name"])
        print("  Observed:", gate["value"], gate["unit"])
        print("  Limit:", gate["operator"], gate["limit"])
        print("  Verdict:", gate["verdict"].upper())

    print("Scientific verdict:", attempt["scientific_verdict"])

    if attempt["reason"] is not None:
        print("Outcome reason:", attempt["reason"])

    for artifact in attempt["artifacts"]:
        status = (
            "available"
            if artifact["available"]
            else "missing"
        )

        print(
            f"Artifact ({artifact['kind']}): "
            f"{artifact['path']} [{status}]"
        )

    for issue in attempt["issues"]:
        print("Issue:", issue)

    for measurement in attempt["unavailable_measurements"]:
        print("Unavailable:", measurement)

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


def build_report(results, comparisons):
    execution_counts = {
        "completed": 0,
        "refused": 0,
        "intervened": 0,
        "failed": 0,
        "interrupted": 0
    }

    scientific_counts = {
        "recorded_gates_pass": 0,
        "outside_tolerance": 0,
        "unknown": 0
    }

    partial_count = 0
    passed_gates = 0
    failed_gates = 0
    attempts = []
    review = []

    for result in results:
        execution_counts[result["execution"]] += 1

        if result["evidence"] == "partial":
            partial_count += 1

        gates = []

        for gate in result.get("gates", []):
            passed = evaluate_gate(gate)

            if passed:
                passed_gates += 1
            else:
                failed_gates += 1

            gates.append({
                "name": gate["name"],
                "value": str(gate_number(gate["value"])),
                "unit": gate["unit"],
                "operator": gate["operator"],
                "limit": str(gate_number(gate["limit"])),
                "verdict": "pass" if passed else "fail"
            })

        attempt = {
            "run_id": result["run_id"],
            "recipe": result["recipe"],
            "comparison_key": result["comparison_key"],
            "treatment": result["treatment"],
            "execution": result["execution"],
            "evidence": result["evidence"],
            "tps": calculate_tps(result.get("batches", [])),
            "p95_ms": calculate_p95(
                result.get("render_frame_ms", [])
            ),
            "gates": gates,
            "reason": result.get("reason"),
            "artifacts": result.get("artifacts", [])
        }

        assessment = assess_attempt(attempt)
        attempt.update(assessment)

        scientific_counts[
            assessment["scientific_verdict"]
        ] += 1

        if assessment["requires_review"]:
            review.append({
                "run_id": attempt["run_id"],
                "issues": assessment["issues"],
                "reason": attempt["reason"],
                "artifacts": attempt["artifacts"]
            })

        attempts.append(attempt)

    return {
        "report_schema": 2,
        "summary": {
            "attempts": len(results),
            "execution": execution_counts,
            "scientific_verdicts": scientific_counts,
            "partial_evidence": partial_count,
            "passed_gates": passed_gates,
            "failed_gates": failed_gates,
            "attempts_requiring_review": len(review)
        },
        "attempts": attempts,
        "comparisons": comparisons,
        "review": review
    }



def markdown_text(value):
    text = str(value)

    text = text.replace("\r", " ").replace("\n", " ")

    for character in "\\`*_{}[]<>#|!~":
        text = text.replace(character, "\\" + character)

    return text


def render_markdown(report):
    summary = report["summary"]

    lines = [
        "# Experiment Report",
        "",
        "## Summary",
        "",
        f"- Total attempts: {summary['attempts']}",
        f"- Partial evidence: {summary['partial_evidence']}",
        f"- Passed gates: {summary['passed_gates']}",
        f"- Failed gates: {summary['failed_gates']}",
        ""
    ]

    for status, count in summary["execution"].items():
        lines.append(f"- {status.capitalize()}: {count}")

    lines.extend([
        "",
        "## Experiment Attempts",
        "",
        "| Run | Treatment | Execution | Evidence | TPS | P95 (ms) |",
        "|---|---|---|---|---:|---:|"
    ])

    for attempt in report["attempts"]:
        lines.append(
            f"| {markdown_text(attempt['run_id'])} "
            f"| {markdown_text(attempt['treatment'])} "
            f"| {attempt['execution']} "
            f"| {attempt['evidence']} "
            f"| {format_metric(attempt['tps'])} "
            f"| {format_metric(attempt['p95_ms'])} |"
        )

    lines.extend(["", "## Comparisons", ""])

    for comparison in report["comparisons"]:
        recipe = markdown_text(comparison["recipe"])
        key = markdown_text(comparison["comparison_key"])
        baseline = markdown_text(comparison["baseline"])

        lines.extend([
            f"### {recipe} / {key}",
            "",
            f"Reference treatment: {baseline}",
            "",
            "| Treatment | Eligible / Attempts | TPS samples | P95 samples | Median TPS | Median P95 |",
            "|---|---:|---:|---:|---:|---:|"
        ])

        for name, data in comparison["treatments"].items():
            lines.append(
                f"| {markdown_text(name)} "
                f"| {data['eligible']}/{data['attempts']} "
                f"| {data['tps_samples']} "
                f"| {data['p95_samples']} "
                f"| {format_metric(data['median_tps'])} "
                f"| {format_metric(data['median_p95'])} |"
            )

        if not comparison["changes"]:
            lines.append("")
            lines.append("Comparison unavailable.")

        for name, change in comparison["changes"].items():
            tps = format_percentage(change["tps_change_pct"])
            p95 = format_percentage(change["p95_change_pct"])

            lines.extend([
                "",
                f"**{markdown_text(name)} relative to {baseline}**",
                f"- TPS change: {tps}",
                f"- P95 change: {p95}"
            ])

        lines.append("")

    lines.extend([
        "## Scientific and Engineering Gates",
        ""
    ])

    for attempt in report["attempts"]:
        run_id = markdown_text(attempt["run_id"])

        lines.append(f"### {run_id}")

        if attempt["reason"] is not None:
            reason = markdown_text(attempt["reason"])
            lines.append(f"- Outcome reason: {reason}")

        for artifact in attempt["artifacts"]:
            kind = markdown_text(artifact["kind"])
            path = markdown_text(artifact["path"])

            status = (
                "available"
                if artifact["available"]
                else "missing"
            )

            lines.append(
                f"- Artifact ({kind}): {path} [{status}]"
            )

        if not attempt["gates"]:

            lines.append("No recorded gates. Verdict unknown.")

        for gate in attempt["gates"]:
            name = markdown_text(gate["name"])
            unit = markdown_text(gate["unit"])
            verdict = gate["verdict"].upper()

            lines.append(
                f"- **{verdict}**: {name} — "
                f"{gate['value']} {unit}; "
                f"required {gate['operator']} {gate['limit']}"
            )

        lines.append("")

    
    lines.extend([
        "## Scientific Verdict Summary",
        "",
        "| Verdict | Attempts |",
        "|---|---:|"
    ])

    for verdict, count in summary["scientific_verdicts"].items():
        label = verdict.replace("_", " ").capitalize()
        lines.append(f"| {label} | {count} |")

    lines.extend([
        "",
        "## Outstanding Issues",
        "",
        f"Attempts requiring review: {summary['attempts_requiring_review']}",
        ""
    ])

    if not report["review"]:
        lines.append("No recorded issues requiring review.")

    for item in report["review"]:
        lines.append(
            f"### {markdown_text(item['run_id'])}"
        )

        for issue in item["issues"]:
            lines.append(f"- {markdown_text(issue)}")

        lines.append("")

    lines.extend([
        "",
        "## Unavailable Measurements",
        ""
    ])

    unavailable_found = False

    for attempt in report["attempts"]:
        missing = attempt["unavailable_measurements"]

        if missing:
            unavailable_found = True

            lines.append(
                f"- {markdown_text(attempt['run_id'])}: "
                + ", ".join(missing)
            )

    if not unavailable_found:
        lines.append("None.")

    lines.extend([
        "",
        "Unavailable measurements are not necessarily failures.",
        "",
        "Comparisons are descriptive and do not establish "
        "statistical significance."
    ])

    return "\n".join(lines)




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
            resolved = file.resolve(strict=True)

            if not resolved.is_relative_to(root):
                raise ValueError("File is outside the results directory")

            if not resolved.is_file():
                raise ValueError("Result is not a regular file")

            with resolved.open("r", encoding="utf-8") as source:
                result = load_json(source)

            validate_result(result)

            result["artifacts"] = resolve_artifacts(
                result.get("artifacts", []),
                resolved.parent,
                root
            )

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

    parser.add_argument(
        "--format",
        choices=["text", "markdown", "json", "compact"],
        default="text",
        help="Report output format"
    )
    parser.add_argument(
        "--run",
        help="Inspect a single attempt by its exact run ID"
    )    
    
    args = parser.parse_args(argv)

    if args.run is not None:
        if args.format not in ["text", "json"]:
            parser.error(
                "--run requires text or json output"
            )
    try:

        results = load_results(args.directory)

        if args.run is not None:
            selected = select_result(results, args.run)

            report = build_report([selected], [])

            report["scope"] = {
                "type": "attempt",
                "run_id": args.run
            }

        else:
            comparisons = compare_experiments(
                results,
                baseline=args.baseline
            )

            report = build_report(results, comparisons)


        if args.format == "json":
            print(json.dumps(report, indent=2, allow_nan=False))

        elif args.format == "markdown":
            print(render_markdown(report))

        elif args.format == "compact":
            print(render_compact(report))


        else:
            for attempt in report["attempts"]:
                print_result(attempt)

            if args.run is None:
                print_comparisons(report["comparisons"])

                print(
                    "Attempts requiring review:",
                    report["summary"]["attempts_requiring_review"]
                )


    except (OSError, ValueError, OverflowError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())


