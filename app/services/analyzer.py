import re
from typing import Iterable, Optional, Pattern


_GREETINGS: Iterable[str] = [
    "hello",
    "hi",
    "good morning",
    "good afternoon",
    "good evening",
]

_OPENINGS: Iterable[str] = [
    "thank you for calling",
    "thanks for calling",
    "how can i help",
    "how may i help",
    "how can i assist",
    "how may i assist",
]

_CLOSINGS: Iterable[str] = [
    "thank you for your time",
    "thanks for your time",
    "have a nice day",
    "have a great day",
    "goodbye",
    "bye",
]

_EMPATHY: Iterable[str] = [
    "i understand",
    "i'm sorry",
    "i am sorry",
    "i apologize",
    "that must be",
    "i can imagine",
    "i know how that feels",
]

_ESCALATION: Iterable[str] = [
    "supervisor",
    "manager",
    "escalate",
    "escalation",
    "complaint desk",
    "legal",
    "higher authority",
]

_CALL_CONTEXT_STRONG: Iterable[str] = [
    "thank you for calling",
    "how can i help",
    "how may i help",
    "customer support",
    "technical support",
    "this call may be recorded",
    "for quality purposes",
]

_CALL_CONTEXT_GENERAL: Iterable[str] = [
    "account",
    "agent",
    "billing",
    "case number",
    "complaint",
    "customer",
    "help",
    "issue",
    "order",
    "policy",
    "refund",
    "representative",
    "service",
    "support",
    "ticket",
    "transfer",
    "verification",
    "verify",
]

_ISSUE_TYPE_KEYWORDS: dict[str, Iterable[str]] = {
    "general": [
        "issue",
        "problem",
        "concern",
    ],
    "billing": [
        "billing",
        "charge",
        "charged",
        "invoice",
        "payment",
        "refund",
        "overcharged",
    ],
    "technical": [
        "app crash",
        "error",
        "bug",
        "not working",
        "crash",
        "slow",
        "disconnect",
        "disconnects",
    ],
    "account": [
        "account",
        "login",
        "password",
        "username",
        "locked",
        "verification",
        "verify",
    ],
    "order_delivery": [
        "order",
        "delivery",
        "shipment",
        "tracking",
        "package",
        "delayed",
        "missing",
    ],
    "cancellation": [
        "cancel",
        "cancellation",
        "terminate",
        "close account",
        "unsubscribe",
    ],
}

_RESOLUTION_COMPLETE: Iterable[str] = [
    "resolved",
    "fixed",
    "issue has been addressed",
    "issue is addressed",
    "refund processed",
    "replacement arranged",
    "problem solved",
]

_RESOLUTION_PARTIAL: Iterable[str] = [
    "refund initiated",
    "ticket created",
    "case opened",
    "follow up",
    "we will call you",
    "we will email you",
    "escalated",
]

_NEXT_STEP_PHRASES: Iterable[str] = [
    "follow up",
    "next step",
    "we will call you",
    "we will email you",
    "call you back",
    "email you",
    "ticket created",
    "case number",
    "case opened",
    "escalated",
]

_POLITE_PHRASES: Iterable[str] = [
    "please",
    "thank you",
    "thanks",
    "i appreciate",
    "sorry",
    "apologize",
    "may i",
    "could you",
]

_RUDE_PHRASES: Iterable[str] = [
    "calm down",
    "that is not my job",
    "not my problem",
    "whatever",
    "listen",
    "you must",
    "it's your fault",
]

_SENTIMENT_POSITIVE: Iterable[str] = [
    "thank you",
    "thanks",
    "appreciate",
    "great",
    "helpful",
    "awesome",
    "perfect",
]

_SENTIMENT_NEGATIVE: Iterable[str] = [
    "angry",
    "upset",
    "frustrated",
    "disappointed",
    "unhappy",
    "terrible",
    "bad experience",
]


def _compile_phrase_patterns(phrases: Iterable[str]) -> list[Pattern[str]]:
    patterns: list[Pattern[str]] = []
    for phrase in phrases:
        escaped = re.escape(phrase).replace(r"\ ", r"\s+")
        pattern = r"\b" + escaped + r"\b"
        patterns.append(re.compile(pattern, flags=re.IGNORECASE))
    return patterns


def _find_phrases(text: str, phrases: Iterable[str]) -> list[str]:
    matches: list[str] = []
    phrases_list = list(phrases)
    patterns = _compile_phrase_patterns(phrases_list)
    for phrase, pattern in zip(phrases_list, patterns):
        if pattern.search(text):
            matches.append(phrase)
    return matches


