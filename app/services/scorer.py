from typing import Any, Dict, List, Optional


class ScoringError(RuntimeError):
    pass


def _word_count(text: str) -> int:
    return len([word for word in text.split() if word.strip()])


def _short_transcript_cap(words: int) -> Optional[int]:
    if words < 10:
        return 60
    if words < 20:
        return 75
    return None


def _strong_evidence_for_high_score(analysis: Dict[str, Any], words: int) -> bool:
    has_opening_or_greeting = analysis.get("greeting_detected") or analysis.get(
        "opening_detected"
    )
    return all(
        [
            has_opening_or_greeting,
            analysis.get("closing_detected"),
            analysis.get("resolution_quality") == "complete",
            analysis.get("call_context_detected"),
            words >= 50,
            analysis.get("customer_sentiment") != "negative",
        ]
    )


def score_call(transcript: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
    try:
        items: List[Dict[str, Any]] = []
        score = 0
        score_note = None

        def add(rule: str, points: int, reason: str) -> None:
            nonlocal score
            score += points
            items.append({"rule": rule, "points": points, "reason": reason})

        add("base", 50, "Base score for a completed call")

        if analysis.get("greeting_detected"):
            add("greeting", 10, "Greeting detected")
        else:
            add("greeting_missing", -5, "No greeting detected")

        if analysis.get("closing_detected"):
            add("closing", 10, "Closing detected")
        else:
            add("closing_missing", -5, "No closing detected")

        if analysis.get("empathy_detected"):
            add("empathy", 15, "Empathy phrase detected")

        if analysis.get("escalation_detected"):
            add("escalation", -15, "Escalation keyword detected")

        if not analysis.get("call_context_detected", True):
            missing_context = not analysis.get("call_context_keywords") and not analysis.get(
                "issue_type"
            )
            if missing_context:
                add("call_context_missing", -20, "Transcript may not be a support call")
                score_note = "Transcript may not be a real support call."

        resolution_quality = analysis.get("resolution_quality", "none")
        if resolution_quality == "complete":
            add("resolution_complete", 12, "Complete resolution detected")
        elif resolution_quality == "partial":
            add("resolution_partial", 6, "Partial resolution detected")

        sentiment = analysis.get("customer_sentiment")
        if sentiment == "positive":
            add("sentiment_positive", 5, "Positive customer sentiment")
        elif sentiment == "negative":
            add("sentiment_negative", -10, "Negative customer sentiment")

        words = _word_count(transcript)
        if words >= 50:
            add("length", 15, "Sufficient detail in conversation")
        elif words >= 20:
            add("length", 10, "Moderate detail in conversation")
        elif words >= 5:
            add("length", 5, "Short conversation")
        else:
            add("length", -10, "Very short conversation")

        short_cap = _short_transcript_cap(words)
        if short_cap is not None and score > short_cap:
            add(
                "short_transcript_cap",
                short_cap - score,
                "Score capped due to very short transcript",
            )

        if score > 90 and not _strong_evidence_for_high_score(analysis, words):
            add(
                "high_score_cap",
                90 - score,
                "Scores above 90 require strong evidence",
            )

        score = max(0, min(100, score))

        return {
            "score": score,
            "score_note": score_note,
            "score_breakdown": {
                "total": score,
                "items": items,
            },
        }
    except Exception as exc:  # pragma: no cover - defensive
        raise ScoringError("Scoring failed") from exc
