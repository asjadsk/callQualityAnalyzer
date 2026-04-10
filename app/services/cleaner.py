import re
from typing import Iterable


_FILLER_PHRASES: Iterable[str] = [
    "um",
    "uh",
    "erm",
    "ah",
    "hmm",
    "like",
    "you know",
    "i mean",
]


def _remove_filler_words(text: str) -> str:
    cleaned = text
    for phrase in _FILLER_PHRASES:
        pattern = r"\b" + re.escape(phrase).replace("\\ ", r"\\s+") + r"\b"
        cleaned = re.sub(pattern, " ", cleaned, flags=re.IGNORECASE)
    return cleaned


def _cleanup_punctuation(text: str) -> str:
    # Remove spaces before punctuation
    text = re.sub(r"\s+([?.!,])", r"\1", text)
    # Collapse repeated punctuation
    text = re.sub(r"([?.!,])\1+", r"\1", text)
    # Ensure a space after punctuation when followed by a letter
    text = re.sub(r"([?.!,])([A-Za-z])", r"\1 \2", text)
    return text


def clean_transcript(text: str) -> str:
    if not text:
        return ""
    cleaned = text.strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = _remove_filler_words(cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = _cleanup_punctuation(cleaned)
    return cleaned.strip()
