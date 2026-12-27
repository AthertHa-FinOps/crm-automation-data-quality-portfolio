# Offline lead-intake test results

Run from the repository root:

```sh
node --test 01-lead-to-crm-automation/tests/offline_workflow.test.mjs
node --test 01-lead-to-crm-automation/tests/*.test.mjs
python -m unittest discover -s 01-lead-to-crm-automation/tests -v
```

The offline harness executes the exported workflow's JavaScript, expressions, and graph branches against an in-memory CRM. It does not make external requests or start n8n.

## Observed results

The tests ran on Node.js 24.24.0 and Python 3.12.16. All ten offline scenarios passed:

| Scenario | Observed result |
|---|---|
| New valid lead | 200; contact created with normalized fields; audit omits email |
| Same normalized email | 200; same contact ID updated; no extra contact |
| Invalid lead | 422 for missing email, malformed email and invalid phone; no CRM request |
| Two existing matches | 502; search only, no write |
| Malformed search response | 502; no write, including numeric, padded and unsafe path IDs |
| Persistent search failure | Three modeled attempts; 502 |
| Transient search failure | Subsequent modeled attempt succeeds; contact created |
| Create/update failure | One write attempt; 502 |
| Malformed write response | 502; absent, numeric, blank, padded or unsafe path ID rejected |
| Concurrent submissions | Two modeled creates; next search is ambiguous and returns 502 |

All six earlier JavaScript contract tests also passed (16 JavaScript tests in total), along with ten Python structural and test-client checks.

The contact-ID guards now require digit-only strings in search and write results. This limits the candidate export to numeric-form contact IDs and rejects unsafe characters before the update URL is constructed.

## Limits

The mock permits both simultaneous writes, exposing the search-then-create race in the modeled logic. Actual HubSpot duplicate handling, credential behavior, retry timing, webhook response serialization, and n8n runtime compatibility were not tested. Retry attempts are modeled without a real network delay. The only separately recorded live n8n runtime test remains the missing-email rejection documented in [T03](T03-2026-11-03.md).
