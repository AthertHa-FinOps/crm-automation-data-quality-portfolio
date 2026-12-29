"""Read-only review of fictional document, invoice and onboarding exceptions.

No model calls, customer data, payment instructions or automatic approval.
"""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path

from run_analysis import validate_record_ids

FIXTURE = Path(__file__).resolve().parent / "data" / "operations_cases.json"
FIELDS = {
    "invoice": {"vendor_id": str, "invoice_id": str, "currency": str,
                "amount_cents": int, "receipt_ref": str},
    "document": {"record_id": str, "version": str, "signature_present": bool},
    "onboarding": {"customer_id": str, "identity_evidence_ref": str,
                   "funds_explanation_recorded": bool},
}
SUGGESTIONS = {"PRELIMINARY_CLEAR", "HOLD_FOR_REVIEW"}


def present(value, expected_type):
    if type(value) is not expected_type:
        return False
    if expected_type is str:
        return bool(value.strip())
    if expected_type is int:
        return value >= 0
    return True


def invoice_key(case):
    observed = case["observed"]
    vendor, invoice = observed.get("vendor_id"), observed.get("invoice_id")
    if present(vendor, str) and present(invoice, str):
        return vendor.strip().upper(), invoice.strip().upper()
    return None


def review_cases(cases):
    """Retain every case, compare explicit evidence and challenge supplied suggestions."""
    if not isinstance(cases, list) or not all(isinstance(c, dict) for c in cases):
        raise ValueError("Expected a list of case objects")
    for case in cases:
        if not isinstance(case.get("case_id"), str):
            raise ValueError("Invalid case_id")
    validate_record_ids(cases, "case_id")
    for case in cases:
        kind = case.get("kind")
        if kind not in FIELDS:
            raise ValueError("Unknown case kind")
        if not all(present(case.get(k), str) for k in ("source_ref", "record_ref")):
            raise ValueError("Missing evidence reference")
        expected, observed = case.get("expected"), case.get("observed")
        if not isinstance(expected, dict) or not isinstance(observed, dict):
            raise ValueError("Expected evidence objects")
        if set(expected) != set(FIELDS[kind]) or set(observed) - set(FIELDS[kind]):
            raise ValueError("Unexpected evidence fields")
        if any(not present(expected[k], t) for k, t in FIELDS[kind].items()):
            raise ValueError("Invalid expected evidence")
        if case.get("simulated_suggestion") not in SUGGESTIONS:
            raise ValueError("Invalid simulated suggestion")

    counts = Counter(key for c in cases if c["kind"] == "invoice"
                     if (key := invoice_key(c)) is not None)
    results = []
    for case in cases:
        flags = []
        for field, expected_type in FIELDS[case["kind"]].items():
            value = case["observed"].get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                flags.append("MISSING_" + field.upper())
            elif not present(value, expected_type):
                flags.append("INVALID_" + field.upper())
            elif value != case["expected"][field]:
                flags.append("CONFLICT_" + field.upper())
        if case["kind"] == "invoice" and counts[invoice_key(case)] > 1:
            flags.append("POTENTIAL_DUPLICATE_INVOICE")
        proposal = "HOLD_FOR_REVIEW" if flags else "PRELIMINARY_CLEAR"
        results.append({
            "case": deepcopy(case),
            "flags": flags,
            "rule_proposal": proposal,
            "suggestion_check": ("CONSISTENT_WITH_RULES"
                                 if proposal == case["simulated_suggestion"]
                                 else "REVIEW_DISAGREEMENT"),
            "human_decision": "PENDING",
        })
    return results


def main():
    cases = json.loads(FIXTURE.read_text(encoding="utf-8"))
    print(json.dumps(review_cases(cases), indent=2))


if __name__ == "__main__":
    main()
