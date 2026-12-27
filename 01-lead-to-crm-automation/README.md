# n8n lead-intake workflow: local test candidate

The 23-node n8n export has automated structure and JavaScript checks. Local validation test T03 passed on November 3, 2026. No n8n-to-HubSpot execution has been verified.

The workflow is designed to receive a lead, validate its contact details, then look up the corresponding HubSpot contact before creating or updating a record. All sample requests use fictional information.

## Workflow design

1. Accept a POST request at `lead-intake` and normalize the supplied email, phone and name.
2. Return HTTP 422 for a missing or invalid email, or an invalid nonblank phone.
3. Search HubSpot by normalized email. Reject missing, malformed or ambiguous search responses because they cannot establish a unique match.
4. Create a contact when the search returns none, or update a single matched contact. Require a returned contact ID before reporting success.
5. Return HTTP 200 for the intended success response. Return HTTP 502 for failed API calls or invalid CRM responses.
6. Record minimal execution metadata. The audit objects are temporary and the notification node is a placeholder.

The search node has limited retries. Create/update retries are disabled to avoid repeating a write after an uncertain API response. Idempotency is still unverified: simultaneous submissions and uncertain network outcomes need further testing.

## Files and tests

| File | What it contains |
|---|---|
| [workflow.json](workflow.json) | Importable n8n export with 23 nodes and error branches |
| [sample-leads.csv](sample-leads.csv) | Eleven fictional requests with expected outcomes |
| [send_leads.py](send_leads.py) | Request sender restricted to loopback n8n test webhooks |
| [test-results.md](test-results.md) | T03 local runtime result; ten scenarios remain unverified in that runtime |
| [tests/workflow_contract.test.mjs](tests/workflow_contract.test.mjs) | Node-based isolated checks of code and export response paths |
| [tests/test_workflow_export.py](tests/test_workflow_export.py) | Structural connection, credential and response-path checks |
| [tests/test_webhook_safety.py](tests/test_webhook_safety.py) | Local-only sender URL validation |
| [WORKFLOW_AUDIT.md](WORKFLOW_AUDIT.md) | Risks, verified static behaviour and outstanding integration checks |

## Offline workflow tests

Run `node --test 01-lead-to-crm-automation/tests/*.test.mjs` from the repository root. The [offline harness](offline_workflow.mjs) executes expressions and routes from the actual export using an in-memory CRM. The [observed results](evidence/OFFLINE-SCENARIOS.md) cover ten scenarios, including a duplicate risk during concurrent search-then-create operations. These tests do not run n8n or contact HubSpot.

The workflow requires numeric-form string IDs before accepting CRM responses. This rejects missing, malformed and unsafe path values in the mock tests; live API and n8n compatibility remain to be checked.

## Running a local test

Import `workflow.json` into a local n8n instance. For CRM calls, use an isolated HubSpot test account with appropriately scoped credentials. Do not put tokens in the repository or test against real customer records. Start a webhook test listener in n8n, then send a fictional case:

```bash
python 01-lead-to-crm-automation/send_leads.py http://localhost:5678/webhook-test/lead-intake T03
```

Capture the actual HTTP status, response body and n8n execution outcome. If the case uses HubSpot, capture the test contact too, before marking the case as passed. [T03 evidence](evidence/T03-2026-11-03.md) records a local execution that did not use HubSpot. See [test-results.md](test-results.md) and the [completion checklist](../docs/COMPLETION_CHECKLIST.md).

## Security and scope

The export contains credential placeholders. Its webhook has no configured authentication, so restrict it to local, fictional tests. An internet-facing endpoint needs authentication, consent controls and further security review. Agent notification and persistent business logging are not implemented.

The [CRM reconciliation](../02-crm-data-quality/README.md) is reproducible from the supplied files. The n8n missing-email rejection has one verified local runtime result. CRM contact creation, update and failure handling still require an actual HubSpot integration test.
