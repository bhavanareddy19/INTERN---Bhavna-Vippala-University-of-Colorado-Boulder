"""Agent 2 — Diagnosis & ICD-10 extraction."""

from utils import llm

AGENT_KEY = "diagnosis"


def run(chart_text: str):
    """Returns (result_dict, info_dict). See utils.llm.run_agent."""
    return llm.run_agent(AGENT_KEY, chart_text)
