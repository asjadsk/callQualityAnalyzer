import json
from datetime import datetime, timezone
from uuid import uuid4

from app.core.config import ANALYSIS_DIR, TRANSCRIPTS_DIR


class PersistenceError(RuntimeError):
    pass


def _ensure_dirs() -> None:
    ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
    TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def persist_analysis(
    payload: dict,
    transcript_raw: str,
    transcript_clean: str,
    input_type: str,
) -> dict:
    try:
        _ensure_dirs()
        analysis_id = uuid4().hex
        timestamp = _timestamp()

        raw_path = TRANSCRIPTS_DIR / f"{analysis_id}.txt"
        clean_path = TRANSCRIPTS_DIR / f"{analysis_id}.clean.txt"
        analysis_path = ANALYSIS_DIR / f"{analysis_id}.json"

        raw_path.write_text(transcript_raw, encoding="utf-8")
        clean_path.write_text(transcript_clean, encoding="utf-8")

        enriched = {
            **payload,
            "analysis_id": analysis_id,
            "timestamp": timestamp,
            "input_type": input_type,
            "transcript_paths": {
                "raw": str(raw_path),
                "clean": str(clean_path),
            },
        }

        analysis_path.write_text(json.dumps(enriched, ensure_ascii=False, indent=2), encoding="utf-8")

        return enriched
    except Exception as exc:  # pragma: no cover - defensive
        raise PersistenceError("Failed to persist analysis") from exc
