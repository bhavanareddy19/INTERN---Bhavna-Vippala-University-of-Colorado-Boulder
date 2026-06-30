"""
MedPulse chat interface — answers auditor questions about extracted chart data.

Sends the structured extraction results (from all 3 agents + claim validation)
as context to Groq/LLaMA, so answers are always grounded in the actual chart.
"""

import json
from utils.llm import _get_client, DEFAULT_MODEL

SYSTEM_PROMPT = """You are MedPulse Assistant, an AI audit helper for Cotiviti.

You help medical auditors understand patient charts and audit findings.
You have been given structured data extracted from a real patient chart.

Rules:
- Answer based ONLY on the data provided. Never invent medical details.
- Use plain English — assume the auditor is not a clinician.
- Be concise and direct. Bullet points are fine for lists.
- If something is not in the data, say "That information was not found in this chart."
- When relevant, highlight audit implications (coding errors, missing justification, etc.)
"""


def ask(question: str, chart_context: dict) -> str:
    """
    Answer a question about the extracted chart data.

    Parameters
    ----------
    question      : the auditor's question
    chart_context : the full structured output from all agents + claim validation

    Returns
    -------
    Answer string (plain text, may contain markdown)
    """
    client = _get_client()

    if client is None:
        return (
            "The chatbot requires a live Groq API key. "
            "Add `GROQ_API_KEY` to your `.env` file and restart the app."
        )

    context_str = json.dumps(chart_context, indent=2)

    user_message = f"""Here is the structured data extracted from the patient chart:

{context_str}

---

Auditor's question: {question}"""

    try:
        response = client.chat.completions.create(
            model=DEFAULT_MODEL,
            max_tokens=600,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": user_message},
            ],
        )
        return response.choices[0].message.content.strip()
    except Exception as exc:
        return f"Sorry, I couldn't get an answer right now: {exc}"
