"""
Live drug-safety cross-check against the public OpenFDA drug label API.

This is the POC's grounding step: instead of trusting the LLM's word, every
extracted drug name is verified against an authoritative external source. No API
key is required. All calls are defensive — any failure degrades gracefully to
"not found" rather than raising.
"""

import requests

OPENFDA_BASE = "https://api.fda.gov/drug/label.json"


def check_drug_safety(drug_name: str) -> dict:
    """
    Query OpenFDA for a drug's label warnings.

    Returns dict: {found, warnings (list[str]), boxed_warning (str|None), error?}
    """
    try:
        params = {
            "search": f'openfda.brand_name:"{drug_name}" '
                      f'OR openfda.generic_name:"{drug_name}"',
            "limit": 1,
        }
        response = requests.get(OPENFDA_BASE, params=params, timeout=8)
        if response.status_code != 200:
            return {"found": False, "warnings": [], "boxed_warning": None}

        results = response.json().get("results", [])
        if not results:
            return {"found": False, "warnings": [], "boxed_warning": None}

        result = results[0]
        warnings = result.get("warnings", []) or []
        boxed_list = result.get("boxed_warning", []) or []
        boxed_warning = boxed_list[0] if boxed_list else None

        return {
            "found": True,
            "warnings": warnings[:2],
            "boxed_warning": boxed_warning,
        }
    except Exception as exc:  # noqa: BLE001 — never break the demo on a network blip
        return {"found": False, "warnings": [], "boxed_warning": None, "error": str(exc)}


def check_all_medications(medications: list) -> list:
    """Run an OpenFDA safety check on every extracted medication."""
    results = []
    for med in medications:
        drug_name = (med.get("drug_name") or "").strip()
        if not drug_name:
            continue
        results.append(
            {
                "drug_name": drug_name,
                "dosage": med.get("dosage"),
                "frequency": med.get("frequency"),
                "route": med.get("route"),
                "duration": med.get("duration"),
                "safety": check_drug_safety(drug_name),
            }
        )
    return results
