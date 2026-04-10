from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import RAW_AUDIO_DIR
from app.db.database import get_db
from app.services.analysis_store import (
    AnalysisStoreError,
    create_analysis_record,
    get_analysis,
    list_analyses,
)
from app.services.analyzer import analyze_transcript as analyze_transcript_service
from app.services.cleaner import clean_transcript
from app.services.persistence import PersistenceError, persist_analysis
from app.services.scorer import ScoringError, score_call
from app.services.storage import StorageError, save_upload_file
from app.services.transcription import TranscriptionError, transcribe_audio

router = APIRouter()


class AnalyzeTranscriptRequest(BaseModel):
    transcript: str = Field(..., min_length=1, description="Call transcript text")


class AnalyzeTranscriptResponse(BaseModel):
    transcript: str
    transcript_clean: str
    analysis: Dict[str, Any]
    score: int
    score_note: Optional[str]
    score_breakdown: Dict[str, Any]
    analysis_id: str
    timestamp: str
    input_type: str
    transcript_paths: Dict[str, str]


class AnalysisSummary(BaseModel):
    analysis_id: str
    timestamp: str
    input_type: str
    score: int
    issue_type: Optional[str]
    customer_sentiment: Optional[str]
    call_context_detected: Optional[bool]


def _run_analysis(transcript: str) -> Dict[str, Any]:
    cleaned_transcript = clean_transcript(transcript)
    analysis = analyze_transcript_service(cleaned_transcript)
    scoring = score_call(cleaned_transcript, analysis)
    return {
        "transcript": transcript,
        "transcript_clean": cleaned_transcript,
        "analysis": analysis,
        "score": scoring["score"],
        "score_note": scoring["score_note"],
        "score_breakdown": scoring["score_breakdown"],
    }


@router.post("/analyze-call")
async def analyze_call(file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        saved_path = save_upload_file(file, RAW_AUDIO_DIR)
        transcript = transcribe_audio(saved_path)
        analysis_payload = _run_analysis(transcript)
        payload_with_file = {
            **analysis_payload,
            "file": {
                "original_filename": file.filename,
                "content_type": file.content_type,
                "saved_filename": saved_path.name,
                "saved_path": str(saved_path),
                "size_bytes": saved_path.stat().st_size,
            },
        }
        response = persist_analysis(
            payload=payload_with_file,
            transcript_raw=analysis_payload["transcript"],
            transcript_clean=analysis_payload["transcript_clean"],
            input_type="audio",
        )
        create_analysis_record(
            db=db,
            analysis_id=response["analysis_id"],
            timestamp=response["timestamp"],
            input_type=response["input_type"],
            score=response["score"],
            score_note=response.get("score_note"),
            issue_type=response["analysis"].get("issue_type"),
            customer_sentiment=response["analysis"].get("customer_sentiment"),
            call_context_detected=response["analysis"].get("call_context_detected"),
            raw_audio_path=str(saved_path),
            raw_transcript_path=response["transcript_paths"]["raw"],
            clean_transcript_path=response["transcript_paths"]["clean"],
        )
    except (StorageError, TranscriptionError, ScoringError, PersistenceError, AnalysisStoreError) as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=500, detail="Analysis failed") from exc
    return response


@router.post("/analyze-transcript", response_model=AnalyzeTranscriptResponse)
async def analyze_transcript(payload: AnalyzeTranscriptRequest, db: Session = Depends(get_db)):
    try:
        analysis_payload = _run_analysis(payload.transcript)
        response = persist_analysis(
            payload=analysis_payload,
            transcript_raw=analysis_payload["transcript"],
            transcript_clean=analysis_payload["transcript_clean"],
            input_type="text",
        )
        create_analysis_record(
            db=db,
            analysis_id=response["analysis_id"],
            timestamp=response["timestamp"],
            input_type=response["input_type"],
            score=response["score"],
            score_note=response.get("score_note"),
            issue_type=response["analysis"].get("issue_type"),
            customer_sentiment=response["analysis"].get("customer_sentiment"),
            call_context_detected=response["analysis"].get("call_context_detected"),
            raw_audio_path=None,
            raw_transcript_path=response["transcript_paths"]["raw"],
            clean_transcript_path=response["transcript_paths"]["clean"],
        )
        return response
    except (ScoringError, PersistenceError, AnalysisStoreError) as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=500, detail="Analysis failed") from exc


@router.get("/analysis/{analysis_id}")
async def fetch_analysis(analysis_id: str, db: Session = Depends(get_db)):
    try:
        return get_analysis(db, analysis_id)
    except AnalysisStoreError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 500
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=500, detail="Failed to load analysis") from exc


@router.get("/analyses", response_model=list[AnalysisSummary])
async def fetch_analyses(
    issue_type: Optional[str] = Query(default=None),
    customer_sentiment: Optional[str] = Query(default=None),
    call_context_detected: Optional[bool] = Query(default=None),
    min_score: Optional[int] = Query(default=None, ge=0),
    limit: Optional[int] = Query(default=50, ge=1, le=500),
    offset: Optional[int] = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    try:
        return list_analyses(
            db,
            issue_type=issue_type,
            customer_sentiment=customer_sentiment,
            call_context_detected=call_context_detected,
            min_score=min_score,
            limit=limit,
            offset=offset,
        )
    except AnalysisStoreError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=500, detail="Failed to list analyses") from exc
