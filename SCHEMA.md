
# ExperimentLedger Data Contract

Input schema: 1

Output schema: 2

Status: Provisional, pending producer integration agreement.

## Record organization

Each experimental attempt is represented by a UTF-8 JSON file named `result.json`.

A results directory may contain multiple attempts in separate subdirectories.

Run identifiers must be unique within the entire analyzed collection.

## Required input fields

| Field | Type | Description |
|---|---|---|
| schema | Integer | Must equal 1 |
| run_id | String | Unique experimental attempt identifier |
| recipe | String | Experimental procedure identifier |
| comparison_key | String | Opaque identifier representing compatible experimental conditions |
| treatment | String | Experimental variant or implementation |
| execution | String | Execution outcome |
| evidence | String | Evidence completeness |

Required strings must be nonblank and printable.

## Execution states

- completed
- refused
- intervened
- failed
- interrupted

Execution status describes program execution, not scientific success.

## Evidence states

- complete
- partial

Evidence completeness is supplied by the producer.

## Optional input fields

### batches

An array of measurement objects.

| Field | Type | Constraint |
|---|---|---|
| phase | String | warmup or measured |
| steps | Integer | Nonnegative and within supported numerical range |
| elapsed_ms | Number | Finite and greater than zero |

Throughput equals total measured steps divided by total measured duration in seconds.

Warmup measurements are excluded.

### render_frame_ms

An array of finite, positive frame durations in milliseconds.

The 95th percentile is calculated using the nearest-rank method.

### gates

An array of numerical acceptance criteria.

| Field | Type | Description |
|---|---|---|
| name | String | Acceptance criterion identifier |
| value | Number | Observed measurement |
| unit | String | Measurement unit |
| operator | String | <= or >= |
| limit | Number | Acceptance threshold |

Names and units must be nonblank and printable.

Values and limits must be finite JSON numbers.

The observed value is compared with the limit using the supplied operator.

### reason

An optional nonblank, printable string describing the recorded outcome.

Example:

    "reason": "Private-memory growth forecast"

Reasons are supplied by the producer rather than inferred from performance data.

For unsuccessful attempts, producers should provide a concise recorded cause whenever available.

### artifacts

An optional array of evidence-reference objects.

| Field | Type | Description |
|---|---|---|
| kind | String | Evidence category |
| path | String | Relative evidence file path |

Example:

    "artifacts": [
        {
            "kind": "outcome",
            "path": "outcome.txt"
        },
        {
            "kind": "telemetry",
            "path": "logs/sensors.jsonl"
        }
    ]

Artifact categories are extensible and are not restricted to a predefined enumeration.

Input paths are relative to the directory containing the attempt's result.json.

Use forward-slash separators.

Absolute paths, parent-directory traversal, backslashes, and prohibited path characters are rejected.

Resolved targets must remain within the results collection root.

Existing targets must be regular files.

Missing targets are reported as unavailable and warrant review.

ExperimentLedger checks artifact availability but does not open or interpret referenced files.

These checks are intended for trusted local collections. Hostile filesystems, concurrent modification, and all platform-specific filesystem behaviors have not been qualified.

## Missing measurements

Optional measurement arrays may be omitted or empty.

Missing measurements must not be represented as zero.

Null values are not supported inside measurement arrays or as gate measurements.

Unavailable calculated metrics are represented as null in structured reports and NA in compact reports.

## Numerical semantics

Scientific gate values and limits are read directly from JSON numerical literals using exact decimal representations.

Gate comparisons do not use binary floating-point rounding.

Performance measurements and comparative statistics use ordinary floating-point arithmetic.

Nonfinite values, detected overflow, and nonzero decimal inputs that underflow to zero during floating-point conversion are rejected.

Exact decimal comparisons cannot recover precision lost before an input record was produced.

## Comparison rules

Attempts are grouped by recipe and comparison key.

Treatments identify experimental variants within each group.

Only completed attempts with complete evidence are eligible for comparative performance statistics.

Eligible attempts may nevertheless lack some or all performance measurements.

Each metric has its own sample count.

Scientific failure does not automatically exclude an otherwise eligible timing measurement.

Missing artifact references warrant review but do not automatically change producer-supplied execution or evidence states.

Treatment summaries use medians.

Percentage changes require an available, nonzero reference measurement and an available candidate measurement.

The producer is responsible for establishing compatible experimental conditions.

ExperimentLedger does not independently establish physical, scientific, or environmental equivalence.

## Scientific verdicts

Three verdicts are supported:

- recorded_gates_pass
- outside_tolerance
- unknown

Any recorded failed gate produces outside_tolerance.

A completed attempt with complete evidence and at least one recorded gate receives recorded_gates_pass when all recorded gates pass.

Other cases produce unknown.

Scientific verdicts describe recorded evidence rather than the validity of an entire scientific theory or experiment.

## Review requirements

Attempts warrant review when they contain:

- Unsuccessful execution.
- Partial evidence.
- Failed scientific gates.
- Missing referenced artifacts.

Unavailable optional measurements do not independently constitute failures.

## Structured output contract

JSON reports use report_schema version 2.

The top-level report contains:

- report_schema
- summary
- attempts
- comparisons
- review

Individual attempts include:

- Identity and grouping fields.
- Execution and evidence states.
- Calculated performance measurements.
- Scientific gates and verdicts.
- Outcome reason.
- Artifact references.
- Comparison eligibility.
- Unavailable measurements.
- Review issues and status.

Gate values and limits are serialized as decimal strings to preserve their precision.

An absent outcome reason is represented as null.

Artifact references contain kind, path, and available fields.

Output artifact paths are relative to the results collection root, rather than the individual attempt directory.

Output schema 2 changes the gate value and limit types from JSON numbers to decimal strings.

## Targeted inspection

The --run argument selects an attempt by its exact run identifier.

Targeted inspection supports text and JSON output.

The entire collection is validated before selection.

Targeted JSON reports retain the ordinary report structure, contain only the selected attempt, and have an empty comparisons array.

They additionally contain:

    "scope": {
        "type": "attempt",
        "run_id": "experiment-003"
    }

## Compact output

Compact reports are derived from the same authoritative report model as other formats.

They prioritize comparative statistics, sample counts, failed gates, recovery information, and missing evidence.

Compact numerical performance values may be rounded for presentation. Scientific gate values retain their decimal precision.

Compact output is intended for interpretation, not as a stable machine-parsing interface.

Use JSON output for structured programmatic consumption.

## Exit codes

- 0: Report generated successfully.
- 1: Handled input or processing failure.
- 2: Invalid command-line arguments.

Failed scientific gates and unsuccessful experimental attempts do not themselves cause a nonzero exit code.

An unknown requested run identifier produces exit code 1.

## Validation behavior

Unsupported schemas, duplicate JSON keys, invalid required fields, nonfinite measurements, duplicate run identifiers, and detected numerical overflow are rejected.

Invalid records cause report generation to abort.

ExperimentLedger does not execute commands contained in input records.

Producers should publish complete result records atomically and preserve original evidence independently.

## Responsibilities

The producer owns:

- Measurement collection.
- Experimental compatibility.
- Evidence completeness.
- Recorded outcome causes.
- Provenance.
- Retry policy.
- Publication of normalized records.

ExperimentLedger owns:

- Input validation.
- Supported numerical calculations.
- Descriptive comparisons.
- Scientific gate evaluation.
- Evidence-reference validation.
- Report generation.

## Versioning

Existing version 1 input records remain supported.

The optional reason and artifacts fields are additive input extensions.

Incompatible changes require an appropriate schema version increment.

The contract remains provisional until producer integration has been qualified.
