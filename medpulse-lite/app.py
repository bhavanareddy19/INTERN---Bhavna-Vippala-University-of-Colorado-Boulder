"""
MedPulse — Multi-Agent Clinical Document Intelligence (Cotiviti POC)

Three specialized LLaMA agents (via Groq) extract structured data from an unstructured
patient chart, every drug is cross-checked live against OpenFDA, and an Auditor
Summary tells a human reviewer exactly where to focus. Runs in LIVE mode with a
free Groq API key, or DEMO mode (cached results) so it never breaks on camera.
"""

import json
from datetime import datetime
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from agents import patient_identity, diagnosis, medications  # noqa: E402
from utils import llm  # noqa: E402
from utils.ocr import extract_text_from_pdf  # noqa: E402
from utils.openfda import check_all_medications  # noqa: E402
from utils.confidence import get_badge, overall_confidence  # noqa: E402

SAMPLE_DIR = Path(__file__).resolve().parent / "sample_data"
SAMPLE_PATH = SAMPLE_DIR / "synthetic_chart.txt"

SCENARIOS = {
    "🫀 STEMI + Diabetes (original)": "synthetic_chart.txt",
    "🚨 Incomplete ER chart (low confidence)": "scenario2_incomplete_er.txt",
    "💊 Polypharmacy — 8 drugs, drug interactions": "scenario3_polypharmacy.txt",
    "🧠 Psychiatry — Clozapine + REMS": "scenario4_psychiatry.txt",
}

st.set_page_config(page_title="MedPulse", page_icon="🩺", layout="wide")

# ── Sidebar: run mode + about ───────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Run Mode")
    if llm.mode() == "live":
        st.success("**LIVE** — real LLaMA extraction via Groq")
        st.caption(f"Model: `{llm.DEFAULT_MODEL}`")
    else:
        st.info("**DEMO** — cached results")
        st.caption("Add a free `GROQ_API_KEY` in `.env` for live extraction.")
    st.divider()
    st.markdown(
        "**Pipeline**\n\n"
        "1. 👤 Patient Identity agent\n"
        "2. 🔬 Diagnosis + ICD-10 agent\n"
        "3. 💊 Medications agent\n"
        "4. 🛡️ OpenFDA drug-safety cross-check\n"
        "5. 📊 Auditor Summary"
    )
    st.divider()
    st.caption("POC for Cotiviti · synthetic data only · no PHI.")

# ── Header ──────────────────────────────────────────────────────────────────────
st.title("🩺 MedPulse")
st.caption("Multi-Agent Clinical Document Intelligence · Cotiviti POC")
st.divider()

# ── Input ───────────────────────────────────────────────────────────────────────
if "chart_text_input" not in st.session_state:
    st.session_state.chart_text_input = ""

col1, col2 = st.columns(2)
with col1:
    st.subheader("Upload Patient Chart")
    uploaded_file = st.file_uploader("Upload PDF", type=["pdf"])
    st.markdown("**Or load a scenario:**")
    for label, filename in SCENARIOS.items():
        if st.button(label, use_container_width=True):
            path = SAMPLE_DIR / filename
            if path.exists():
                st.session_state.chart_text_input = path.read_text(encoding="utf-8")
            else:
                st.warning(f"File not found: {filename}")

with col2:
    st.subheader("Or Paste Chart Text")
    pasted_text = st.text_area(
        "Paste chart content here", height=220, key="chart_text_input"
    )

chart_text = ""
if uploaded_file:
    chart_text = extract_text_from_pdf(uploaded_file)
    st.success(f"PDF loaded — {len(chart_text)} characters extracted")
elif pasted_text.strip():
    chart_text = pasted_text.strip()

st.divider()

