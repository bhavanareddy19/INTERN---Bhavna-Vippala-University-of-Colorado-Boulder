"""
Hybrid LLM client for MedPulse.

Design goal: the demo must NEVER break on camera.

- If GROQ_API_KEY is set, each agent runs a real LLaMA extraction via Groq (LIVE mode).
- If the key is missing OR the live call fails for any reason (network, rate
  limit, malformed JSON), the agent transparently falls back to a cached result
  (DEMO mode) so the app still completes end-to-end.

Every agent call returns (result_dict, info) where `info` reports which path was
taken, the latency, and any error — so the UI can show an honest LIVE/DEMO badge.
"""

import json
import os
import time
from pathlib import Path

from utils.mock_data import MOCK_RESULTS

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
DEFAULT_MODEL = os.getenv("MEDPULSE_MODEL", "llama-3.3-70b-versatile")
_PLACEHOLDER_KEY = "your_key_here"

_client = None        # cached Groq client instance
_client_error = None  # reason the client could not be created


def api_key_present() -> bool:
    """True if a usable (non-placeholder) API key is configured."""
    key = os.getenv("GROQ_API_KEY", "").strip()
    return bool(key) and key != _PLACEHOLDER_KEY


def _get_client():
    """Lazily build and cache the Groq client, or record why we can't."""
    global _client, _client_error
    if _client is not None:
        return _client
    if _client_error is not None:
        return None
    if not api_key_present():
        _client_error = "No GROQ_API_KEY set — running in DEMO mode."
        return None
    try:
        from groq import Groq
        _client = Groq(api_key=os.environ["GROQ_API_KEY"].strip())
    except Exception as exc:  # noqa: BLE001 — any failure means fall back to demo
        _client_error = f"Groq client unavailable: {exc}"
    return _client


def mode() -> str:
    """Return the mode the app will run in: 'live' or 'demo'."""
    return "live" if _get_client() is not None else "demo"


def _strip_fences(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        parts = raw.split("```")
        if len(parts) >= 2:
            raw = parts[1]
            if raw.lstrip().lower().startswith("json"):
                raw = raw.lstrip()[4:]
    return raw.strip()


def _extract_json(raw: str) -> dict:
    """Parse JSON from a model response, tolerating fences / stray prose."""
    cleaned = _strip_fences(raw)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(cleaned[start : end + 1])
        raise


def run_agent(agent_key: str, chart_text: str):
    """
    Run one extraction agent.

    Parameters
    ----------
    agent_key : 'patient_identity' | 'diagnosis' | 'medications'
    chart_text : raw chart text

    Returns
    -------
    (result_dict, info_dict)
        info_dict = {"source": "live"|"demo", "latency_s": float, "error": str|None}
    """
    start = time.time()
    client = _get_client()

    if client is None:
        return MOCK_RESULTS[agent_key], {
            "source": "demo",
            "latency_s": round(time.time() - start, 2),
            "error": _client_error,
        }

    try:
        template = (PROMPTS_DIR / f"{agent_key}.txt").read_text(encoding="utf-8")
        prompt = template.replace("{chart_text}", chart_text)
        response = client.chat.completions.create(
            model=DEFAULT_MODEL,
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}],
        )
        result = _extract_json(response.choices[0].message.content)
        return result, {
            "source": "live",
            "latency_s": round(time.time() - start, 2),
            "error": None,
        }
    except Exception as exc:  # noqa: BLE001 — fall back so the demo never breaks
        return MOCK_RESULTS[agent_key], {
            "source": "demo",
            "latency_s": round(time.time() - start, 2),
            "error": f"Live call failed, used cached result: {exc}",
        }
