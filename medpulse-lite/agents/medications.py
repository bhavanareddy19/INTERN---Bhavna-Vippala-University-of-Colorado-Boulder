"""Agent 3 — Medications extraction (paired with OpenFDA safety check in app)."""

from utils import llm

AGENT_KEY = "medications"


def run(chart_text: str):
    """Returns (result_dict, info_dict). See utils.llm.run_agent."""
    return llm.run_agent(AGENT_KEY, chart_text)
