import csv
import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import ANALYSIS_DIR, RAW_AUDIO_DIR
from app.db.database import get_db
from app.services.analysis_store import (
    AnalysisStoreError,
    create_analysis_record,
    get_analysis,
    list_analyses,
)
from app.services.analyzer import analyze_transcript as analyze_transcript_service
from app.services.cleaner import clean_transcript
from app.services.llm_insights import InsightsError, generate_insights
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
    insights: Optional[Dict[str, Any]] = None
    source_analysis_id: Optional[str] = None


class BatchAnalyzeItem(BaseModel):
    analysis_id: str
    score: int
    issue_type: Optional[str]
    customer_sentiment: Optional[str]
    risk_level: Optional[str]


class BatchAnalyzeReport(BaseModel):
    total_calls: int
    avg_score: float
    high_risk_calls: int
    issue_type_distribution: Dict[str, int]
    sentiment_distribution: Dict[str, int]
    items: List[BatchAnalyzeItem]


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


def _load_analysis_artifact(analysis_id: str) -> Optional[Dict[str, Any]]:
    path = ANALYSIS_DIR / f"{analysis_id}.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _load_transcript_text(path_value: Optional[str]) -> str:
    if not path_value:
        return ""
    try:
        return Path(path_value).read_text(encoding="utf-8")
    except Exception:
        return ""


def _update_distribution(dist: Dict[str, int], key: Optional[str]) -> None:
    label = key or "unknown"
    dist[label] = dist.get(label, 0) + 1


def _safe_avg(total: int, count: int) -> float:
    if count == 0:
        return 0.0
    return round(total / count, 2)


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
            source_analysis_id=None,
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
            source_analysis_id=None,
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
        record = get_analysis(db, analysis_id)
        artifact = _load_analysis_artifact(analysis_id)

        response: Dict[str, Any] = {**record}

        if artifact:
            response.update(
                {
                    "transcript": artifact.get("transcript"),
                    "transcript_clean": artifact.get("transcript_clean"),
                    "analysis": artifact.get("analysis"),
                    "score_breakdown": artifact.get("score_breakdown"),
                }
            )

        analysis_payload = response.get("analysis") or {}
        transcript_clean = response.get("transcript_clean") or ""
        score_value = response.get("score") or 0
        response["insights"] = generate_insights(transcript_clean, analysis_payload, score_value)

        return response
    except AnalysisStoreError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 500
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    except InsightsError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=500, detail="Failed to load analysis") from exc


@router.post("/analysis/{analysis_id}/reprocess")
async def reprocess_analysis(analysis_id: str, db: Session = Depends(get_db)):
    try:
        record = get_analysis(db, analysis_id)
        raw_transcript = _load_transcript_text(record.get("raw_transcript_path"))
        if not raw_transcript:
            raise HTTPException(status_code=400, detail="Transcript not found for reprocess")

        analysis_payload = _run_analysis(raw_transcript)
        analysis_payload["source_analysis_id"] = analysis_id

        insights = generate_insights(
            analysis_payload["transcript_clean"],
            analysis_payload["analysis"],
            analysis_payload["score"],
        )
        analysis_payload["insights"] = insights

        response = persist_analysis(
            payload=analysis_payload,
            transcript_raw=analysis_payload["transcript"],
            transcript_clean=analysis_payload["transcript_clean"],
            input_type=record.get("input_type") or "text",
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
            source_analysis_id=analysis_id,
            raw_audio_path=record.get("raw_audio_path"),
            raw_transcript_path=response["transcript_paths"]["raw"],
            clean_transcript_path=response["transcript_paths"]["clean"],
        )

        return response
    except HTTPException:
        raise
    except (AnalysisStoreError, PersistenceError, ScoringError, InsightsError) as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=500, detail="Failed to reprocess analysis") from exc


