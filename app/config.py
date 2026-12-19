"""Central configuration. All settings come from environment variables (.env)."""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    google_api_key: str
    gemini_model: str
    embedding_model: str
    log_level: str
    weather_timeout: float
    data_dir: Path
    vectorstore_dir: Path
    logs_dir: Path
    collection_name: str = "destination_guides"


def get_settings() -> Settings:
    return Settings(
        google_api_key=os.getenv("GOOGLE_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
        embedding_model=os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        weather_timeout=float(os.getenv("WEATHER_TIMEOUT_SECONDS", "8")),
        data_dir=PROJECT_ROOT / "data",
        vectorstore_dir=PROJECT_ROOT / "vectorstore",
        logs_dir=PROJECT_ROOT / "logs",
    )