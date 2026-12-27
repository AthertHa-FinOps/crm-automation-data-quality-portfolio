# CRM record-quality summary for an operations manager

The two fictional CSV extracts contain deliberate errors. The results describe a read-only review of those records; they do not measure a business defect rate or represent CRM cleanup.

## Control results

| Measure | Observed |
|---|---:|
| Source lead rows | 700 |
| CRM export rows / review output rows | 733 / 733 |
| Distinct CRM IDs | 733 |
| CRM rows with at least one flag | 311 (42.4% of deliberately defect-heavy sample) |
| Total issue-flag occurrences | 399 |
| Shared normalized-email groups | 40, with two CRM rows each (80 rows) |
| CRM rows with one source-email match | 687 |
| Valid-looking unmatched CRM email rows | 15 |
| CRM rows with blank / malformed email | 18 / 13 |
| Source leads without a corresponding CRM email key | 52 (not necessarily absent contacts) |

The 311 flagged rows include formatting differences. Some have multiple flags, which explains the 399 total issue occurrences.

### Flag breakdown (overlapping rows)

| Category | Rows |
|---|---:|
| Email formatting | 100 |
| Potential duplicate (shared email) | 80 |
| Phone formatting | 70 |
| Province formatting | 46 |
| Missing lead source | 32 |
| Missing email | 18 |
| Email not in source | 15 |
| Invalid email | 13 |
| Phone conflict against unique email-match source | 13 |
| Surname conflict against unique email-match source | 12 |
| **Total occurrences** | **399** |

## Why the two extracts have different sizes

The seeded generator starts with 700 source leads. It omits 40 before building the CRM-style file, copies 40 existing CRM rows, then adds 18 CRM-only rows with blank email and 15 CRM-only rows with other email addresses:

700 − 40 + 40 + 18 + 15 = 733

Forty repeated-email groups have exactly two rows in the CRM file. The email/source-match count is 687 uniquely matched + 15 unmatched valid-looking + 31 unverifiable (18 blank + 13 malformed) = 733.

SQL Q9 counts 28 nonblank emails without a literal match, including 13 malformed strings. Python classifies 15 valid-looking unmatched contacts as `NO_EMAIL_MATCH` and 13 malformed addresses as `UNVERIFIABLE_EMAIL`. Establish contact identity separately and obtain approval before deleting a record. [Detailed count explanation](COUNT_RECONCILIATION.md).

## Suggested review order

1. Investigate blank or malformed emails, mismatched phone/surname values and records with no verifiable source. Keep the originals unchanged.
2. Before merging a shared-email group, ask an authorized record owner to check identity, independent inquiries and contact history.
3. Handle presentation changes separately from identity changes. Agree on formatting rules and approvals before applying email, phone or province suggestions.
4. Assign each exception an owner. Record the evidence and any approved correction, then re-check with a fresh extract.

The five selected examples in [the exception table](REVIEW_DECISIONS.md) are AI-assisted proposals awaiting sign-off. The [personal review log](MANUAL_REVIEW.md) is blank. No native CRM actions, accepted corrections or approved business metrics are claimed.

[Source CSV](../02-crm-data-quality/data/source_leads.csv) · [CRM CSV](../02-crm-data-quality/data/crm_export.csv) · [Review CSV](../02-crm-data-quality/outputs/crm_review.csv) · [Control report](../02-crm-data-quality/outputs/control_report.md) · [Code](../02-crm-data-quality/run_analysis.py)
