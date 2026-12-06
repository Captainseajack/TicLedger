
import json
import math
from pathlib import Path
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


def main():
    results_directory = Path("examples")

    for file in results_directory.rglob("result.json"):
        with file.open("r", encoding="utf-8") as source:
            result = json.load(source)

        validate_result(result)

        print("Experiment:", result["run_id"])
        print("Recipe:", result["recipe"])
        print("Execution:", result["execution"])
        print("Evidence:", result["evidence"])

        tps = calculate_tps(result.get("batches", []))
        p95 = calculate_p95(result.get("render_frame_ms", []))

        print("Throughput:", tps, "steps/s")
        print("P95 frame time:", p95, "ms")

        for gate in result.get("gates", []):
            passed = evaluate_gate(gate)
            verdict = "PASS" if passed else "FAIL"

            print("Gate:", gate["name"])
            print("  Observed:", gate["value"], gate["unit"])
            print("  Limit:", gate["operator"], gate["limit"])
            print("  Verdict:", verdict)

        print("-" * 40)


if __name__ == "__main__":
    main()
