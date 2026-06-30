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
from utils.confidence import get_badge, overall_confidence
from utils.claim_validator import validate_claims  # noqa: E402
from utils.chatbot import ask as chatbot_ask  # noqa: E402

SAMPLE_DIR = Path(__file__).resolve().parent / "sample_data"
SAMPLE_PATH = SAMPLE_DIR / "synthetic_chart.txt"

SCENARIOS = {
    "🫀 STEMI + Diabetes (original)": "synthetic_chart.txt",
    "🚨 Incomplete ER chart (low confidence)": "scenario2_incomplete_er.txt",
    "💊 Polypharmacy — 8 drugs, drug interactions": "scenario3_polypharmacy.txt",
    "🧠 Psychiatry — Clozapine + REMS": "scenario4_psychiatry.txt",
}

st.set_page_config(page_title="MedPulse", page_icon="🩺", layout="wide")

# ── Sidebar ─────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Run Mode")
    if llm.mode() == "live":
        st.success("**LIVE** — real LLaMA extraction via Groq")
        st.caption(f"Model: `{llm.DEFAULT_MODEL}`")
    else:
        st.info("**DEMO** — cached results")
        st.caption("Add a free `GROQ_API_KEY` in `.env` for live extraction.")

    st.divider()
    st.markdown("**How MedPulse works:**")
    st.markdown(
        "1. 👤 **Patient Identity** — reads who the patient is\n"
        "2. 🔬 **Diagnosis** — finds all conditions + ICD-10 billing codes\n"
        "3. 💊 **Medications** — lists every drug prescribed\n"
        "4. 🛡️ **OpenFDA check** — looks up FDA warnings for each drug\n"
        "5. 🏥 **Claim validation** — checks if each drug has a matching diagnosis\n"
        "6. 📊 **Auditor Summary** — tells you exactly what needs review"
    )
    st.divider()
    st.markdown(
        "**Confidence flags:**\n\n"
        "🟢 High — clearly stated in chart\n\n"
        "🟡 Medium — partially mentioned, verify\n\n"
        "🔴 Low — missing or unclear, manual review needed"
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
    st.markdown("**Or load a test scenario:**")
    st.caption("Each scenario is designed to show a different audit situation.")
    for label, filename in SCENARIOS.items():
        if st.button(label, use_container_width=True):
            path = SAMPLE_DIR / filename
            if path.exists():
                st.session_state.chart_text_input = path.read_text(encoding="utf-8")
            else:
                st.warning(f"File not found: {filename}")

with col2:
    st.subheader("Or Paste Chart Text")
    st.caption("Paste any patient chart — MedPulse will extract and audit it automatically.")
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

    with st.spinner("Agent 1 · Reading patient identity..."):
        identity_result, identity_info = patient_identity.run(chart_text)
    with st.spinner("Agent 2 · Identifying diagnoses and ICD-10 codes..."):
        diagnosis_result, diagnosis_info = diagnosis.run(chart_text)
    with st.spinner("Agent 3 · Extracting medications..."):
        meds_result, meds_info = medications.run(chart_text)
    with st.spinner("Checking each drug against FDA database..."):
        meds_list = meds_result.get("medications", {}).get("value", []) or []
        meds_with_safety = check_all_medications(meds_list)
    with st.spinner("Checking if each drug has a matching diagnosis..."):
        claim_validation = validate_claims(diagnosis_result, meds_result)

    infos = [identity_info, diagnosis_info, meds_info]
    used_demo = any(i.get("source") == "demo" for i in infos)
    total_latency = round(sum(i.get("latency_s", 0) for i in infos), 2)

    # Store results in session state so the chatbot can access them after reruns
    st.session_state.analysis_done = True
    st.session_state.chat_history  = []   # reset chat on each new analysis
    st.session_state.chart_context = {
        "patient_identity":  identity_result,
        "diagnoses":         diagnosis_result,
        "medications":       meds_with_safety,
        "claim_validation":  claim_validation,
    }

    if used_demo and llm.mode() == "live":
        st.warning("⚠️ One or more agents fell back to cached results (live call failed).")
    elif used_demo:
        st.info(f"🧪 DEMO mode — cached results · {total_latency}s")
    else:
        st.success(f"✅ LIVE extraction complete · {total_latency}s of LLaMA inference via Groq")

    # ── Pre-compute all flags for the summary ──────────────────────────────────
    mismatches   = claim_validation.get("mismatches", [])
    validated    = claim_validation.get("validated", [])
    boxed_drugs  = [m["drug_name"] for m in meds_with_safety if m.get("safety", {}).get("boxed_warning")]
    warned_drugs = [m["drug_name"] for m in meds_with_safety if not m.get("safety", {}).get("boxed_warning") and m.get("safety", {}).get("warnings")]

    all_outputs = [
        {k: v for k, v in identity_result.items() if k != "error"},
        {k: v for k, v in diagnosis_result.items() if k != "error"},
        {"medications": meds_result.get("medications", {"confidence": "low"})},
    ]
    overall = overall_confidence(all_outputs)
    low_conf_fields = [
        k.replace("_", " ").title()
        for output in all_outputs
        for k, v in output.items()
        if isinstance(v, dict) and v.get("confidence") == "low"
    ]

    total_issues = len(mismatches) + len(boxed_drugs) + len(low_conf_fields)

    # ── AUDITOR DECISION BANNER ────────────────────────────────────────────────
    st.divider()
    if total_issues == 0:
        st.success(
            "### ✅ This chart looks clean\n"
            "No claim mismatches, no FDA boxed warnings, and all fields extracted "
            "with high or medium confidence. Low priority for manual review."
        )
    elif total_issues <= 2:
        st.warning(
            f"### ⚠️ This chart needs spot-checks ({total_issues} item(s) flagged)\n"
            "Some fields require verification before approving this claim. "
            "See Priority Actions below."
        )
    else:
        st.error(
            f"### 🚨 This chart requires manual audit ({total_issues} issues found)\n"
            "Multiple flags detected — claim payment should be held pending review. "
            "See Priority Actions below."
        )

    # ── AUDITOR SUMMARY METRICS ────────────────────────────────────────────────
    st.subheader("📊 Auditor Summary")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        patient_name = (
            identity_result.get("full_name", {}).get("value") or "Unknown"
            if "error" not in identity_result else "Unknown"
        )
        st.metric("Patient", patient_name)
    with c2:
        diag_count = (
            len(diagnosis_result.get("diagnoses", {}).get("value", []))
            if "error" not in diagnosis_result else 0
        )
        st.metric("Diagnoses Found", diag_count)
    with c3:
        st.metric("Medications Checked", len(meds_with_safety))
    with c4:
        st.metric("Issues Flagged", total_issues, delta=None)

    st.markdown(f"**Overall Chart Confidence:** {get_badge(overall)}")

    # ── PRIORITY ACTIONS ───────────────────────────────────────────────────────
    st.divider()
    st.subheader("🎯 Priority Actions for the Auditor")
    st.caption(
        "These are specific things a human auditor must verify before this claim can be approved."
    )

    action_num = 1
    has_actions = False

    # Claim mismatches — highest priority
    if mismatches:
        has_actions = True
        for m in mismatches:
            expected = ", ".join(m["expected_diagnoses"][:3])
            st.error(
                f"**Action {action_num}: Verify prescription for {m['drug']}**\n\n"
                f"This drug was prescribed but no matching diagnosis was found in the chart. "
                f"A valid claim requires one of these conditions to be documented: *{expected}*.\n\n"
                f"**What to do:** Check if the diagnosis exists elsewhere in the chart and "
                f"ensure it is properly coded on the claim. If not clinically justified, "
                f"this prescription may be flagged as unsupported."
            )
            action_num += 1

    # Boxed warning drugs
    if boxed_drugs:
        has_actions = True
        st.warning(
            f"**Action {action_num}: Review FDA Boxed Warning drugs — {', '.join(boxed_drugs)}**\n\n"
            f"These drugs carry the FDA's most serious safety label. The claim must include "
            f"documentation proving clinical justification and, where required, mandatory "
            f"monitoring records (e.g., INR for Warfarin, ANC for Clozapine).\n\n"
            f"**What to do:** Verify that the required documentation is present in the chart "
            f"before approving payment."
        )
        action_num += 1

    # Low confidence fields
    if low_conf_fields:
        has_actions = True
        fields_str = ", ".join(low_conf_fields)
        st.warning(
            f"**Action {action_num}: Manually verify incomplete fields — {fields_str}**\n\n"
            f"The AI could not extract these fields with confidence because the information "
            f"was missing, illegible, or ambiguous in the chart.\n\n"
            f"**What to do:** Locate these fields in the original document and confirm "
            f"or correct the values before finalising the audit."
        )
        action_num += 1

    if not has_actions:
        st.success("✅ No priority actions required. This chart passed all automated checks.")

    # ── DETAILED EXTRACTION RESULTS ────────────────────────────────────────────
    st.divider()
    st.subheader("📋 Detailed Extraction Results")
    st.caption(
        "These panels show exactly what the AI read from the chart. "
        "Confidence badges tell you how certain the AI was about each field."
    )

    # Agent 1 — Patient Identity
    with st.expander("👤 Patient Identity — who is this patient?", expanded=False):
        st.caption(
            "Extracted by Agent 1. These fields identify the patient and the visit. "
            "Low confidence on any field means the information was missing or unclear in the chart."
        )
        if "error" not in identity_result:
            cols = st.columns(2)
            for i, (field, data) in enumerate(identity_result.items()):
                with cols[i % 2]:
                    label = field.replace("_", " ").title()
                    value = data.get("value") if isinstance(data, dict) else data
                    conf  = data.get("confidence", "low") if isinstance(data, dict) else "low"
                    st.markdown(f"**{label}**")
                    st.write(value or "Not found")
                    st.caption(get_badge(conf))
        else:
            st.error(f"Agent error: {identity_result.get('error')}")

    # Agent 2 — Diagnosis
    with st.expander("🔬 Diagnoses & ICD-10 Codes — what conditions does the patient have?", expanded=False):
        st.caption(
            "Extracted by Agent 2. ICD-10 codes are the billing codes used to identify each diagnosis. "
            "If a code in the chart doesn't match the code on the submitted claim, the claim may be miscoded."
        )
        if "error" not in diagnosis_result:
            chief = diagnosis_result.get("chief_complaint", {})
            st.markdown("**Chief Complaint** *(why the patient came in)*")
            st.write(chief.get("value") or "Not found")
            st.caption(get_badge(chief.get("confidence", "low")))

            st.markdown("**Clinical Symptoms**")
            symptoms = diagnosis_result.get("clinical_symptoms", {}).get("value", []) or []
            for s in symptoms:
                st.write(f"• {s}")
            st.caption(get_badge(diagnosis_result.get("clinical_symptoms", {}).get("confidence", "low")))

            st.markdown("**Diagnoses** *(with ICD-10 billing codes)*")
            for d in diagnosis_result.get("diagnoses", {}).get("value", []) or []:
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
    with st.expander("💊 Medications & FDA Safety Flags — what drugs were prescribed?", expanded=False):
        st.caption(
            "Extracted by Agent 3, then cross-checked against the FDA's public drug label database (OpenFDA). "
            "A 🔴 Boxed Warning means the FDA considers this drug high-risk and requires strict documentation. "
            "A 🟡 warning means notable cautions exist. 🟢 means no major warnings found."
        )
        if meds_with_safety:
            for med in meds_with_safety:
                safety    = med.get("safety", {})
                has_boxed = bool(safety.get("boxed_warning"))
                has_warn  = bool(safety.get("warnings"))

                if has_boxed:
                    flag = "🔴 BOXED WARNING — high-risk drug, documentation required"
                elif has_warn:
                    flag = "🟡 FDA Safety Warnings — verify clinical justification"
                elif safety.get("found"):
                    flag = "🟢 Verified — no major FDA warnings"
                else:
                    flag = "⚪ Not found in FDA database"

                st.markdown(f"**{med['drug_name']}** — {flag}")
                details = []
                if med.get("dosage"):    details.append(f"Dose: {med['dosage']}")
                if med.get("frequency"): details.append(f"Freq: {med['frequency']}")
                if med.get("route"):     details.append(f"Route: {med['route']}")
                if med.get("duration"):  details.append(f"Duration: {med['duration']}")
                if details:
                    st.caption(" · ".join(details))

                if has_boxed:
                    with st.expander("⚠️ View FDA Boxed Warning text"):
                        st.warning(safety["boxed_warning"][:300] + "…")
                elif has_warn:
                    with st.expander("View FDA Warnings"):
                        for w in safety["warnings"][:1]:
                            st.info(w[:300] + "…")
                st.divider()
        else:
            st.info("No medications extracted.")
        conf_val = meds_result.get("medications", {}).get("confidence", "low")
        st.caption(f"Extraction confidence: {get_badge(conf_val)}")

    # Claim Validation detail
    with st.expander("🏥 Claim Validation Detail — drug vs. diagnosis alignment", expanded=False):
        st.caption(
            "Each drug is checked against the diagnoses found by Agent 2. "
            "If a drug has no matching diagnosis, the claim may be miscoded or the "
            "prescription may not be clinically justified — both are payment integrity issues."
        )
        if mismatches:
            st.markdown("**Unsupported prescriptions:**")
            for m in mismatches:
                st.error(f"❌ **{m['drug']}** — {m['reason']}")
                st.markdown("Expected diagnoses: " + ", ".join(f"`{d}`" for d in m["expected_diagnoses"]))
        if validated:
            st.markdown("**Diagnosis-supported medications:**")
            for v in validated:
                st.success(f"✅ {v}")
        unknown = claim_validation.get("unknown", [])
        if unknown:
            st.caption(f"Not in validation ruleset (cannot assess): {', '.join(unknown)}")

    # ── Download ───────────────────────────────────────────────────────────────
    st.divider()
    export = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "run_mode": "demo" if used_demo else "live",
        "overall_confidence": overall,
        "total_issues_flagged": total_issues,
        "priority_actions": {
            "claim_mismatches": [m["drug"] for m in mismatches],
            "boxed_warning_drugs": boxed_drugs,
            "low_confidence_fields": low_conf_fields,
        },
        "patient_identity": identity_result,
        "diagnosis": diagnosis_result,
        "medications": meds_with_safety,
        "claim_validation": claim_validation,
    }
    st.download_button(
        "⬇️ Download full audit report (JSON)",
        data=json.dumps(export, indent=2),
        file_name="medpulse_audit_report.json",
        mime="application/json",
    )

# ── Chatbot — outside button block so it survives Streamlit reruns ──────────────
if st.session_state.get("analysis_done"):
    st.divider()
    st.subheader("💬 Ask MedPulse")
    st.caption(
        "Ask any question about this chart. MedPulse answers based only on what "
        "was extracted — it will never invent information not in the chart."
    )

    with st.expander("💡 Suggested questions to try", expanded=False):
        st.markdown(
            "- *Summarize this chart in plain English for an auditor*\n"
            "- *Which drugs have FDA boxed warnings and why does that matter?*\n"
            "- *What claim validation issues were found?*\n"
            "- *What is the patient's primary diagnosis?*\n"
            "- *Which fields need manual review and why?*\n"
            "- *Is there anything suspicious about this claim?*"
        )

    for msg in st.session_state.get("chat_history", []):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if question := st.chat_input("Ask a question about this patient's chart..."):
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                answer = chatbot_ask(question, st.session_state.chart_context)
            st.markdown(answer)
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
