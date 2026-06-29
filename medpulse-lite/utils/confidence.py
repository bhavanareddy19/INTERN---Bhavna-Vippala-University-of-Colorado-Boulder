"""Confidence scoring + display helpers."""

CONFIDENCE_COLORS = {"high": "🟢", "medium": "🟡", "low": "🔴"}

CONFIDENCE_LABELS = {
    "high": "High Confidence — Ready for audit",
    "medium": "Medium Confidence — Verify this field",
    "low": "Low Confidence — Manual review required",
}

_SCORES = {"high": 3, "medium": 2, "low": 1}


def get_badge(confidence: str) -> str:
    emoji = CONFIDENCE_COLORS.get(confidence, "⚪")
    label = CONFIDENCE_LABELS.get(confidence, "Unknown")
    return f"{emoji} {label}"


def overall_confidence(agent_outputs: list) -> str:
    """Average the confidence of every scored field across all agent outputs."""
    total = 0
    count = 0
    for output in agent_outputs:
        if not isinstance(output, dict):
            continue
        for val in output.values():
            if isinstance(val, dict) and "confidence" in val:
                total += _SCORES.get(val["confidence"], 0)
                count += 1
    if count == 0:
        return "low"
    avg = total / count
    if avg >= 2.5:
        return "high"
    if avg >= 1.5:
        return "medium"
    return "low"