def _merge_unique(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    merged: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            merged.append(item)
    return merged


def _detect_call_context(
    text: str,
    has_greeting: bool,
    has_empathy: bool,
    has_resolution: bool,
    has_issue: bool,
) -> tuple[bool, list[str], float]:
    strong_matches = _find_phrases(text, _CALL_CONTEXT_STRONG)
    general_matches = _find_phrases(text, _CALL_CONTEXT_GENERAL)
    keywords = _merge_unique(strong_matches + general_matches)
    keyword_detected = bool(strong_matches) or len(general_matches) >= 2

    combined_detected = has_issue and (has_greeting or has_empathy or has_resolution)
    detected = combined_detected or keyword_detected

    confidence = 0.0
    if strong_matches:
        confidence += 0.5
    if len(general_matches) >= 2:
        confidence += 0.3
    if combined_detected:
        confidence += 0.3
    if has_issue:
        confidence += 0.1
    confidence = min(1.0, confidence)
    if not detected:
        confidence = min(confidence, 0.4)

    return detected, keywords, confidence


def _detect_issue_type(text: str) -> tuple[Optional[str], list[str], float]:
    matches_by_type: dict[str, list[str]] = {}
    for issue_type, phrases in _ISSUE_TYPE_KEYWORDS.items():
        matches_by_type[issue_type] = _find_phrases(text, phrases)

    best_type = None
    best_matches: list[str] = []

    for issue_type, matches in matches_by_type.items():
        if issue_type == "general":
            continue
        if len(matches) > len(best_matches):
            best_type = issue_type
            best_matches = matches

    if best_type is None:
        general_matches = matches_by_type.get("general", [])
        if general_matches:
            best_type = "general"
            best_matches = general_matches

    if best_type is None:
        return None, [], 0.0

    base_confidence = 0.5 if best_type == "general" else 0.7
    confidence = min(0.95, base_confidence + 0.1 * max(0, len(best_matches) - 1))

    return best_type, best_matches, confidence


def _detect_resolution(text: str) -> tuple[bool, str, list[str]]:
    complete_matches = _find_phrases(text, _RESOLUTION_COMPLETE)
    partial_matches = _find_phrases(text, _RESOLUTION_PARTIAL)
    matches = _merge_unique(complete_matches + partial_matches)
    if complete_matches:
        return True, "complete", matches
    if partial_matches:
        return True, "partial", matches
    return False, "none", []


def _detect_next_step(text: str) -> tuple[bool, list[str]]:
    next_step_matches = _find_phrases(text, _NEXT_STEP_PHRASES)
    return bool(next_step_matches), next_step_matches


def _detect_professionalism(text: str) -> tuple[str, list[str]]:
    polite_matches = _find_phrases(text, _POLITE_PHRASES)
    rude_matches = _find_phrases(text, _RUDE_PHRASES)
    if len(rude_matches) > len(polite_matches):
        return "unprofessional", rude_matches
    if len(polite_matches) > len(rude_matches):
        return "professional", polite_matches
    return "neutral", []


def _detect_sentiment(text: str) -> tuple[str, float]:
    positive_matches = _find_phrases(text, _SENTIMENT_POSITIVE)
    negative_matches = _find_phrases(text, _SENTIMENT_NEGATIVE)
    if not positive_matches and not negative_matches:
        return "neutral", 0.3
    if len(negative_matches) > len(positive_matches):
        confidence = min(0.9, 0.6 + 0.1 * min(3, len(negative_matches) - len(positive_matches)))
        return "negative", confidence
    if len(positive_matches) > len(negative_matches):
        confidence = min(0.9, 0.6 + 0.1 * min(3, len(positive_matches) - len(negative_matches)))
        return "positive", confidence
    return "neutral", 0.5


def analyze_transcript(text: str) -> dict:
    if not text:
        return {
            "greeting_detected": False,
            "greeting_phrases": [],
            "opening_detected": False,
            "opening_phrases": [],
            "closing_detected": False,
            "closing_phrases": [],
            "empathy_detected": False,
            "empathy_phrases": [],
            "escalation_detected": False,
            "escalation_keywords": [],
            "call_context_detected": False,
            "call_context_keywords": [],
            "call_context_confidence": 0.0,
            "issue_type": None,
            "issue_type_keywords": [],
            "issue_type_confidence": 0.0,
            "resolution_detected": False,
            "resolution_quality": "none",
            "resolution_phrases": [],
            "next_step_detected": False,
            "next_step_phrases": [],
            "customer_sentiment": "neutral",
            "customer_sentiment_confidence": 0.0,
            "agent_professionalism": "neutral",
            "agent_professionalism_phrases": [],
        }

    greeting_matches = _find_phrases(text, _GREETINGS)
    opening_matches = _find_phrases(text, _OPENINGS)
    closing_matches = _find_phrases(text, _CLOSINGS)
    empathy_matches = _find_phrases(text, _EMPATHY)
    escalation_matches = _find_phrases(text, _ESCALATION)
    issue_type, issue_type_keywords, issue_type_confidence = _detect_issue_type(text)
    resolution_detected, resolution_quality, resolution_phrases = _detect_resolution(text)
    next_step_detected, next_step_phrases = _detect_next_step(text)
    agent_professionalism, agent_professionalism_phrases = _detect_professionalism(text)
    call_context_detected, call_context_keywords, call_context_confidence = _detect_call_context(
        text,
        has_greeting=bool(greeting_matches or opening_matches),
        has_empathy=bool(empathy_matches),
        has_resolution=resolution_detected,
        has_issue=bool(issue_type_keywords) or issue_type is not None,
    )
    customer_sentiment, customer_sentiment_confidence = _detect_sentiment(text)

    return {
        "greeting_detected": bool(greeting_matches),
        "greeting_phrases": greeting_matches,
        "opening_detected": bool(opening_matches),
        "opening_phrases": opening_matches,
        "closing_detected": bool(closing_matches),
        "closing_phrases": closing_matches,
        "empathy_detected": bool(empathy_matches),
        "empathy_phrases": empathy_matches,
        "escalation_detected": bool(escalation_matches),
        "escalation_keywords": escalation_matches,
        "call_context_detected": call_context_detected,
        "call_context_keywords": call_context_keywords,
        "call_context_confidence": call_context_confidence,
        "issue_type": issue_type,
        "issue_type_keywords": issue_type_keywords,
        "issue_type_confidence": issue_type_confidence,
        "resolution_detected": resolution_detected,
        "resolution_quality": resolution_quality,
        "resolution_phrases": resolution_phrases,
        "next_step_detected": next_step_detected,
        "next_step_phrases": next_step_phrases,
        "customer_sentiment": customer_sentiment,
        "customer_sentiment_confidence": customer_sentiment_confidence,
        "agent_professionalism": agent_professionalism,
        "agent_professionalism_phrases": agent_professionalism_phrases,
    }