@router.post("/batch-analyze", response_model=BatchAnalyzeReport)
async def batch_analyze(
    files: Optional[List[UploadFile]] = File(default=None),
    transcripts: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
):
    try:
        transcript_list: List[str] = []
        if transcripts:
            payload = json.loads(transcripts)
            if not isinstance(payload, list):
                raise HTTPException(status_code=400, detail="transcripts must be a JSON list")
            transcript_list = [str(item) for item in payload]

        items: List[BatchAnalyzeItem] = []
        issue_dist: Dict[str, int] = {}
        sentiment_dist: Dict[str, int] = {}
        total_score = 0
        high_risk = 0

        # Process transcript inputs
        for transcript in transcript_list:
            analysis_payload = _run_analysis(transcript)
            insights = generate_insights(
                analysis_payload["transcript_clean"],
                analysis_payload["analysis"],
                analysis_payload["score"],
            )
            analysis_payload["insights"] = insights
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
                source_analysis_id=None,
                raw_audio_path=None,
                raw_transcript_path=response["transcript_paths"]["raw"],
                clean_transcript_path=response["transcript_paths"]["clean"],
            )

            risk_level = insights["risk_flag"]["level"] if insights else None
            items.append(
                BatchAnalyzeItem(
                    analysis_id=response["analysis_id"],
                    score=response["score"],
                    issue_type=response["analysis"].get("issue_type"),
                    customer_sentiment=response["analysis"].get("customer_sentiment"),
                    risk_level=risk_level,
                )
            )

            total_score += response["score"]
            if risk_level == "high":
                high_risk += 1
            _update_distribution(issue_dist, response["analysis"].get("issue_type"))
            _update_distribution(
                sentiment_dist, response["analysis"].get("customer_sentiment")
            )

        # Process audio files
        if files:
            for file in files:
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
                insights = generate_insights(
                    analysis_payload["transcript_clean"],
                    analysis_payload["analysis"],
                    analysis_payload["score"],
                )
                payload_with_file["insights"] = insights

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
                    source_analysis_id=None,
                    raw_audio_path=str(saved_path),
                    raw_transcript_path=response["transcript_paths"]["raw"],
                    clean_transcript_path=response["transcript_paths"]["clean"],
                )

                risk_level = insights["risk_flag"]["level"] if insights else None
                items.append(
                    BatchAnalyzeItem(
                        analysis_id=response["analysis_id"],
                        score=response["score"],
                        issue_type=response["analysis"].get("issue_type"),
                        customer_sentiment=response["analysis"].get("customer_sentiment"),
                        risk_level=risk_level,
                    )
                )

                total_score += response["score"]
                if risk_level == "high":
                    high_risk += 1
                _update_distribution(issue_dist, response["analysis"].get("issue_type"))
                _update_distribution(
                    sentiment_dist, response["analysis"].get("customer_sentiment")
                )

        total_calls = len(items)
        report = BatchAnalyzeReport(
            total_calls=total_calls,
            avg_score=_safe_avg(total_score, total_calls),
            high_risk_calls=high_risk,
            issue_type_distribution=issue_dist,
            sentiment_distribution=sentiment_dist,
            items=items,
        )
        return report
    except HTTPException:
        raise
    except (StorageError, TranscriptionError, ScoringError, PersistenceError, InsightsError, AnalysisStoreError) as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=500, detail="Failed to batch analyze") from exc


@router.get("/analysis/{analysis_id}/export")
async def export_analysis(analysis_id: str, db: Session = Depends(get_db)):
    try:
        record = get_analysis(db, analysis_id)
        artifact = _load_analysis_artifact(analysis_id)
        if artifact:
            return artifact
        return record
    except AnalysisStoreError as exc:
        status_code = 404 if "not found" in str(exc).lower() else 500
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=500, detail="Failed to export analysis") from exc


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


@router.get("/analyses/export")
async def export_analyses_csv(
    issue_type: Optional[str] = Query(default=None),
    customer_sentiment: Optional[str] = Query(default=None),
    call_context_detected: Optional[bool] = Query(default=None),
    min_score: Optional[int] = Query(default=None, ge=0),
    limit: Optional[int] = Query(default=None, ge=1, le=5000),
    offset: Optional[int] = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    try:
        rows = list_analyses(
            db,
            issue_type=issue_type,
            customer_sentiment=customer_sentiment,
            call_context_detected=call_context_detected,
            min_score=min_score,
            limit=limit,
            offset=offset,
        )

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "analysis_id",
                "timestamp",
                "input_type",
                "score",
                "issue_type",
                "customer_sentiment",
                "call_context_detected",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    row.get("analysis_id"),
                    row.get("timestamp"),
                    row.get("input_type"),
                    row.get("score"),
                    row.get("issue_type"),
                    row.get("customer_sentiment"),
                    row.get("call_context_detected"),
                ]
            )

        return Response(content=output.getvalue(), media_type="text/csv")
    except AnalysisStoreError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=500, detail="Failed to export analyses") from exc
