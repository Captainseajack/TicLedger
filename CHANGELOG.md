
# Changelog

All notable changes to ExperimentLedger will be documented here.

## 0.1.0 - Unreleased

### Added

- Recursive discovery of JSON experiment records.
- Versioned input validation.
- Weighted throughput calculations.
- Nearest-rank frame duration percentiles.
- Median replicate statistics.
- Compatibility-aware experiment comparisons.
- Configurable reference treatments.
- Numerical acceptance criteria.
- Command-line interface.
- Plain text, Markdown, and JSON reporting.
- Scientific verdict classification.
- Incomplete evidence and outstanding issue summaries.
- Duplicate experiment identifier detection.
- Defensive JSON parsing.
- Numerical overflow and nonfinite value checks.
- Filesystem containment checks for input files.
- Automated numerical and validation tests.
- End-to-end experimental workflow tests.
- README and provisional input schema documentation.

### Validation

- 65 automated tests passed on Windows 11 using Python 3.13.
- Verified synthetic experimental comparisons containing successful, failed, refused, interrupted, and intervened attempts.
- Verified exclusion of incompatible and incomplete attempts from comparative statistics.
- Verified that tested reporting workflows left input record contents unchanged.

### Known limitations

- Actual integration with Particut remains pending.
- General-purpose comparative metrics are not implemented.
- Explicit retry relationships and artifact references are deferred.
- Broader platform compatibility remains unqualified.
- Development-efficiency improvements have not yet been measured.
- Comprehensive security qualification remains pending.
