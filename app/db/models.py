from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class AnalysisRecord(Base):
    __tablename__ = "analysis_records"

    analysis_id: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    input_type: Mapped[str] = mapped_column(String, nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    score_note: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    issue_type: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    customer_sentiment: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    call_context_detected: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    source_analysis_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    raw_audio_path: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    raw_transcript_path: Mapped[str] = mapped_column(String, nullable=False)
    clean_transcript_path: Mapped[str] = mapped_column(String, nullable=False)

    @staticmethod
    def now() -> datetime:
        return datetime.now(timezone.utc)
