
# ExperimentLedger

A lightweight, dependency-free command-line utility for analyzing computational experiments, comparing performance, evaluating acceptance criteria, and identifying unresolved experimental findings.

ExperimentLedger is designed for software developers, computational researchers, and AI-assisted development workflows.

## Motivation

Successful program execution does not necessarily establish successful experimental results.

A simulation may complete while violating conservation requirements. An optimization may improve throughput while reducing accuracy. An interrupted benchmark may contain misleading performance measurements.

ExperimentLedger keeps execution status, evidence completeness, performance measurements, and scientific acceptance criteria separate.

## Features

- Recursive discovery of JSON experiment records.
- Versioned input validation.
- Weighted throughput calculations.
- Nearest-rank 95th-percentile frame durations.
- Median performance across experimental replicates.
- Compatibility-aware experiment comparisons.
- Configurable reference treatments.
- Numerical acceptance criteria.
- Identification of incomplete and unsuccessful attempts.
- Scientific verdict and review summaries.
- Plain text, Markdown, and JSON output.
- Defensive JSON parsing and numerical validation.
- Python standard-library implementation.
- No external dependencies or network services.

## Requirements

Python 3.13 was used for initial development and testing on Windows 11.

Other Python versions and operating systems have not yet been formally qualified.

## License

ExperimentLedger is released under the MIT License.

See [LICENSE](LICENSE) for details.

## Usage

From the project directory:

    python report.py examples

Generate a Markdown report:

    python report.py examples --format markdown

Generate a structured JSON report:

    python report.py examples --format json

Select an alternative reference treatment:

    python report.py examples --baseline candidate

Display available arguments:

    python report.py --help

Replace `examples` with any directory containing compatible experiment records.

## Input format

ExperimentLedger recursively discovers files named `result.json`.

Each file represents one experimental attempt.

Example:

    {
        "schema": 1,
        "run_id": "experiment-001",
        "recipe": "performance-test",
        "comparison_key": "fixture-a",
        "treatment": "baseline",
        "execution": "completed",
        "evidence": "complete",
        "batches": [
            {
                "phase": "measured",
                "steps": 128,
                "elapsed_ms": 1000
            }
        ]
    }

See [SCHEMA.md](SCHEMA.md) for the input contract.

## Comparison methodology

Experiments are grouped by recipe and comparison key.

Only completed attempts with complete evidence contribute to comparative performance statistics.

Throughput is calculated from total measured steps divided by total measured duration. Warmup batches are excluded.

Frame duration percentiles are calculated independently for each attempt before replicate statistics are calculated.

Treatment summaries use medians rather than selecting the best-performing attempt.

Comparisons are descriptive and do not establish statistical significance.

## Scientific assessment

Execution status, evidence completeness, and scientific verdicts are independent.

An experiment may execute successfully while failing a scientific or engineering acceptance criterion.

Missing measurements are represented as unavailable rather than zero.

Markdown and JSON reports identify recorded scientific verdicts and attempts requiring review.

## Testing

Run the complete automated test suite:

    python -m unittest discover -s tests -v

The initial development milestone passed 65 automated tests, covering numerical analysis, validation, comparison logic, command-line behavior, reporting, defensive parsing, and end-to-end workflows.

## Project origins

ExperimentLedger originated as an independent development utility for Particut, an experimental artificial life simulation derived from ALIEN.

It has no dependency on either simulation and can analyze compatible experimental records from other applications.

## Current limitations

- Input producers must supply compatible JSON records.
- Comparison keys must correctly represent experimental compatibility.
- Comparative statistics currently focus on throughput and frame duration.
- Arbitrary numerical acceptance criteria are supported, but arbitrary comparative metrics are not yet implemented.
- Invalid input records cause report generation to abort.
- Explicit retry tracking and raw artifact references are not yet implemented.
- Full recovery summaries are currently available in Markdown and JSON.
- Security hardening is preliminary and is not a comprehensive security audit.
- Real-world integration and development-efficiency improvements remain unqualified.

## Development status

Version 0.1.0 development prototype.

The core implementation has passed its initial automated test suite. Independent evaluation and production integration remain pending.

See [CHANGELOG.md](CHANGELOG.md) for development history.
