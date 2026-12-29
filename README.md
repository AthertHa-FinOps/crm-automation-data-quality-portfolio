# CRM automation, data quality and operations review

Hans Atherton | Self-directed work sample | Fictional records

This portfolio compares 700 source leads with a 733-row CRM export. The Python script flags possible duplicates, inconsistent contact details and missing information. It preserves the original records and links to the source row when there is exactly one normalized email match.

## Work samples

| Area | What to inspect |
|---|---|
| CRM data quality and master data | [Record matching, duplicate candidates and field conflicts](02-crm-data-quality/README.md) |
| Back-office operations and exception review | [Local review queue, source comparison and decision history](04-local-demo/README.md) |
| Document review and financial reconciliation | [Document versions, signatures and invoice discrepancies](02-crm-data-quality/OPERATIONS_REVIEW.md) |
| Onboarding and compliance support | [Missing evidence and recorded-information checks](02-crm-data-quality/OPERATIONS_REVIEW.md) |
| QA, UAT and automated recommendation review | [Acceptance scenarios and regression tests](02-crm-data-quality/tests/test_operations_review.py) |

The operations exercise uses eight fictional cases and prewritten recommendations. The rules flag disagreements for review; they do not approve records or call an AI model. The CRM dashboard remains available separately.

## Combined operations and response review

The [business operations and response review workbench](https://github.com/AthertHa-FinOps/AI-Output-Evaluation-Content-Accuracy-Review) connects the eight fictional operations cases in this repository with the existing English–Spanish response-review exercises. It displays the original source and observed record, accepts a review decision on the simulated recommendation and shows the rule comparison after the first decision. The [integration guide](https://github.com/AthertHa-FinOps/AI-Output-Evaluation-Content-Accuracy-Review/blob/c5b563cc749770832634ddf9ea1b8b770a963a68/ai-evaluation/local-review/OPERATIONS_INTEGRATION.md) explains how to reproduce the combined review locally. The CRM dashboard below remains a separate way to inspect the contact reconciliation.

## Run the local demo

From the repository root, with Python 3.10 or later:

```sh
python 04-local-demo/app.py
```

Open http://127.0.0.1:8765/. Search for `C00007` to compare a conflicting surname, or `C00004` to find a duplicate candidate. Record a proposed review action and see it in the history. Notes go into a separate local SQLite database; the original CSV files stay unchanged.

[Dashboard guide](04-local-demo/README.md) · [Case study](CRM_CASE_STUDY.md) · [Interview walkthrough](docs/INTERVIEW_WALKTHROUGH.md)

## Sample results

| Control | Result |
|---|---:|
| CRM rows preserved | 733 / 733 |
| Rows flagged for review | 311 |
| Flag occurrences (some rows have multiple flags) | 399 |
| Repeated-email groups | 40 groups of two, covering 80 rows |
| CRM rows with one source-email match | 687 |

The dataset was designed to contain errors. These numbers do not measure a business's error rate or detection accuracy on unseen contacts. The generator starts with 700 leads, omits 40, copies 40 CRM rows, adds 18 CRM-only rows without email and adds 15 CRM-only rows with email. That produces 733 CRM rows. See the [manager summary](docs/OPERATIONS_BRIEF.md) for the flag breakdown and [count reconciliation](docs/COUNT_RECONCILIATION.md) for how the Python and SQL email-match counts differ.

## Three sample exceptions

| Record | Evidence from the fictional files | Proposed next step |
|---|---|---|
| [C00007](docs/REVIEW_DECISIONS.md) | CRM surname `Patei`; source L0640 says `Patel` | Verify which value is authoritative before changing anything |
| [C00016](docs/REVIEW_DECISIONS.md) | CRM phone `416-555-0598`; source L0315 says `416-555-3858` | Ask the record owner to confirm the current number |
| [C00004 / C00522](docs/REVIEW_DECISIONS.md) | Both share one normalized email and source L0419 | Check identity and inquiry history; do not merge on email alone |

The script fills in `matched_source_id` only when there is a unique source-email match. Use it to look up the original lead. A shared email address does not establish identity or authorize a CRM change. The examples are suggested follow-up actions; the personal review remains pending.

[Review CSV](02-crm-data-quality/outputs/crm_review.csv) · [Control report](02-crm-data-quality/outputs/control_report.md) · [Data standards and review SOP](docs/DATA_STANDARDS.md) · [Python code](02-crm-data-quality/run_analysis.py)

## Testing and integration status

Python and ten SQLite cross-checks use the same synthetic files. Tests cover preservation of original fields, source links, ambiguous matches, possible duplicates, conflicting values and rejection of blank or duplicate IDs. [GitHub Actions](.github/workflows/data-quality-tests.yml) verifies the code and regenerated outputs.

A separate [n8n prototype](01-lead-to-crm-automation/README.md) received a fictional lead without an email and returned HTTP 422 / `MISSING_EMAIL` in a local run ([T03 record](01-lead-to-crm-automation/evidence/T03-2026-11-03.md)). The [offline workflow harness](01-lead-to-crm-automation/evidence/OFFLINE-SCENARIOS.md) also executes workflow branches against an in-memory CRM. It tests creation, updates, invalid inputs, ambiguous results, retries and failed writes. HubSpot create/update actions remain unverified. Power Automate is a design exercise; no working integration has been built.

## Relevant paid work

At HOOPP (June 2005 to June 2008), I was a Project Analyst (Contract) in QRM, working on pension-system defect remediation related to a migration. I audited affected accounts, recalculated pension figures, compared records with payments to pensioners and worked through peer review.

My real estate work since 2012 has involved checking agreements, amendments, identity documents and financial records, then resolving discrepancies before deadlines. The portfolio applies similar review principles to fictional CRM data. It does not represent paid CRM administration.

AI assisted with the fictional datasets, scripts, proposed actions and documentation. The automated tests can be rerun. The sample case dispositions have not been independently adjudicated by me, and no real customer data, approved CRM corrections or live HubSpot deployment are included.

## Reproduce the results

With Python and Node.js installed, run `python scripts/verify_portfolio.py` to regenerate the reconciliation output, run all test suites and check the input and output files for changes. No credentials or external CRM service are needed.
