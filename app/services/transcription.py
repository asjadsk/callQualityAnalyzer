from functools import lru_cache
from pathlib import Path
from typing import Iterable

from faster_whisper import WhisperModel

from app.core.config import WHISPER_COMPUTE_TYPE, WHISPER_DEVICE, WHISPER_MODEL_NAME


class TranscriptionError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _get_model() -> WhisperModel:
    return WhisperModel(
        WHISPER_MODEL_NAME,
        device=WHISPER_DEVICE,
        compute_type=WHISPER_COMPUTE_TYPE,
    )


def _segments_to_text(segments: Iterable) -> str:
    return " ".join(segment.text.strip() for segment in segments if segment.text)


def transcribe_audio(file_path: Path) -> str:
    try:
        model = _get_model()
        segments, _info = model.transcribe(str(file_path))
        return _segments_to_text(segments).strip()
    except Exception as exc:  # pragma: no cover - defensive
        raise TranscriptionError("Transcription failed") from exc


