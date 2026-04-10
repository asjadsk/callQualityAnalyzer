# BPO Call Analysis System

## Project Overview
The BPO Call Analysis System is a lightweight, production-style FastAPI backend with a minimal React dashboard for internal review. It ingests audio or raw transcript text, performs rule-based analysis, scores call quality, persists artifacts to disk, and stores metadata in PostgreSQL. A simple evaluation harness helps validate rule quality as the system evolves.

## Problem Statement
BPO teams need consistent, explainable call quality checks without heavy infrastructure. This project delivers a transparent, rule-based pipeline to:
- Generate transcripts (from audio or text)
- Detect key behaviors (greeting, empathy, resolution, escalation, professionalism)
- Score calls with explainable rules
- Persist results for review and audit

## Architecture Overview
- **Backend**: FastAPI service with modular analysis pipeline
- **Persistence**: Files on disk for audio + transcripts, PostgreSQL for metadata
- **Frontend**: Vite + React dashboard to browse results
- **Evaluation**: Local JSON-based test cases + rule tests

## Backend Structure
```
app/
  api/                 # Routes
  core/                # Config
  db/                  # SQLAlchemy models + session
  services/            # Storage, transcription, analysis, scoring, insights
scripts/               # Eval + rule tests
```

## Frontend Structure
```
frontend/src/
  components/          # UI blocks
  pages/               # Dashboard
  services/            # API client
  types/               # Shared typings
  hooks/               # (Reserved)
```

## Key API Endpoints
- `POST /analyze-call` — upload audio via multipart/form-data
- `POST /analyze-transcript` — submit transcript JSON
- `GET /analyses` — list analysis metadata (supports filters + pagination)
- `GET /analysis/{analysis_id}` — detailed analysis view (merged DB + artifact)
- `POST /analysis/{analysis_id}/reprocess` — re-run pipeline, create new record
- `GET /analysis/{analysis_id}/export` — export full saved analysis JSON

## Analysis Pipeline
1. **Storage**: Save raw audio (if provided)
2. **Transcription**: Faster-Whisper (optional for audio)
3. **Cleaner**: Normalize whitespace + remove fillers
4. **Analyzer**: Rule-based detection (greeting, empathy, issue type, resolution, etc.)
5. **Scorer**: Weighted scoring + caps for short transcripts
6. **Insights**: Deterministic risk/summary/coaching layer (LLM optional)

## Evaluation Approach and Results
- `data/eval_cases.json` contains at least 20 labeled transcripts
- `scripts/run_eval.py` runs the pipeline and checks expected labels + score ranges
- `scripts/run_rules_tests.py` validates escalation + risk rules

Run eval:
```
python scripts/run_eval.py
python scripts/run_rules_tests.py
```

## Reprocessing & Versioning
- `POST /analysis/{analysis_id}/reprocess` loads the saved transcript
- It re-runs the **current** pipeline
- A **new** analysis record is created with a **new analysis_id**
- The new record links to the original via `source_analysis_id`
- Historical records are never overwritten

## Sample Analysis Response
```json
{
  "analysis_id": "4d02af617faf4c728cedf9bcdaa493ce",
  "timestamp": "2026-04-10T01:44:03.104629+00:00",
  "input_type": "text",
  "score": 75,
  "analysis": {
    "issue_type": "billing",
    "customer_sentiment": "positive",
    "resolution_quality": "complete",
    "escalation_detected": false
  },
  "score_breakdown": {
    "total": 75,
    "items": [
      {"rule": "base", "points": 50, "reason": "Base score for a completed call"}
    ]
  }
}
```

## Setup Instructions
### 1) Backend
Create a virtual environment and install dependencies:
```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2) PostgreSQL
Run Postgres (Docker):
```
docker run --name call-quality-postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_DB=call_quality \
  -p 5432:5432 \
  -d postgres:latest
```

Set env var:
```
export DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/call_quality"
```

If reprocessing is enabled, make sure the new DB column exists:
```
psql -h localhost -U postgres -d call_quality -c "ALTER TABLE analysis_records ADD COLUMN source_analysis_id VARCHAR;"
```

### 3) Run the API
```
uvicorn app.main:app --reload
```

### 4) Frontend
```
cd frontend
npm install
npm run dev
```

## Export Support
- `GET /analysis/{analysis_id}/export` returns the full analysis JSON (artifact if present)
- CSV export for filtered analyses is **planned** and can be added later

## Notes
- Raw audio and transcripts are stored under `data/`
- Metadata is stored in PostgreSQL
- Insights can be toggled via `LLM_ENABLED=true`

---
