# Power Automate lead-intake design

Design reference and planned test cases. No executable flow has been built or tested.

This is a proposed Power Automate version of the n8n lead-intake workflow. It would use Microsoft Forms for intake, Excel Online or SharePoint for the contact list, and email for notifications.

| Processing step | Proposed Power Automate component |
|---|---|
| Lead received | Microsoft Forms trigger |
| Normalize and validate | Condition and expression actions |
| Search existing contact | Excel table or SharePoint List query |
| Add or update | Conditional create/update actions |
| Notify/flag exception | Email action and error-handling scope |
| Check outcomes | Power Automate run history and output records |

## Tests to perform if built

| Scenario | Required evidence |
|---|---|
| New contact | New record shown in actual test table |
| Same email again | Existing record updated, no duplicate |
| Missing email | Held or rejected; no invalid record created |
| Uppercase email | Normalization verified against stored record |
| API/connector failure | Error path confirmed in run history |

Before a real test, check connector availability and licensing, permissions, duplicate race conditions and handling of private customer data. The design does not establish paid Power Automate implementation experience or a working cloud flow.
