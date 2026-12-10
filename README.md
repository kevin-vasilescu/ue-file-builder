# ue-file-builder

Turn a medical device's use specification, task analysis, use-related hazards, and study results into a traceable usability engineering document set and a readiness verdict.

> **Responsible use.** This tool is an organizing and analysis aid. It does **not** make a device compliant with IEC 62366-1, ISO 14971, or any FDA or EU requirement. It does not replace a quality-system process, qualified human factors and risk-management judgment, or regulatory advice. Risk-acceptance thresholds are illustrative defaults that each manufacturer must define. Sample devices are FICTIONAL.

## Why this exists

Usability evidence, use-related risk, and traceability usually live in disconnected spreadsheets and documents, which makes gaps easy to miss. `uefile` reads one project file and one results file and shows what is still missing.

## What you get (v0.1.0)

Nine Markdown documents per device: index, use specification, user groups, task analysis, use-related risk analysis, traceability matrix, results summary, verification status, readiness summary. Each has a document-control block and the responsible-use footer.

## Install

```
pip install git+https://github.com/kevin-vasilescu/ue-file-builder.git
```

## Quickstart

```
uefile sample --out ./tmp
uefile check ./tmp/penflow.ue.json --results ./tmp/penflow.results.csv
```

Output of `check` on the fictional PenFlow sample, captured from a real run of the code:

```
PenFlow v2.1 (fictional): NOT READY. 4 blockers: H1 residual risk is UNACCEPTABLE; M1 is EVIDENCE_OF_PROBLEMS; M2 is EVIDENCE_OF_PROBLEMS; M4 is NOT_VERIFIED
Blockers:
  - H1 residual risk is UNACCEPTABLE
  - M1 is EVIDENCE_OF_PROBLEMS
  - M2 is EVIDENCE_OF_PROBLEMS
  - M4 is NOT_VERIFIED
Warnings:
  - H4 has no linked task
```

Other commands: `uefile build`, `uefile plan --p 0.1`, `uefile bound --n 15`, `uefile validate`.

## Verification rules

| Status | Meaning |
|---|---|
| NOT_VERIFIED | No verifying task appears in a summative study |
| INSUFFICIENT_SAMPLE | A group has fewer than the configured participants for a verifying task |
| EVIDENCE_OF_PROBLEMS | A verifying task shows use errors, assists or close calls |
| VERIFIED | None of the above |

Blockers are residual UNACCEPTABLE hazards, mitigations that are not VERIFIED, and critical tasks without summative data. Use `uefile check --fail-on-blocker` as a CI gate.

## Exit codes

0 success, 1 data or validation error, 2 usage error, 3 blockers with `--fail-on-blocker`.

## Repository map

- `src/ue_file/`: the package
- `tests/`: tests and the PenFlow fixtures
- `tools/`: independent recomputation of the worked examples
- `docs/`: design decisions
- `.github/`: CI workflow

## Limitations

Thresholds are illustrative. The tool cannot judge hazard completeness or task realism. Wilson and exact bounds assume independent participants. The participant count is a configurable convention, not a guarantee of finding all problems. The discovery formula assumes equal per-participant probability. A READY verdict is a checklist result, not evidence of safety or compliance. Sample data is fictional and synthetic. Nothing generated is submission-ready without expert review.

## Privacy

No network access, no telemetry. Use participant codes, never names, and do not commit real study data to a public repo.

## Roadmap

HTML documents with charts, more sample devices, a portfolio dashboard, Hypothesis and golden tests, a release workflow.
