
# ExperimentLedger Input Schema

Version: 1

Status: Provisional

## Record organization

Each experimental attempt is represented by a UTF-8 JSON file named `result.json`.

A results directory may contain multiple attempts in separate subdirectories.

Each attempt must have a unique run identifier within the analyzed collection.

## Required fields

| Field | Type | Description |
|---|---|---|
| schema | Integer | Must equal 1 |
| run_id | String | Unique experimental attempt identifier |
| recipe | String | Experimental procedure identifier |
| comparison_key | String | Identifier representing comparable experimental conditions |
| treatment | String | Experimental variant or implementation |
| execution | String | Execution outcome |
| evidence | String | Evidence completeness |

Required strings must be nonempty and printable.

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

Evidence completeness is supplied by the experiment producer.

## Optional fields

### batches

An array of measurement objects.

Each object contains:

| Field | Type | Constraint |
|---|---|---|
| phase | String | warmup or measured |
| steps | Integer | Nonnegative |
| elapsed_ms | Number | Finite and greater than zero |

Throughput is calculated using only measured batches.

Total measured steps are divided by total measured duration in seconds.

### render_frame_ms

An array of finite, positive frame durations expressed in milliseconds.

The 95th percentile is calculated using the nearest-rank method.

### gates

An array of numerical acceptance criteria.

Each object contains:

| Field | Type | Description |
|---|---|---|
| name | String | Acceptance criterion identifier |
| value | Number | Observed measurement |
| unit | String | Measurement unit |
| operator | String | <= or >= |
| limit | Number | Acceptance threshold |

Both value and limit must be finite numbers.

The observed value is evaluated against the limit using the supplied operator.

## Missing measurements

Optional measurement arrays may be omitted or empty.

Missing measurements must not be represented as zero.

Null values are not supported inside measurement arrays or as gate measurements.

Unavailable calculated metrics are represented as null in JSON reports.

## Comparison rules

Only attempts sharing the same recipe and comparison key are grouped together.

Treatments identify alternative experimental conditions within each group.

Only completed attempts with complete evidence contribute to comparative statistics.

The producer is responsible for ensuring that comparison keys correctly represent compatible conditions.

ExperimentLedger does not independently establish physical, scientific, or environmental equivalence.

## Scientific verdicts

The reporting system distinguishes three verdicts:

- recorded_gates_pass
- outside_tolerance
- unknown

A completed attempt with complete evidence and at least one recorded gate receives recorded_gates_pass when all recorded gates pass.

Any recorded failed gate produces outside_tolerance.

Other cases produce unknown.

These verdicts describe available evidence, not the validity of an entire scientific theory or experiment.

## Numerical semantics

Scientific gate values and limits are read directly
from JSON numerical literals using exact decimal
representations.

Gate comparisons do not use binary floating-point
rounding.

Throughput, frame durations, and comparative
performance statistics use ordinary floating-point
arithmetic.

Nonfinite values, detected overflow, and nonzero
floating-point inputs that underflow to zero are
rejected.

Scientific gate measurements must be JSON numbers
in input records.

Output schema version 2 represents scientific gate
values and limits as decimal strings to preserve
their precision during serialization and subsequent
consumption.

## Output contract

JSON reports currently use report_schema version 2.

The report contains:

- summary
- attempts
- comparisons
- review

The output contract remains provisional during initial development.

## Exit codes

- 0: Report generated successfully.
- 1: Handled input or processing failure.
- 2: Invalid command-line arguments.

Failed scientific acceptance criteria do not themselves cause a nonzero exit code.

## Validation behavior

Unsupported schemas, duplicate JSON keys, invalid required fields, nonfinite measurements, duplicate run identifiers, and detected numerical overflow are rejected.

Invalid records cause report generation to abort.

The utility does not execute commands contained in experiment records.

## Versioning

Future incompatible input changes require a new schema version.

This specification describes the initial implementation and remains subject to independent qualification.
