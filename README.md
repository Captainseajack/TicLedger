
# ExperimentLedger

A lightweight, dependency-free command-line utility for analyzing computational experiments, evaluating scientific acceptance criteria, and recovering experimental findings efficiently.

Designed for software developers, computational researchers, and AI-assisted development workflows.

## Motivation

Successful program execution does not necessarily establish successful experimental results.

A simulation may complete while violating conservation requirements. An optimization may improve throughput while reducing accuracy. An interrupted benchmark may contain misleading performance measurements.

ExperimentLedger separates execution status, evidence completeness, performance measurements, and scientific verdicts.

Its reporting system supports progressive disclosure: begin with a compact summary, inspect individual attempts when necessary, and consult original evidence only when required.

## Features

- Recursive discovery of JSON experiment records.
- Versioned input and output contracts.
- Weighted throughput calculations.
- Nearest-rank 95th-percentile frame durations.
- Median replicate statistics.
- Compatibility-aware experiment comparisons.
- Exact decimal scientific gate comparisons.
- Outcome reason preservation.
- Multiple evidence references per attempt.
- Missing artifact detection.
- Scientific verdicts and outstanding issue summaries.
- Context-efficient compact reports.
- Targeted inspection by unique run identifier.
- Plain text, Markdown, and JSON output.
- Defensive input parsing and numerical validation.
- No external dependencies or network services.

## Requirements

Python 3.13 was used for development and testing on Windows 11.

Other Python versions and operating systems have not yet been formally qualified.

## Quick start

From the project directory:

    python -B report.py examples --format compact

Replace `examples` with any directory containing compatible experiment records.

## Reporting workflow

| Command | Purpose |
|---|---|
| --format compact | Routine experimental summaries |
| --run RUN_ID | Inspect one attempt |
| --format text | Detailed terminal output |
| --format markdown | Human-readable collection report |
| --format json | Complete structured report |

### Routine analysis

    python -B report.py examples --format compact

### Investigate an individual attempt

    python -B report.py examples --run experiment-003

### Retrieve structured attempt details

    python -B report.py examples --run experiment-003 --format json

### Generate a complete report

    python -B report.py examples --format markdown

### Select a reference treatment

    python -B report.py examples --baseline candidate --format compact

### Display available arguments

    python -B report.py --help

## Input format

ExperimentLedger recursively discovers files named `result.json`.

Each file represents one experimental attempt.

See [SCHEMA.md](SCHEMA.md) for the complete input contract, numerical semantics, evidence-reference conventions, and output contract.

## Comparison methodology

Experiments are grouped by recipe and comparison key.

Only completed attempts with complete evidence are eligible for comparative performance statistics.

Eligibility is a status filter, not a guarantee that measurements are available or that scientific criteria have passed.

Throughput is calculated from total measured steps divided by total measured duration. Warmup batches are excluded.

Frame duration percentiles are calculated independently for each attempt before replicate statistics are calculated.

Treatment summaries use medians and report individual metric sample counts.

Comparisons are descriptive and do not establish statistical significance.

## Scientific assessment

Execution status, evidence completeness, and scientific verdicts are independent.

Scientific gate values and limits are compared using exact decimal representations of the supplied JSON numbers.

Missing measurements are represented as unavailable rather than zero.

Missing referenced artifacts warrant review but do not automatically invalidate otherwise available measurements.

## Context economy

Compact reports prioritize comparative results, sample counts, scientific failures, unsuccessful attempts, missing measurements, and recovery information.

A three-attempt synthetic investigation produced:

| Format | Lines | UTF-8 bytes |
|---|---:|---:|
| Compact | 13 | 683 |
| Text | 77 | 1990 |
| Markdown | 80 | 1967 |
| JSON | 179 | 4363 |

Measurements use normalized line endings.

Compact output was approximately 65% smaller than Markdown and 84% smaller than JSON for this fixture.

These measurements do not establish equivalent AI token or credit savings.

Report length varies with the number and complexity of experimental findings.

## Testing

    python -B -m unittest discover -s tests -v

The v0.2 development milestone recorded:

- 97 automated tests.
- 96 passed.
- 1 skipped because symbolic link creation was unavailable.
- 0 failures.

## Project origins

ExperimentLedger originated as an independent development utility for Particut, an experimental artificial life simulation derived from ALIEN.

It has no dependency on either simulation and can analyze compatible experimental records from other applications.

## Current limitations

- Input producers must supply compatible JSON records.
- Comparison keys and evidence completeness depend on producer accuracy.
- Comparative statistics currently focus on throughput and frame duration.
- Arbitrary comparative metrics are not yet implemented.
- Performance statistics use approximate floating-point arithmetic.
- Exact gate comparisons cannot recover precision lost by the producer.
- Invalid input records cause report generation to abort.
- Targeted inspection validates the entire collection before selecting an attempt.
- Explicit retry relationships and comprehensive provenance tracking are deferred.
- Referenced artifacts are not opened or interpreted.
- Filesystem protection is preliminary and not a comprehensive security audit.
- Use is currently intended for trusted local experimental records.
- Broader platform compatibility remains unqualified.

## Development status


## Development status

Version 0.2.0.

ExperimentLedger has passed independent qualification using
historical Particut benchmark measurements and watchdog evidence.

Qualification verified:

- Reproduction of historical performance comparisons.
- Exact decimal scientific gate evaluation.
- Intervention reason preservation.
- Missing artifact detection.
- Compact reporting and targeted attempt inspection.

The automated test suite contains 97 tests:
96 passed, one skipped, and zero failed.

ExperimentLedger has been accepted for trusted local
experimental records.

The first external result producer has been implemented
and passed offline integration testing. Live integration
qualification remains pending.

Broader platform compatibility, comprehensive filesystem
security, and actual AI token and credit savings remain
unqualified.

See [CHANGELOG.md](CHANGELOG.md) for development history.


## License

ExperimentLedger is released under the MIT License.

See [LICENSE](LICENSE) for details.
