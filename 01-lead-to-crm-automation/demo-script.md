# 90-second n8n demo outline

Record after the relevant tests have passed. The HubSpot portions remain planned until a real test account is available.

| Time | What to show |
|---|---|
| 0:00 to 0:10 | Open the workflow canvas. Describe how form-based intake and manual CRM entry can produce duplicate contacts. |
| 0:10 to 0:30 | Send T01. Show the n8n execution and then the new HubSpot contact. |
| 0:30 to 0:50 | Send T02, with the same person's phone in a different format. Confirm one contact remains and inspect the new value in HubSpot. |
| 0:50 to 1:05 | Send T03 without an email. Show the HTTP 422 response and the rejected audit entry. |
| 1:05 to 1:20 | Use an invalid token (T10). Show the error branch and inspect the execution. Do not blindly retry uncertain writes. |
| 1:20 to 1:30 | Explain the components and their implementation status, then name one limitation that remains. |