# ── Run pipeline ────────────────────────────────────────────────────────────────
if chart_text and st.button("🚀 Run MedPulse Analysis", type="primary"):

    with st.spinner("Agent 1 · Extracting patient identity..."):
        identity_result, identity_info = patient_identity.run(chart_text)
    with st.spinner("Agent 2 · Extracting diagnoses and ICD-10 codes..."):
        diagnosis_result, diagnosis_info = diagnosis.run(chart_text)
    with st.spinner("Agent 3 · Extracting medications..."):
        meds_result, meds_info = medications.run(chart_text)
    with st.spinner("Cross-checking medications against OpenFDA..."):
        meds_list = meds_result.get("medications", {}).get("value", [])
        meds_with_safety = check_all_medications(meds_list)

    infos = [identity_info, diagnosis_info, meds_info]
    used_demo = any(i.get("source") == "demo" for i in infos)
    total_latency = round(sum(i.get("latency_s", 0) for i in infos), 2)

    # Honest run banner
    if used_demo and llm.mode() == "live":
        st.warning(
            "⚠️ One or more agents fell back to cached results "
            "(live call failed). Showing demo output for those."
        )
    elif used_demo:
        st.info(f"🧪 DEMO mode — cached results · {total_latency}s")
    else:
        st.success(f"✅ LIVE extraction complete · {total_latency}s of LLaMA inference via Groq")

    st.divider()
    st.subheader("📋 Extraction Results")

    # Agent 1 — Patient Identity
    with st.expander("👤 Patient Identity", expanded=True):
        if "error" not in identity_result:
            cols = st.columns(2)
            for i, (field, data) in enumerate(identity_result.items()):
                with cols[i % 2]:
                    label = field.replace("_", " ").title()
                    value = data.get("value") if isinstance(data, dict) else data
                    conf = data.get("confidence", "low") if isinstance(data, dict) else "low"
                    st.markdown(f"**{label}**")
                    st.write(value or "Not found")
                    st.caption(get_badge(conf))
        else:
            st.error(f"Agent error: {identity_result.get('error')}")

    # Agent 2 — Diagnosis
    with st.expander("🔬 Diagnoses & ICD-10 Codes", expanded=True):
        if "error" not in diagnosis_result:
            chief = diagnosis_result.get("chief_complaint", {})
            st.markdown("**Chief Complaint**")
            st.write(chief.get("value", "Not found"))
            st.caption(get_badge(chief.get("confidence", "low")))

            st.markdown("**Clinical Symptoms**")
            symptoms = diagnosis_result.get("clinical_symptoms", {}).get("value", [])
            for s in symptoms:
                st.write(f"• {s}")
            st.caption(get_badge(diagnosis_result.get("clinical_symptoms", {}).get("confidence", "low")))

            st.markdown("**Diagnoses**")
            for d in diagnosis_result.get("diagnoses", {}).get("value", []):
                sev = d.get("severity", "unknown")
                sev_color = {"mild": "🟢", "moderate": "🟡", "severe": "🔴"}.get(sev, "⚪")
                st.write(
                    f"{sev_color} **{d.get('condition')}** — "
                    f"ICD-10: `{d.get('icd10_code')}` ({sev})"
                )
            st.caption(get_badge(diagnosis_result.get("diagnoses", {}).get("confidence", "low")))
        else:
            st.error(f"Agent error: {diagnosis_result.get('error')}")

    # Agent 3 — Medications + OpenFDA
    with st.expander("💊 Medications & Drug Safety (OpenFDA)", expanded=True):
        if meds_with_safety:
            for med in meds_with_safety:
                safety = med.get("safety", {})
                has_boxed = bool(safety.get("boxed_warning"))
                has_warnings = bool(safety.get("warnings"))
                if has_boxed:
                    flag = "🔴 BOXED WARNING"
                elif has_warnings:
                    flag = "🟡 Safety Warnings Found"
                elif safety.get("found"):
                    flag = "🟢 Verified — no major warnings"
                else:
                    flag = "⚪ Not found in OpenFDA"

                st.markdown(f"**{med['drug_name']}** — {flag}")
                details = []
                if med.get("dosage"):
                    details.append(f"Dose: {med['dosage']}")
                if med.get("frequency"):
                    details.append(f"Freq: {med['frequency']}")
                if med.get("route"):
                    details.append(f"Route: {med['route']}")
                if med.get("duration"):
                    details.append(f"Duration: {med['duration']}")
                if details:
                    st.caption(" · ".join(details))

                if has_boxed:
                    with st.expander("⚠️ View Boxed Warning"):
                        st.warning(safety["boxed_warning"][:300] + "…")
                elif has_warnings:
                    with st.expander("View Warnings"):
                        for w in safety["warnings"][:1]:
                            st.info(w[:300] + "…")
                st.divider()
        else:
            st.info("No medications extracted.")
        conf_val = meds_result.get("medications", {}).get("confidence", "low")
        st.caption(f"Extraction confidence: {get_badge(conf_val)}")

    # ── Auditor Summary ────────────────────────────────────────────────────────
    st.divider()
    st.subheader("📊 Auditor Summary")

    all_outputs = [
        {k: v for k, v in identity_result.items() if k != "error"},
        {k: v for k, v in diagnosis_result.items() if k != "error"},
        {"medications": meds_result.get("medications", {"confidence": "low"})},
    ]
    overall = overall_confidence(all_outputs)

    c1, c2, c3 = st.columns(3)
    with c1:
        patient_name = (
            identity_result.get("full_name", {}).get("value", "Unknown")
            if "error" not in identity_result else "Unknown"
        )
        st.metric("Patient", patient_name or "Unknown")
    with c2:
        diag_count = (
            len(diagnosis_result.get("diagnoses", {}).get("value", []))
            if "error" not in diagnosis_result else 0
        )
        st.metric("Diagnoses Identified", diag_count)
    with c3:
        st.metric("Medications Checked", len(meds_with_safety))

    st.markdown(f"**Overall Chart Confidence:** {get_badge(overall)}")

    flagged = [
        m["drug_name"]
        for m in meds_with_safety
        if m.get("safety", {}).get("boxed_warning") or m.get("safety", {}).get("warnings")
    ]
    if flagged:
        st.warning(f"⚠️ {len(flagged)} medication(s) flagged for safety review: {', '.join(flagged)}")
    else:
        st.success("✅ No critical drug safety flags detected.")

    low_conf = []
    for output in all_outputs:
        for key, val in output.items():
            if isinstance(val, dict) and val.get("confidence") == "low":
                low_conf.append(key.replace("_", " ").title())
    if low_conf:
        st.error(f"🔴 Fields requiring manual review: {', '.join(low_conf)}")
    else:
        st.success("🟢 All fields extracted with medium or high confidence.")

    # ── Download structured output ─────────────────────────────────────────────
    export = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "run_mode": "demo" if used_demo else "live",
        "overall_confidence": overall,
        "patient_identity": identity_result,
        "diagnosis": diagnosis_result,
        "medications": meds_with_safety,
        "flagged_medications": flagged,
    }
    st.download_button(
        "⬇️ Download structured report (JSON)",
        data=json.dumps(export, indent=2),
        file_name="medpulse_report.json",
        mime="application/json",
    )
