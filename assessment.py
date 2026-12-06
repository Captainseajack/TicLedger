
def assess_attempt(attempt):
    gates = attempt["gates"]

    eligible = (
        attempt["execution"] == "completed"
        and attempt["evidence"] == "complete"
    )

    issues = []
    unavailable = []

    if attempt["execution"] != "completed":
        issues.append(
            f"Execution status: {attempt['execution']}"
        )

    if attempt["evidence"] != "complete":
        issues.append("Evidence is incomplete")
    
    for artifact in attempt.get("artifacts", []):
        if artifact.get("available") is False:
            issues.append(
                f"Missing artifact: {artifact['path']}"
            )

    if attempt["tps"] is None:
        unavailable.append("throughput")

    if attempt["p95_ms"] is None:
        unavailable.append("frame timing")

    if not gates:
        unavailable.append("scientific gates")

    failed_gates = [
        gate["name"]
        for gate in gates
        if gate["verdict"] == "fail"
    ]

    if failed_gates:
        verdict = "outside_tolerance"

        for name in failed_gates:
            issues.append(f"Gate outside tolerance: {name}")

    elif eligible and gates:
        verdict = "recorded_gates_pass"

    else:
        verdict = "unknown"

    return {
        "scientific_verdict": verdict,
        "comparison_eligible": eligible,
        "unavailable_measurements": unavailable,
        "issues": issues,
        "requires_review": bool(issues)
    }
