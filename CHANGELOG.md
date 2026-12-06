
# Changelog

All notable changes to ExperimentLedger will be documented here.


## 0.2.0 - Unreleased

### Added

- Optional outcome reasons for experimental attempts.
- Multiple evidence references per attempt.
- Artifact availability and containment checks.
- Review findings for missing referenced artifacts.
- Exact decimal scientific gate evaluation.
- Compact context-efficient reporting.
- Targeted attempt inspection by run identifier.
- Explicit scope metadata for targeted JSON reports.

### Changed

- Unified text reporting with the authoritative report model.
- Incremented the structured output schema to version 2.
- Serialized scientific gate values and limits as decimal strings.
- Reduced repetitive information in compact reports.
- Clarified comparison eligibility and metric sample counts.
- Expanded input and output contract documentation.

### Fixed

- Loss of recorded intervention causes.
- Incorrect scientific verdicts caused by decimal-to-binary rounding.
- Silent nonzero-to-zero underflow during performance input conversion.
- Missing artifact references not producing review findings.

### Validation

- 97 automated tests: 96 passed, 1 skipped, 0 failed.
- Corrected both numerical precision cases identified during independent qualification.
- Verified targeted attempt inspection and evidence recovery.
- Reduced compact output from 812 to 683 bytes on the synthetic example collection.
- Compact output was approximately 65% smaller than Markdown and 84% smaller than JSON for that collection.

### Independent qualification

- Accepted for trusted local experimental records.
- Reproduced historical benchmark comparisons.
- Verified correction of previously identified numerical
  precision defects.
- Verified recovery of recorded watchdog intervention causes.
- Historical five-attempt compact report was approximately
  54% smaller than Markdown and 74% smaller than JSON.
- First external result producer passed offline integration
  qualification.

### Known limitations

- Actual producer integration remains pending.
- External symbolic link containment testing was skipped.
- Token and credit savings have not been independently established.
- Arbitrary comparative metrics, comprehensive provenance, and explicit retry relationships remain deferred.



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
