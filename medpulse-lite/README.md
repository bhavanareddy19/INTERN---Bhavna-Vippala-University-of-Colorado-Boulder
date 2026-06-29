# 🩺 MedPulse — Multi-Agent Clinical Document Intelligence

**Cotiviti Intern Assessment · Hackathon Proof of Concept**
*Topic 1 — Clinical Natural Language Technology for Health Care*

MedPulse turns an unstructured patient chart into **structured, auditable data
in seconds**. Three specialized Claude agents extract patient identity,
diagnoses (with ICD-10 codes), and medications; every drug is then
**cross-checked live against the U.S. FDA's OpenFDA database**; and an
**Auditor Summary** tells a human reviewer exactly which fields to trust and
which to verify.

A medical coder spends 30–45 minutes reading a chart like this. MedPulse does
the first pass in seconds and shows its confidence.

---

## ✨ What makes this POC stand out

| Feature | Why it matters |
|---|---|
| **Multi-agent extraction** | 3 focused agents beat one do-everything prompt — each returns clean, typed JSON. |
| **Live OpenFDA grounding** | The LLM's drug list is verified against an authoritative external source — directly addresses LLM *hallucination risk*. |
| **Confidence flags (🟢🟡🔴)** | Every field is scored so auditors focus only where the model is unsure — human-in-the-loop by design. |
| **Hybrid LIVE/DEMO mode** | Runs real Claude with a key, **falls back to cached results if the API is unavailable** — the demo can never break on camera. |
| **No PHI** | Built entirely on synthetic data. |

---

## 🚀 Quickstart

```bash
cd medpulse-lite
pip install -r requirements.txt

# Optional — enables LIVE Claude extraction:
cp .env.example .env        # then paste your ANTHROPIC_API_KEY

streamlit run app.py
```

Then in the app: click **📄 Load sample chart** (or upload
`sample_data/synthetic_chart.pdf`) → **🚀 Run MedPulse Analysis**.

### Run modes
- **LIVE** — `ANTHROPIC_API_KEY` is set → real Claude extraction. The sidebar shows the model in use.
- **DEMO** — no key, or a live call fails → cached results from `utils/mock_data.py`. The pipeline still completes end-to-end.

> Note: DEMO mode returns the cached output for the bundled synthetic chart, so
> for live extraction of *new* charts, set an API key.

---

## 🏗️ Architecture

```
Chart (PDF / pasted text)
        │
        ├─► Agent 1 · Patient Identity   ─┐
        ├─► Agent 2 · Diagnosis + ICD-10  ├─► structured JSON + per-field confidence
        └─► Agent 3 · Medications        ─┘
                                          │
                                          ▼
                            🛡️ OpenFDA drug-safety cross-check
                                          │
                                          ▼
                               📊 Auditor Summary + JSON export
```

```
medpulse-lite/
├── app.py                  # Streamlit UI + pipeline orchestration
├── agents/                 # 3 thin agent runners
│   ├── patient_identity.py
│   ├── diagnosis.py
│   └── medications.py
├── prompts/                # one prompt file per agent
├── utils/
│   ├── llm.py              # hybrid Claude client (live + fallback)
│   ├── mock_data.py        # cached DEMO-mode results
│   ├── ocr.py              # PyMuPDF text extraction
│   ├── openfda.py          # live FDA drug-safety lookups
│   └── confidence.py       # confidence scoring + badges
├── sample_data/            # synthetic_chart.txt / .pdf + make_pdf.py
└── requirements.txt
```

---

## 🧱 Tech stack

Streamlit · Anthropic Claude (Sonnet) · PyMuPDF · OpenFDA REST API · requests · python-dotenv

---

## 🗺️ Full production vision (in the report, not this POC)

This POC deliberately ships **3 agents**. The written report describes the full
6-agent platform: Lab/Vitals agent, Treatment/Procedures agent, a Master
Summary agent, plus a grounded patient Q&A assistant and PDF export — along with
the strategic analysis of opportunities and threats for Cotiviti.

*Synthetic data only. Not for clinical use.*
