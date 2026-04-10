import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_AUDIO_DIR = BASE_DIR / "data" / "raw_audio"
ANALYSIS_DIR = BASE_DIR / "data" / "analysis"
TRANSCRIPTS_DIR = BASE_DIR / "data" / "transcripts"

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/call_quality",
)

WHISPER_MODEL_NAME = "base"
WHISPER_DEVICE = "cpu"
WHISPER_COMPUTE_TYPE = "int8"
