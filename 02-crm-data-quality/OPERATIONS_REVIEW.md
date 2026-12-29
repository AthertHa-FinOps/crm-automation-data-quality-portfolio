# Document and financial operations review

This exercise extends the CRM record checks to eight fictional cases. It compares supplied source fields with an observed record, identifies discrepancies and checks a prewritten recommendation against the rules. The original evidence stays unchanged. Every case requires a human decision, including cases with no detected issue.

## Try the review

From the repository root, with Python 3.10 or later:

```sh
python 02-crm-data-quality/operations_review.py
python -m unittest discover -s 02-crm-data-quality/tests -v
```

The first command prints a JSON review queue. Each result includes the original case, source and record references, flags, proposed disposition, recommendation comparison and pending decision status. The second command runs the existing record-quality tests and the added acceptance tests. No API, credentials or external package is required.

## Acceptance scenarios

| Case | Expected control result | Reviewer task |
|---|---|---|
| INV-01 | No flag | Confirm the invoice evidence before approving |
| INV-02 | Amount conflict | Compare the expected CAD 150.00 with the observed CAD 175.00; challenge the supplied clear recommendation |
| INV-03 / INV-04 | Potential duplicate invoices | Retain both; verify invoice history and whether the records refer to one liability |
| DOC-01 | Version conflict | Determine which document version is authorized |
| DOC-02 | Signature conflict | Request evidence of the required signature |
| ONB-01 | Missing identity evidence reference and conflicting funds-explanation status | Hold the file until the missing evidence is resolved |
| ONB-02 | No flag, but supplied recommendation says hold | Check whether there is evidence outside these limited rules before changing the disposition |

Amounts are integer cents. Potential duplicate invoices use the vendor and invoice identifiers, not amounts alone. The onboarding checks compare recorded evidence fields; they do not authenticate identities, investigate funds or perform regulatory screening.

## Review and acceptance

The rule proposal is either `HOLD_FOR_REVIEW` or `PRELIMINARY_CLEAR`. A simulated recommendation can agree with the rules or require further review. Agreement does not establish accuracy. A reviewer must check the evidence, record a reason and follow the applicable authorization procedure. The sample does not record a completed review or apply an actual correction or payment.

The [fictional cases](data/operations_cases.json), [Python rules](operations_review.py) and [acceptance tests](tests/test_operations_review.py) are available for inspection. These tests cover both false-clear and unnecessary-hold suggestions, data preservation, invoice amount types, missing evidence, duplicate identifiers and the expected case outcomes.

AI assisted with the code, fictional cases and documentation. The recommendations are deliberately supplied examples, not live model output. The exercise does not establish paid accounts-payable, bank KYC or software QA employment. The existing [CRM review console](../04-local-demo/README.md) demonstrates separate local review history for the contact-data exercise.
