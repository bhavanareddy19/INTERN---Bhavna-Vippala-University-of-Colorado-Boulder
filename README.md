# INTERN – Bhavana Reddy Vippala – University of Colorado Boulder

**Cotiviti Intern Assessment Submission**
**Topic 1: Clinical Natural Language Technology for Health Care**

---

## Deliverables

| # | Deliverable | File |
|---|---|---|
| 1 | Written Report (Word) | [`deliverables/MedPulse_Report_cotiviti.docx`](deliverables/MedPulse_Report_cotiviti.docx) |
| 2 | Written Report (PDF) | [`deliverables/MedPulse_Report_Cotiviti.pdf`](deliverables/MedPulse_Report_Cotiviti.pdf) |
| 3 | Slide Presentation | [`deliverables/Clinical-NLP-for-Healthcare-Payment-Integrity.pptx`](deliverables/Clinical-NLP-for-Healthcare-Payment-Integrity.pptx) |
| 4 | POC Demo Code | [`medpulse-lite/`](medpulse-lite/) |
| 5 | Video Recording | [Video Demo.mp4](https://github.com/bhavanareddy19/INTERN---Bhavna-Vippala-University-of-Colorado-Boulder/blob/main/deliverables/Video%20Demo.mp4) |

---

## POC Demo — MedPulse

MedPulse is a multi-agent clinical document intelligence system that reads unstructured patient charts, extracts structured clinical data using AI, cross-checks every medication against the FDA drug safety database, and validates that each prescription has a supporting diagnosis — surfacing actionable audit findings in seconds.

### Tech Stack

| Layer | Technology |
|---|---|
| UI | Streamlit |
| LLM | LLaMA 3.3 70B via Groq (free API) |
| Drug Safety | OpenFDA REST API (no key needed) |
| PDF Parsing | PyMuPDF |

### How to Run

```bash
cd medpulse-lite
pip install -r requirements.txt

# Copy the example env file and add your free Groq API key
# Get a key at: https://console.groq.com
cp .env.example .env
# Edit .env and paste your GROQ_API_KEY

streamlit run app.py
```

> **No API key?** The app runs in DEMO mode automatically using cached results — all features still work end-to-end.

### What It Does

1. **Patient Identity Agent** — extracts name, DOB, insurance ID, attending physician, dates
2. **Diagnosis Agent** — extracts conditions, symptoms, and ICD-10 billing codes
3. **Medications Agent** — extracts every drug with dose, frequency, route, and duration
4. **OpenFDA Cross-Check** — queries the FDA live drug label database for boxed warnings
5. **Claim Validator** — cross-references each medication against diagnoses to flag unjustified prescriptions
6. **AI Chatbot** — answers plain-English auditor questions about the chart

### Test Scenarios (built in)

| Scenario | What it demonstrates |
|---|---|
| STEMI + Diabetes | Clean happy path — baseline audit |
| Incomplete ER chart | Low-confidence flags across missing fields |
| Polypharmacy (8 drugs) | Multiple boxed warnings + 2 claim mismatches |
| Psychiatry — Clozapine | REMS drug warning + specialist case |

---

## Repository Structure

```
├── deliverables/
│   ├── MedPulse_Report_cotiviti.docx
│   ├── MedPulse_Report_Cotiviti.pdf
│   └── Clinical-NLP-for-Healthcare-Payment-Integrity.pptx
│
└── medpulse-lite/
    ├── app.py
    ├── agents/
    ├── utils/
    ├── prompts/
    ├── sample_data/
    ├── requirements.txt
    └── .env.example
```

---

*Submitted by Bhavana Reddy Vippala · University of Colorado Boulder*

