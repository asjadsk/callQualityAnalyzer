from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AnalysisRecord


class AnalysisStoreError(RuntimeError):
    pass


def _to_timestamp(value: Optional[str]) -> datetime:
    if value:
        return datetime.fromisoformat(value)
    return datetime.now(timezone.utc)


def _record_to_dict(record: AnalysisRecord) -> Dict[str, Any]:
    return {
        "analysis_id": record.analysis_id,
        "timestamp": record.created_at.isoformat(),
        "input_type": record.input_type,
        "score": record.score,
        "score_note": record.score_note,
        "issue_type": record.issue_type,
        "customer_sentiment": record.customer_sentiment,
        "call_context_detected": record.call_context_detected,
        "source_analysis_id": record.source_analysis_id,
        "raw_audio_path": record.raw_audio_path,
        "raw_transcript_path": record.raw_transcript_path,
        "clean_transcript_path": record.clean_transcript_path,
    }


def create_analysis_record(
    db: Session,
    analysis_id: str,
    timestamp: Optional[str],
    input_type: str,
    score: int,
    score_note: Optional[str],
    issue_type: Optional[str],
    customer_sentiment: Optional[str],
    call_context_detected: Optional[bool],
    source_analysis_id: Optional[str],
    raw_audio_path: Optional[str],
    raw_transcript_path: str,
    clean_transcript_path: str,
) -> AnalysisRecord:
    try:
        record = AnalysisRecord(
            analysis_id=analysis_id,
            created_at=_to_timestamp(timestamp),
            input_type=input_type,
            score=score,
            score_note=score_note,
            issue_type=issue_type,
            customer_sentiment=customer_sentiment,
            call_context_detected=call_context_detected,
            source_analysis_id=source_analysis_id,
            raw_audio_path=raw_audio_path,
            raw_transcript_path=raw_transcript_path,
            clean_transcript_path=clean_transcript_path,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record
    except Exception as exc:  # pragma: no cover - defensive
        db.rollback()
        raise AnalysisStoreError("Failed to store analysis metadata") from exc


def get_analysis(db: Session, analysis_id: str) -> Dict[str, Any]:
    try:
        record = db.get(AnalysisRecord, analysis_id)
        if not record:
            raise AnalysisStoreError("Analysis not found")
        return _record_to_dict(record)
    except AnalysisStoreError:
        raise
    except Exception as exc:  # pragma: no cover - defensive
        raise AnalysisStoreError("Failed to load analysis") from exc


def list_analyses(
    db: Session,
    issue_type: Optional[str] = None,
    customer_sentiment: Optional[str] = None,
    call_context_detected: Optional[bool] = None,
    min_score: Optional[int] = None,
    limit: Optional[int] = None,
    offset: Optional[int] = None,
) -> List[Dict[str, Any]]:
    try:
        stmt = select(AnalysisRecord)

        if issue_type is not None:
            stmt = stmt.where(AnalysisRecord.issue_type == issue_type)
        if customer_sentiment is not None:
            stmt = stmt.where(AnalysisRecord.customer_sentiment == customer_sentiment)
        if call_context_detected is not None:
            stmt = stmt.where(AnalysisRecord.call_context_detected == call_context_detected)
        if min_score is not None:
            stmt = stmt.where(AnalysisRecord.score >= min_score)

        stmt = stmt.order_by(AnalysisRecord.created_at.desc())

        if offset is not None:
            stmt = stmt.offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)

        records = db.execute(stmt).scalars().all()
        return [
            {
                "analysis_id": record.analysis_id,
                "timestamp": record.created_at.isoformat(),
                "input_type": record.input_type,
                "score": record.score,
                "issue_type": record.issue_type,
                "customer_sentiment": record.customer_sentiment,
                "call_context_detected": record.call_context_detected,
            }
            for record in records
        ]
    except Exception as exc:  # pragma: no cover - defensive
        raise AnalysisStoreError("Failed to list analyses") from exc
