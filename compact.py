
def compact_number(value):
    if value is None:
        return "NA"

    return f"{value:.6g}"


def compact_percentage(value):
    if value is None:
        return "NA"

    return f"{value:+.4g}%"


def format_measurement(
    value, samples, unit="", change=None, compare=False
):
    measurement = compact_number(value)

    if unit and value is not None:
        measurement += f" {unit}"

    details = f"n={samples}"

    if compare:
        details += f", delta={compact_percentage(change)}"

    return f"{measurement} ({details})"


def render_comparison(comparison):
    lines = []

    recipe = comparison["recipe"]
    key = comparison["comparison_key"]
    baseline = comparison["baseline"]
    treatments = comparison["treatments"]
    changes = comparison["changes"]

    lines.append(
        f"{recipe} / {key}; reference={baseline}"
    )

    for name, treatment in treatments.items():
        change = changes.get(name, {})
        compare = name != baseline and baseline in treatments

        tps = format_measurement(
            treatment["median_tps"],
            treatment["tps_samples"],
            change=change.get("tps_change_pct"),
            compare=compare
        )

        p95 = format_measurement(
            treatment["median_p95"],
            treatment["p95_samples"],
            unit="ms",
            change=change.get("p95_change_pct"),
            compare=compare
        )

        eligible = treatment["eligible"]
        attempts = treatment["attempts"]

        lines.append(
            f"  {name} [{eligible}/{attempts}]: "
            f"TPS {tps}; p95 {p95}"
        )

    if baseline not in treatments:
        lines.append(
            "  Comparison unavailable: reference absent."
        )

    elif len(treatments) == 1:
        lines.append(
            "  Comparison unavailable: no alternative treatment."
        )

    else:
        reference = treatments[baseline]

        for name, change in changes.items():
            candidate = treatments[name]

            metrics = [
                ("TPS", "median_tps", "tps_change_pct"),
                ("p95", "median_p95", "p95_change_pct")
            ]

            for label, metric, delta in metrics:
                if change[delta] is not None:
                    continue

                if reference[metric] is None:
                    reason = "reference measurement unavailable"

                elif candidate[metric] is None:
                    reason = "candidate measurement unavailable"

                elif reference[metric] == 0:
                    reason = "reference is zero"

                else:
                    reason = "change unavailable"

                lines.append(
                    f"  {name}: {label} delta NA ({reason})."
                )

    return lines


def render_attempt_findings(attempt):
    lines = []
    run_id = attempt["run_id"]

    failed_gates = [
        gate for gate in attempt["gates"]
        if gate["verdict"] == "fail"
    ]

    gate_issues = {
        f"Gate outside tolerance: {gate['name']}"
        for gate in failed_gates
    }

    details = [
        issue for issue in attempt["issues"]
        if issue not in gate_issues
    ]

    reason = attempt["reason"]

    if reason is not None:
        details.append(f"Reason: {reason}")

    elif attempt["execution"] != "completed":
        details.append("Reason not recorded")

    unavailable = attempt["unavailable_measurements"]

    artifacts = attempt["artifacts"]

    missing_artifacts = [
        artifact for artifact in artifacts
        if not artifact["available"]
    ]

    if details:
        lines.append(
            f"{run_id}: " + "; ".join(details)
        )

    for gate in failed_gates:
        lines.append(
            f"{run_id}: FAIL {gate['name']}: "
            f"{gate['value']} {gate['unit']}; "
            f"required {gate['operator']} {gate['limit']}"
        )

    if unavailable:
        lines.append(
            f"{run_id}: unavailable: "
            + ", ".join(unavailable)
        )

    if details or failed_gates or unavailable or missing_artifacts:
        if artifacts:
            references = []

            for artifact in artifacts:
                reference = (
                    f"{artifact['kind']}={artifact['path']}"
                )

                if not artifact["available"]:
                    reference += " [missing]"

                references.append(reference)

            lines.append(
                f"{run_id}: evidence: "
                + "; ".join(references)
            )

    return lines


def render_compact(report):
    summary = report["summary"]
    lines = []

    execution = ", ".join(
        f"{count} {status}"
        for status, count in summary["execution"].items()
        if count > 0
    )

    lines.append(
        f"{summary['attempts']} attempts: {execution}."
    )

    unknown = summary["scientific_verdicts"]["unknown"]

    lines.append(
        f"Gates: {summary['passed_gates']} pass, "
        f"{summary['failed_gates']} fail; "
        f"{unknown} unknown verdicts."
    )

    lines.append(
        f"Review: {summary['attempts_requiring_review']}; "
        f"partial evidence: {summary['partial_evidence']}."
    )

    for comparison in report["comparisons"]:
        lines.append("")
        lines.extend(render_comparison(comparison))

    findings = []

    for attempt in report["attempts"]:
        findings.extend(
            render_attempt_findings(attempt)
        )

    if findings:
        lines.append("")
        lines.extend(findings)

    else:
        lines.append("")
        lines.append("No outstanding findings.")

    lines.append("")
    lines.append(
        "[eligible/attempts]; n=metric samples; "
        "NA=unavailable; comparisons descriptive."
    )

    return "\n".join(lines)
