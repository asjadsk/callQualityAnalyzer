import os
from typing import Any, Dict, Optional, Tuple


class InsightsError(RuntimeError):
    pass


def _env_enabled() -> bool:
    return os.getenv("LLM_ENABLED", "false").lower() in {"1", "true", "yes"}


def _risk_level(analysis: Dict[str, Any], score: int) -> str:
    sentiment = analysis.get("customer_sentiment")
    escalation = analysis.get("escalation_detected")
    resolution_quality = analysis.get("resolution_quality")
    professionalism = analysis.get("agent_professionalism")

    if (
        escalation
        or (sentiment == "negative" and resolution_quality == "none")
        or score < 40
        or (professionalism == "unprofessional" and resolution_quality == "none")
    ):
        return "high"

    if (
        resolution_quality == "partial"
        or sentiment == "negative"
        or (40 <= score <= 69)
        or (professionalism == "neutral" and resolution_quality != "complete")
    ):
        return "medium"

    if (
        not escalation
        and resolution_quality == "complete"
        and sentiment in {"positive", "neutral"}
        and score >= 70
        and professionalism in {"professional", "neutral"}
    ):
        return "low"

    return "medium"


def _risk_reason(level: str, analysis: Dict[str, Any], score: int) -> str:
    sentiment = analysis.get("customer_sentiment") or "neutral"
    resolution_quality = analysis.get("resolution_quality") or "none"
    escalation = analysis.get("escalation_detected")
    professionalism = analysis.get("agent_professionalism") or "neutral"

    if level == "low":
        return (
            "Positive or neutral sentiment with complete resolution and no true escalation. "
            f"Score {score} and professionalism {professionalism} support low risk."
        )
    if level == "high":
        if escalation:
            return "Escalation language detected, indicating elevated risk."
        if sentiment == "negative" and resolution_quality == "none":
            return "Negative sentiment with unresolved issue indicates high risk."
        if professionalism == "unprofessional" and resolution_quality == "none":
            return "Unprofessional tone with no resolution indicates high risk."
        return f"Low score ({score}) indicates high risk."
    # medium
    if resolution_quality == "partial":
        return "Partial resolution suggests follow-up risk."
    if sentiment == "negative":
        return "Negative sentiment suggests potential dissatisfaction."
    if 40 <= score <= 69:
        return f"Score {score} is below target."
    return "Mixed signals indicate medium risk."


def _summary(transcript_clean: str, analysis: Dict[str, Any], score: int) -> str:
    issue = analysis.get("issue_type") or "general"
    sentiment = analysis.get("customer_sentiment") or "neutral"
    resolution = analysis.get("resolution_quality") or "none"
    return (
        f"Support call about a {issue} issue with {sentiment} sentiment. "
        f"Resolution quality was {resolution}. Overall score: {score}."
    )


def _coaching_feedback(analysis: Dict[str, Any]) -> list[str]:
    feedback: list[str] = []
    if not analysis.get("greeting_detected") and not analysis.get("opening_detected"):
        feedback.append("Open with a clear greeting and offer to help.")
    if not analysis.get("closing_detected"):
        feedback.append("Close with a polite wrap-up and confirmation.")
    if analysis.get("resolution_quality") in {"none", "partial"}:
        feedback.append("Clarify next steps and confirm resolution timeline.")
    if analysis.get("customer_sentiment") == "negative":
        feedback.append("Acknowledge frustration and restate the plan.")

    if not feedback:
        feedback.append("Maintain the current tone and resolution clarity.")

    return feedback[:3]


def generate_insights(
    transcript_clean: str,
    analysis: Dict[str, Any],
    score: int,
) -> Optional[Dict[str, Any]]:
    try:
        level = _risk_level(analysis, score)
        # If LLM is disabled, use deterministic templates. If enabled, we still
        # return deterministic output for now to keep behavior stable.
        _ = _env_enabled()
        reason = _risk_reason(level, analysis, score)
        return {
            "summary": _summary(transcript_clean, analysis, score),
            "coaching_feedback": _coaching_feedback(analysis),
            "risk_flag": {"level": level, "reason": reason},
        }
    except Exception as exc:  # pragma: no cover - defensive
        raise InsightsError("Failed to generate insights") from exc
