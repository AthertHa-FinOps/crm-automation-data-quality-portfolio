# CRM data quality and record review

A runnable, read-only case study using fictional contact records. No live CRM records are changed.

## Business task

The fictional source has 700 leads and the separate CRM export contains 733 rows. The review explains why the counts differ, identifies possible duplicates and flags fields that need to be checked against the source.

## What the analysis does

1. Reads the original CSV exports without overwriting or deleting records.
2. Checks email normalization, invalid or missing values, phone formats, province variants and blank lead sources.
3. Flags possible duplicate contact emails and retains the records for human review.
4. Compares CRM and source data by normalized email. It includes the source-record ID when exactly one source email matches and flags conflicting surnames or phone values.
5. Runs ten SQLite checks and writes a review file and control report.
6. Rejects blank or duplicate record IDs. Automated tests cover source traceability, preservation of fields, supported exceptions and matching edge cases.

## Review files

| File | Purpose |
|---|---|
| [Source leads](data/source_leads.csv) | 700 synthetic source leads |
| [CRM export](data/crm_export.csv) | 733 synthetic CRM rows |
| [Review output](outputs/crm_review.csv) | Original CRM fields, proposed normalized values, source-match status, traceable source ID where available and flags |
| [Control report](outputs/control_report.md) | Totals, quality checks and limits on review decisions |
| [Python analysis](run_analysis.py) | Runnable non-destructive processing |
| [SQLite queries](sql/queries.sql) | Ten cross-check queries using the same fictional extracts |
| [Automated tests](tests/test_review.py) | Preservation, duplicate flags, normalization and SQLite checks |
| [Edge-case tests](tests/test_edge_cases.py) | Shared email, ambiguous sources, invalid addresses and conflicting details |

## Run without installing packages

From the repository root:

```bash
python 02-crm-data-quality/run_analysis.py
python -m unittest discover -s 02-crm-data-quality/tests -v
```

The analysis uses the Python 3.10+ standard library. GitHub Actions also runs the checks. You do not need a CRM account, OAuth token or production credentials to work with the fictional data.

## Reading the output

`ONE_EMAIL_MATCH` means one source email key matches and does not establish that the CRM contact is unique. The script fills in `matched_source_id` only for that source match. `PASS_PRELIMINARY` means the script found no flags; the record still lacks human approval. Changed or malformed addresses may account for some of the 52 source email keys without a CRM match, so the count cannot establish that 52 contacts are missing.

## Business decisions

Define the source of truth and matching rules before changing a record. [Data standards and a proposed operating procedure](../docs/DATA_STANDARDS.md) describe how a coordinator would investigate exceptions and seek authorization. The script flags duplicate email groups while preserving all their records. A source mismatch warrants investigation, since a valid CRM record could differ from an extract. Confirm invalid addresses and conflicting source values before any merge or update.

## Additional operations exercise

The [document and financial operations review](OPERATIONS_REVIEW.md) uses the same preserve-and-verify approach for fictional invoices, documents and onboarding records. It compares prewritten recommendations against explicit rules and leaves all human decisions pending.

## Limits

AI tools contributed to generated code, synthetic data and documentation. The runnable scripts and tests do not demonstrate paid CRM administration, independent professional software engineering or live HubSpot deployment.

The comparison matches by normalized email only. It retains every original row, including potential duplicates. Since the fictional dataset contains deliberately planted errors, the results do not measure a real company's data-quality rate.

See the [business case](../CRM_CASE_STUDY.md), [operations-manager summary](../docs/OPERATIONS_BRIEF.md), [five fictional exceptions](../docs/REVIEW_DECISIONS.md) and [Python/SQLite count bridge](../docs/COUNT_RECONCILIATION.md).
