# CRM record reconciliation: business case study

This self-directed exercise uses fictional source and CRM data. Anyone can rerun the reconciliation. A separate n8n missing-email test passed locally; HubSpot execution remains unverified.

## Business question

A source extract contains 700 leads and a CRM export contains 733 rows. Before editing the CRM, an operations team needs to determine which records it can match, investigate conflicting information and establish whether apparent duplicates contain legitimate contact history.

## Results

| Review control | Result |
|---|---:|
| Source lead rows | 700 |
| CRM rows read and retained | 733 / 733 |
| CRM rows flagged with one or more issues | 311 |
| Potential duplicate-email groups | 40 (80 rows) |
| Valid-looking CRM emails with no source match | 15 |
| Malformed nonblank CRM emails | 13 |
| CRM rows lacking email | 18 |

The 311 flagged rows are distinct records. Some have more than one flag. The SQL report counts 28 unmatched nonblank emails: 15 valid-looking strings and 13 malformed strings. The [count bridge](docs/COUNT_RECONCILIATION.md) explains which records each check includes.

For the 687 CRM rows with exactly one normalized-email match, the output includes the source-row trace ID. Use it to find the matching lead; confirm identity and the currency of the information separately. There are also 52 source rows without a matching CRM email key. Invalid or changed CRM emails can break a match, so these are not necessarily 52 missing contacts.

## Examples and proposed follow-up

| CRM record | Evidence in fictional files | Proposed next step |
|---|---|---|
| C00004 | Shares normalized email with C00522 | Keep both; inspect intake history before deciding whether they are duplicates |
| C00007 | Surname Patei versus source Patel (L0640) | Verify authoritative documentation before any CRM edit |
| C00016 | Phone ending 0598 versus source ending 3858 (L0315) | Investigate which contact detail is current |
| C00012 | Email is blank, so source match is unverifiable | Request source identifier or corrected contact data |
| C00006 | Valid-looking email has no match in supplied source extract | Check whether the extract omits another intake channel |

The actions are proposals awaiting owner review and approval. The [record-level evidence table](docs/REVIEW_DECISIONS.md) lists the source records and supporting details.

## Deliverables

The [review CSV](02-crm-data-quality/outputs/crm_review.csv) preserves the original CRM columns and adds suggested normalized values, the unique-match source ID where available and review flags. The [control report](02-crm-data-quality/outputs/control_report.md) shows the issue counts and explains their differences. Reproduce the results using the [Python and SQLite checks](02-crm-data-quality/README.md) or GitHub Actions. The SQL checks use the same fictional extracts and do not constitute an external audit.

## Review console

The [local dashboard](04-local-demo/README.md) runs the same review rules and displays the source and CRM fields side by side. A reviewer can filter flagged records, follow duplicate-candidate links and record a proposed disposition in a separate SQLite history. The review workflow leaves both original extracts unchanged.

The [offline lead-intake tests](01-lead-to-crm-automation/evidence/OFFLINE-SCENARIOS.md) demonstrate how the n8n export handles contact creation, updates and exceptions with a simulated CRM. Live integration remains unverified.

## Connection to my work

At HOOPP (June 2005 to June 2008), I worked as a contract Project Associate / Analyst in QRM on successive pension-system defect-remediation projects related to a migration. I checked affected accounts, recalculated pension figures, compared records with pension payments and took part in peer review. In later real estate transaction work, I checked agreements, amendments and supporting documents against each other before deadlines.

The case study applies that approach to record comparison and exception handling in a fictional CRM. It is not paid CRM administration. The [manager brief](docs/OPERATIONS_BRIEF.md) summarizes the controls and suggested review order; the [data standards and SOP](docs/DATA_STANDARDS.md) explain who should approve a correction. The [walkthrough outline](docs/INTERVIEW_WALKTHROUGH.md) follows the source record, its CRM counterpart and the resulting flag. No contact cleanup has been carried out.
