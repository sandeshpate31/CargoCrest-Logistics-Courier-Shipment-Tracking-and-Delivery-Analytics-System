"""Configuration loader using pathlib and environment variables."""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(dotenv_path: Path) -> None:
        if dotenv_path.exists():
            for line in dotenv_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip())

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Application settings resolved cleanly via pathlib."""

    BASE_DIR: Path = BASE_DIR
    DB_PATH: Path = BASE_DIR / os.getenv("DB_PATH", "data/cargocrest.db")
    SCHEMA_PATH: Path = BASE_DIR / "sql" / "schema.sql"
    ANALYTICS_SQL_PATH: Path = BASE_DIR / "sql" / "analytics.sql"
    RAW_SHIPMENTS_CSV: Path = BASE_DIR / os.getenv("RAW_SHIPMENTS_CSV", "data/raw_shipments.csv")
    CLEAN_SHIPMENTS_CSV: Path = BASE_DIR / os.getenv(
        "CLEAN_SHIPMENTS_CSV", "data/cleaned_shipments.csv"
    )
    LOG_DIR: Path = BASE_DIR / os.getenv("LOG_DIR", "logs")
    OPEN_METEO_URL: str = os.getenv(
        "OPEN_METEO_URL", "https://api.open-meteo.com/v1/forecast"
    )
    DELHI_LAT: float = float(os.getenv("DELHI_LAT", "28.6139"))
    DELHI_LON: float = float(os.getenv("DELHI_LON", "77.2090"))
    USE_OFFLINE_WEATHER_FALLBACK: bool = (
        os.getenv("USE_OFFLINE_WEATHER_FALLBACK", "true").lower() == "true"
    )
