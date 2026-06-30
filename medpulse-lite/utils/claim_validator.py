"""
Claim validation: cross-check Agent 3 medications against Agent 2 diagnoses.

For each extracted drug we check whether a clinically matching diagnosis exists
in the chart.  A drug with no supporting diagnosis is a payment-integrity flag —
either the condition was not documented (coding error) or the prescription was
not clinically justified (potential fraud / waste).

This is intentionally rule-based, not LLM-based, to keep it fast, transparent,
and explainable to an auditor.
"""

# Drug name (lowercase fragment) → list of terms that must appear in the
# combined diagnosis text for the claim to be considered supported.
# Keywords match against condition names AND ICD-10 codes extracted by Agent 2.
DRUG_INDICATION_MAP: dict[str, list[str]] = {
    "warfarin":       ["atrial fibrillation", "afib", "i48", "dvt", "thrombosis",
                       "embolism", "i26", "stroke", "valve"],
    "aspirin":        ["myocardial infarction", "i21", "stemi", "heart attack",
                       "atrial fibrillation", "i48", "stroke", "pain", "fever",
                       "coronary"],
    "metformin":      ["diabetes", "e11", "e10", "diabetic", "hyperglycemia"],
    "lisinopril":     ["hypertension", "i10", "heart failure", "i50",
                       "myocardial infarction", "i21", "coronary"],
    "amiodarone":     ["atrial fibrillation", "i48", "afib", "arrhythmia",
                       "ventricular", "i47", "i49", "flutter"],
    "furosemide":     ["heart failure", "i50", "edema", "hypertension", "i10",
                       "renal failure", "n18", "fluid overload"],
    "sertraline":     ["depression", "f33", "f32", "anxiety", "f41",
                       "ptsd", "f43", "ocd", "f42", "major depressive"],
    "levothyroxine":  ["hypothyroidism", "e03", "thyroid"],
    "oxycodone":      ["pain", "m54", "m48", "fracture", "cancer", "malignant",
                       "palliative", "neuropathy", "stenosis", "chronic pain"],
    "clozapine":      ["schizophrenia", "f20", "psychosis", "schizoaffective",
                       "treatment-resistant"],
    "haloperidol":    ["schizophrenia", "f20", "psychosis", "delirium",
                       "f05", "mania", "agitation"],
    "lorazepam":      ["anxiety", "f41", "seizure", "g40", "agitation",
                       "alcohol withdrawal", "psychosis", "insomnia"],
    "benztropine":    ["parkinson", "g20", "eps", "extrapyramidal",
                       "antipsychotic", "dystonia", "tardive"],
    "naloxone":       ["opioid", "overdose", "t40", "poisoning", "substance"],
    "metoprolol":     ["hypertension", "i10", "heart failure", "i50",
                       "myocardial infarction", "i21", "atrial fibrillation", "i48"],
    "atorvastatin":   ["hyperlipidemia", "e78", "cholesterol", "coronary",
                       "myocardial infarction", "i21", "atherosclerosis"],
    "omeprazole":     ["gerd", "k21", "ulcer", "k25", "gastritis", "k29",
                       "heartburn", "reflux"],
    "amlodipine":     ["hypertension", "i10", "angina", "i20", "coronary"],
}

# Drugs where a diagnosis mismatch is expected / acceptable — skip these.
_ALWAYS_SKIP = {"multivitamin", "vitamin", "saline", "normal saline", "oxygen"}


def _build_diagnosis_text(diagnosis_result: dict) -> str:
    """Flatten all Agent 2 output into one searchable lowercase string."""
    parts = []
    chief = diagnosis_result.get("chief_complaint", {})
    if isinstance(chief, dict):
        parts.append(chief.get("value", "") or "")

    symptoms = diagnosis_result.get("clinical_symptoms", {})
    if isinstance(symptoms, dict):
        parts.extend(symptoms.get("value", []) or [])

    for d in (diagnosis_result.get("diagnoses", {}).get("value", []) or []):
        parts.append(d.get("condition", "") or "")
        parts.append(d.get("icd10_code", "") or "")

    return " ".join(parts).lower()


def _match_drug_key(drug_name: str) -> str | None:
    """Find the DRUG_INDICATION_MAP key that best matches a drug name."""
    if not drug_name:
        return None
    drug_lower = drug_name.lower().strip()
    for skip in _ALWAYS_SKIP:
        if skip in drug_lower:
            return None
    for key in DRUG_INDICATION_MAP:
        if key in drug_lower or drug_lower.startswith(key):
            return key
    return None


def validate_claims(diagnosis_result: dict, medications_result: dict) -> dict:
    """
    Cross-check medications against diagnoses.

    Returns
    -------
    {
        "mismatches": [{"drug": str, "reason": str, "expected_diagnoses": list}],
        "validated":  [str],   # drug names that matched a diagnosis
        "unknown":    [str],   # drugs not in our map (we can't judge these)
    }
    """
    diag_text = _build_diagnosis_text(diagnosis_result)
    meds = medications_result.get("medications", {}).get("value", []) or []

    mismatches = []
    validated  = []
    unknown    = []

    for med in meds:
        drug_name = (med.get("drug_name") or "").strip()
        if not drug_name:
            continue

        key = _match_drug_key(drug_name)

        if key is None:
            # Supplement, unknown, or not in our map — skip silently
            unknown.append(drug_name)
            continue

        keywords = DRUG_INDICATION_MAP[key]
        matched  = any(kw in diag_text for kw in keywords)

        if matched:
            validated.append(drug_name)
        else:
            # Friendly labels for the first 3 expected diagnoses
            expected = [kw.title() for kw in keywords if not kw.startswith(("i", "e", "f", "g", "m", "n", "t", "k")) or len(kw) > 4][:3]
            mismatches.append({
                "drug": drug_name,
                "reason": "No matching diagnosis found in chart",
                "expected_diagnoses": expected or keywords[:3],
            })

    return {"mismatches": mismatches, "validated": validated, "unknown": unknown}
