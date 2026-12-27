# Two-minute portfolio walkthrough

Use this outline to prepare a demonstration. A recording and an independent owner review have yet to be completed.

| Time | Show and explain |
|---|---|
| 0:00 to 0:20 | Open the [operations summary](OPERATIONS_BRIEF.md). The fictional source has 700 leads and the CRM-style export has 733 rows. Explain the generator's 40 omissions, 40 copies, 18 blank-email additions and 15 other additions. |
| 0:20 to 0:55 | Find C00007 in the [review CSV](../02-crm-data-quality/outputs/crm_review.csv) and follow `matched_source_id` to L0640 in the source extract. The CRM says Patei; the source says Patel. Explain how the record's authority and date affect whether a correction is justified. |
| 0:55 to 1:20 | Compare C00004 and C00522, which share a normalized email. Both are kept until someone can establish whether the records refer to the same person. |
| 1:20 to 1:40 | Open the [count bridge](COUNT_RECONCILIATION.md). Python has 15 valid-looking unmatched emails; SQL also includes 13 malformed addresses and reports 28. |
| 1:40 to 2:00 | Open the [test workflow](../.github/workflows/data-quality-tests.yml). Describe the record-quality checks and isolated n8n export tests. The local n8n missing-email test (T03) returned HTTP 422 on November 3, 2026; see the [record](../01-lead-to-crm-automation/evidence/T03-2026-11-03.md). No HubSpot end-to-end run is recorded. |

## Questions to prepare

- If the source row is old and the CRM phone number is newer, what evidence controls the decision?
- If a family uses one email address, when is a merge unsafe?
- Why are the 311 flagged rows not the sum of issue categories?
- Which tests exercise the actual workflow, and which only inspect its source?
- What should an operator do if a contact write may have succeeded but the API response is lost?

Use the blank [manual-review log](MANUAL_REVIEW.md) only for decisions personally completed. See the [completion checklist](COMPLETION_CHECKLIST.md) for the outstanding integration tests.
