import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


class Settings:
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2").strip() or "all-MiniLM-L6-v2"
    REPEAT_WINDOW_DAYS: int = int(os.getenv("REPEAT_WINDOW_DAYS", "30"))

    DATA_PATH: Path = BACKEND_DIR / os.getenv("DATA_PATH", "data/complaints_seed.csv")
    ACTIVE_DATA_PATH: Path = BACKEND_DIR / "data/active_complaints.csv"
    CACHE_DIR: Path = BACKEND_DIR / os.getenv("CACHE_DIR", "data/cache")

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

