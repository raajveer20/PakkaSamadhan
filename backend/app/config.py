import os
from pathlib import Path
import secrets
from typing import List
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


def _load_or_create_anon_salt(cache_dir: Path) -> str:
    env_salt = os.getenv("ANON_SALT", "").strip()
    if env_salt:
        return env_salt
    cache_dir.mkdir(parents=True, exist_ok=True)
    salt_file = cache_dir / ".anon_salt"
    if salt_file.exists():
        stored = salt_file.read_text(encoding="utf-8").strip()
        if stored:
            return stored
    generated = secrets.token_hex(16)
    salt_file.write_text(generated, encoding="utf-8")
    return generated


def _parse_allowed_origins() -> List[str]:
    raw = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000",
    )
    origins = [o.strip() for o in raw.split(",") if o.strip()]
    render_url = os.getenv("RENDER_EXTERNAL_URL", "").strip().rstrip("/")
    if render_url and render_url not in origins:
        origins.append(render_url)
    return origins


class Settings:
    """Centralized configuration and operational constants for PakkaSamadhan."""

    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2").strip() or "all-MiniLM-L6-v2"
    REPEAT_WINDOW_DAYS: int = int(os.getenv("REPEAT_WINDOW_DAYS", "30"))

    DATA_PATH: Path = BACKEND_DIR / os.getenv("DATA_PATH", "data/complaints_seed.csv")
    ACTIVE_DATA_PATH: Path = BACKEND_DIR / "data/active_complaints.csv"
    CACHE_DIR: Path = BACKEND_DIR / os.getenv("CACHE_DIR", "data/cache")

    # Security & upload constraints
    ALLOWED_ORIGINS: List[str] = _parse_allowed_origins()
    MAX_UPLOAD_BYTES: int = 5 * 1024 * 1024  # 5 MB
    MAX_UPLOAD_ROWS: int = 10_000
    MAX_COMPLAINT_TEXT_LEN: int = 2000
    ALLOWED_UPLOAD_EXTENSIONS = {".csv"}
    ALLOWED_UPLOAD_MIME_TYPES = {
        "text/csv",
        "application/csv",
        "application/vnd.ms-excel",
        "text/plain",
        "application/octet-stream",
        "",
    }
    ANON_SALT: str = _load_or_create_anon_salt(BACKEND_DIR / os.getenv("CACHE_DIR", "data/cache"))

    # Rate limits (requests per 60s sliding window)
    RATE_LIMIT_ENABLED: bool = os.getenv("RATE_LIMIT_ENABLED", "true").lower() != "false"
    RATE_LIMIT_WINDOW_SEC: int = 60
    RATE_LIMIT_READ_PER_MIN: int = int(os.getenv("RATE_LIMIT_READ_PER_MIN", "120"))
    RATE_LIMIT_TRIAGE_PER_MIN: int = int(os.getenv("RATE_LIMIT_TRIAGE_PER_MIN", "30"))
    RATE_LIMIT_MUTATION_PER_MIN: int = int(os.getenv("RATE_LIMIT_MUTATION_PER_MIN", "10"))

    # Shallow closure phrases (case-insensitive substring match)
    SHALLOW_REMARKS = [
        "issue resolved",
        "resolved",
        "closed",
        "done",
        "action taken",
        "attended",
        "rectified",
        "checked",
        "ok",
        "matter closed",
        "completed",
        "noted",
        "forwarded",
    ]


settings = Settings()
settings.CACHE_DIR.mkdir(parents=True, exist_ok=True)
