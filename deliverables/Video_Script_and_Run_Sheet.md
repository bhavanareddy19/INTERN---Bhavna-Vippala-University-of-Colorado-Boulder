# 🎬 MedPulse — Video Script & Demo Run-Sheet

**Target length:** 4–6 minutes · **Format:** you on camera (webcam corner) + screen share of slides, then the live app.

---

## ✅ Before you hit record (setup checklist)

- [ ] `cd medpulse-lite && pip install -r requirements.txt`
- [ ] `.env` contains a valid `ANTHROPIC_API_KEY` (sidebar should read **LIVE**). *(If anything goes wrong, DEMO mode still produces full results — you're covered.)*
- [ ] Run `streamlit run app.py`; confirm it opens at `http://localhost:8501`.
- [ ] Do **one practice run** so OpenFDA results are warm and you've seen the output.
- [ ] Open `MedPulse_Slides.pptx` in Presenter/Slideshow mode.
- [ ] Close noisy apps/notifications; webcam on; good lighting; quiet room.
- [ ] Have `sample_data/synthetic_chart.pdf` ready (to show the PDF-upload path) **or** plan to click "Load sample chart."

> **Recording tools:** Zoom (record to MP4), OBS Studio (free), or Windows Game Bar (`Win+G`). Export as **.mp4**.

---

## 🎙️ Part 1 — Slides (≈2.5 min)

**[Slide 1 — Title]**
> "Hi, I'm Bhavna Vippala from the University of Colorado Boulder. For the Cotiviti intern assessment I chose Topic 1, Clinical Natural Language Technology, and built **MedPulse** — a multi-agent system that turns an unstructured patient chart into structured, audit-ready data."

**[Slide 2 — Problem]**
> "Around 80% of clinical information sits in free text. Manually abstracting and coding a chart takes 30 to 45 minutes, and it's inconsistent. Generic LLMs can help — but they hallucinate codes, which is unacceptable for payment integrity. So we need extraction that's *grounded* and *confidence-scored*."

**[Slide 3 — Concept]**
> "Clinical NLP spans OCR, traditional NLP, computer vision, and now large language and multimodal models. It's the bridge between narrative medicine and the codes and claims behind Treatment, Payment, and Operations."

**[Slide 4 — Past/Present/Future]**
> "We've moved from brittle rule-based systems, to today's transformer LLMs that encode real clinical knowledge, toward the future: agentic systems that verify against authoritative sources and report calibrated confidence."

**[Slide 5 — Pipeline]**
> "Here's MedPulse. A chart comes in as PDF or text. Three specialized Claude agents extract identity, diagnoses with ICD-10 codes, and medications. Every drug is then cross-checked live against the FDA's OpenFDA database, and it all rolls up into a confidence-flagged auditor summary. One detail I'm proud of: it runs in a hybrid mode — real Claude with an API key, and a cached fallback so the demo never breaks."

**[Slide 6 — Stand-out]** *(brief — you'll prove these live)*
> "The differentiators: multi-agent extraction, live grounding to kill hallucination, confidence flags so auditors focus where the model is unsure, and a human-in-the-loop design with no real patient data. Let me show it."

---

## 💻 Part 2 — Live demo (≈2.5 min)  →  *switch screen share to the app*

1. **Show the sidebar.** "Notice it says LIVE — these are real Claude calls."
2. **Load the chart.** Click **📄 Load sample chart** (or upload `synthetic_chart.pdf` and say "it extracts the text from the PDF first").
3. **Click 🚀 Run MedPulse Analysis.** Narrate the spinners: "Agent 1 identity… Agent 2 diagnoses and ICD-10… Agent 3 medications… now the live OpenFDA safety check."
4. **Patient Identity card.** "Clean structured fields, each with a green/yellow/red confidence flag."
5. **Diagnoses card.** "It pulled STEMI as I21.3, Type 2 Diabetes as E11.9, Hypertension as I10 — with severity."
6. **Medications card — THE WOW MOMENT.** "This is the key part: every drug is verified against the FDA. Notice **Warfarin** carries a 🔴 **boxed warning** — that's pulled live from OpenFDA, not from the model's memory. The LLM is being *checked*, not trusted."
7. **Auditor Summary.** "Patient, diagnosis count, meds checked, an overall confidence score, and an explicit list of any flagged drugs and any low-confidence fields. An auditor knows in seconds exactly where to look."
8. **(Optional)** Click **⬇️ Download structured report (JSON)** — "and it exports clean structured data for downstream systems."

---

## 🎯 Part 3 — Close (≈30 sec)  →  *back to camera or Slide 9/10*

> "To recommend three things for Cotiviti: build a grounded-extraction platform that always verifies and scores confidence; deploy it in a HIPAA-compliant, in-VPC posture; and differentiate on explainability over black-box automation. The full six-agent vision and the opportunity-and-threat analysis are in my written report. Thanks for watching."

---

## 🛟 If something fails on camera
- **No LIVE badge / API error:** Don't panic — the app auto-falls back to DEMO and still shows the full result. Just say "running in demo mode with cached results" and continue.
- **OpenFDA slow:** It's a live public API; give it a few seconds. A second run is faster.
- **Streamlit won't start:** `pip install -r requirements.txt` again, then `streamlit run app.py`.

---

## 📤 Submission reminders
- Upload to GitHub: **report (.docx), POC code (`medpulse-lite/`), slides (.pptx), video (.mp4)**.
- Share the repo with **jesus.hurtado@cotiviti.com**.
- Email subject: **`INTERN - Bhavna Vippala – University of Colorado Boulder`** with the repo link.
