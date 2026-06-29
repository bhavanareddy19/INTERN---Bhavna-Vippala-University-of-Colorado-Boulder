"""
Cached extraction results for DEMO mode.

These mirror what the live Claude agents return for the bundled synthetic
chart (sample_data/synthetic_chart.txt). They exist so the POC runs end-to-end
with zero external dependencies — if no API key is set, or the live API call
fails mid-demo, MedPulse falls back to these so the video recording never breaks.

No real patient data is used anywhere in this project.
"""

MOCK_PATIENT_IDENTITY = {
    "full_name": {"value": "Jane Doe", "confidence": "high"},
    "date_of_birth": {"value": "03/14/1978", "confidence": "high"},
    "gender": {"value": "Female", "confidence": "high"},
    "insurance_member_id": {"value": "BCB-447821", "confidence": "high"},
    "attending_physician": {"value": "Dr. Michael Torres", "confidence": "high"},
    "admission_date": {"value": "06/15/2026", "confidence": "high"},
    "discharge_date": {"value": "06/18/2026", "confidence": "high"},
    "department": {"value": "Internal Medicine", "confidence": "high"},
}

MOCK_DIAGNOSIS = {
    "chief_complaint": {
        "value": "Severe chest pain radiating to left arm, shortness of breath, "
                 "and dizziness for ~2 hours prior to admission.",
        "confidence": "high",
    },
    "clinical_symptoms": {
        "value": [
            "Chest pain (8/10 severity)",
            "Shortness of breath",
            "Diaphoresis",
            "Nausea",
        ],
        "confidence": "high",
    },
    "diagnoses": {
        "value": [
            {
                "condition": "Acute ST-Elevation Myocardial Infarction (STEMI)",
                "icd10_code": "I21.3",
                "severity": "severe",
            },
            {
                "condition": "Type 2 Diabetes Mellitus",
                "icd10_code": "E11.9",
                "severity": "moderate",
            },
            {
                "condition": "Essential Hypertension",
                "icd10_code": "I10",
                "severity": "moderate",
            },
        ],
        "confidence": "high",
    },
}

MOCK_MEDICATIONS = {
    "medications": {
        "value": [
            {"drug_name": "Aspirin", "dosage": "325mg", "frequency": "once daily",
             "route": "oral", "duration": "30 days"},
            {"drug_name": "Metformin", "dosage": "500mg", "frequency": "twice daily",
             "route": "oral", "duration": "90 days"},
            {"drug_name": "Lisinopril", "dosage": "10mg", "frequency": "once daily",
             "route": "oral", "duration": "indefinite"},
            {"drug_name": "Warfarin", "dosage": "5mg", "frequency": "once daily",
             "route": "oral", "duration": "6 months"},
        ],
        "confidence": "high",
    }
}

MOCK_RESULTS = {
    "patient_identity": MOCK_PATIENT_IDENTITY,
    "diagnosis": MOCK_DIAGNOSIS,
    "medications": MOCK_MEDICATIONS,
}
