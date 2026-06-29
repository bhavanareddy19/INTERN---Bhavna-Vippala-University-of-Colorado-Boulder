"""Agent 1 — Patient Identity extraction."""

from utils import llm

AGENT_KEY = "patient_identity"


def run(chart_text: str):
    """Returns (result_dict, info_dict). See utils.llm.run_agent."""
    return llm.run_agent(AGENT_KEY, chart_text)
