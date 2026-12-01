import hashlib
from pathlib import Path
import re
from typing import Tuple, Dict, Any
import pandas as pd

from app.config import settings
from scripts.seed_data import generate_dataset

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# Spatial layout for the 12 municipal wards (both Leaflet lat/lng and 3x4 ward grid)
WARD_GEO: Dict[str, Dict[str, Any]] = {
    "Ward 01": {"zone": "North Zone", "lat": 28.648, "lng": 77.185, "grid_row": 0, "grid_col": 0},
    "Ward 02": {"zone": "North Zone", "lat": 28.649, "lng": 77.210, "grid_row": 0, "grid_col": 1},
    "Ward 09": {"zone": "North Zone", "lat": 28.647, "lng": 77.235, "grid_row": 0, "grid_col": 2},
    "Ward 04": {"zone": "West Zone", "lat": 28.625, "lng": 77.175, "grid_row": 1, "grid_col": 0},
    "Ward 05": {"zone": "Central Zone", "lat": 28.624, "lng": 77.208, "grid_row": 1, "grid_col": 1},
    "Ward 03": {"zone": "East Zone", "lat": 28.626, "lng": 77.242, "grid_row": 1, "grid_col": 2},
    "Ward 07": {"zone": "West Zone", "lat": 28.602, "lng": 77.178, "grid_row": 2, "grid_col": 0},
    "Ward 08": {"zone": "Central Zone", "lat": 28.603, "lng": 77.211, "grid_row": 2, "grid_col": 1},
    "Ward 11": {"zone": "East Zone", "lat": 28.601, "lng": 77.244, "grid_row": 2, "grid_col": 2},
    "Ward 06": {"zone": "South Zone", "lat": 28.578, "lng": 77.190, "grid_row": 3, "grid_col": 0},
    "Ward 10": {"zone": "South Zone", "lat": 28.577, "lng": 77.218, "grid_row": 3, "grid_col": 1},
    "Ward 12": {"zone": "East Zone", "lat": 28.579, "lng": 77.246, "grid_row": 3, "grid_col": 2},
}


def mask_citizen_id(citizen_id: str) -> str:
    """Return a deterministic anonymized token for a citizen identifier."""
    cleaned = (citizen_id or "").strip()
    if not cleaned:
        return ""
    if cleaned.startswith("ANON-"):
        return cleaned
    digest = hashlib.sha256(f"{settings.ANON_SALT}:{cleaned}".encode("utf-8")).hexdigest()[:8]
    return f"ANON-{digest}"


def sanitize_cell_text(value: str, max_len: int = 2000) -> str:
    """Strip control characters, truncate length, and neutralize CSV formula prefixes."""
    cleaned = _CONTROL_CHAR_RE.sub("", str(value or "")).strip()
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len]
    if cleaned.startswith(("=", "+", "@")):
        cleaned = "'" + cleaned
    return cleaned


def get_ward_geo(ward_name: str, index: int = 0) -> Dict[str, Any]:
    """Look up ward spatial coordinates and grid position, with deterministic fallback."""
    if ward_name in WARD_GEO:
        return WARD_GEO[ward_name]
    row = index // 4
    col = index % 4
    return {
        "zone": "Municipal Zone",
        "lat": 28.64 - row * 0.022,
        "lng": 77.18 + col * 0.022,
        "grid_row": row,
        "grid_col": col,
    }


def get_active_csv_path(use_seed: bool = False) -> Path:
    """Return the active uploaded CSV path or seed CSV path (auto-generating seed if absent)."""
    if not use_seed and settings.ACTIVE_DATA_PATH.exists():
        return settings.ACTIVE_DATA_PATH
    if not settings.DATA_PATH.exists():
        generate_dataset(settings.DATA_PATH)
    return settings.DATA_PATH


def normalize_dataframe(df: pd.DataFrame, enforce_row_limit: bool = False) -> pd.DataFrame:
    """Validate required columns, sanitize text fields, anonymize citizen IDs, and parse dates."""
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    if "complaint_text" not in df.columns:
        for alt in ["text", "description", "grievance", "complaint", "details"]:
            if alt in df.columns:
                df["complaint_text"] = df[alt]
                break
    if "complaint_text" not in df.columns:
        raise ValueError("CSV must contain a 'complaint_text' column.")

    if enforce_row_limit and len(df) > settings.MAX_UPLOAD_ROWS:
        raise ValueError(f"CSV exceeds maximum supported row limit ({settings.MAX_UPLOAD_ROWS}).")

    n = len(df)
    if "id" not in df.columns:
        df["id"] = [f"GRV-{i:05d}" for i in range(1, n + 1)]
    if "category" not in df.columns:
        df["category"] = "General"
    if "ward" not in df.columns:
        df["ward"] = "Ward 01"
    if "department" not in df.columns:
        df["department"] = "General Administration"
    if "date_filed" not in df.columns:
        df["date_filed"] = pd.Timestamp.today().strftime("%Y-%m-%d")
    if "date_closed" not in df.columns:
        df["date_closed"] = ""
    if "status" not in df.columns:
        df["status"] = "open"
    if "resolution_remark" not in df.columns:
        df["resolution_remark"] = ""
    if "citizen_id" not in df.columns:
        df["citizen_id"] = [f"CIT-{i:04d}" for i in range(1, n + 1)]
    if "repeat_count" not in df.columns:
        df["repeat_count"] = 0

    df["complaint_text"] = df["complaint_text"].fillna("").astype(str).apply(
        lambda v: sanitize_cell_text(v, settings.MAX_COMPLAINT_TEXT_LEN)
    )
    df = df[df["complaint_text"] != ""].reset_index(drop=True)

    for col in ["id", "category", "ward", "department", "date_filed", "date_closed", "status", "resolution_remark"]:
        df[col] = df[col].fillna("").astype(str).apply(lambda v: sanitize_cell_text(v, 240))

    df["citizen_id"] = df["citizen_id"].fillna("").astype(str).apply(mask_citizen_id)
    df["status"] = df["status"].str.lower().replace({"": "open"})
    df["repeat_count"] = pd.to_numeric(df["repeat_count"], errors="coerce").fillna(0).astype(int)

    df["date_filed_dt"] = pd.to_datetime(df["date_filed"], errors="coerce")
    fallback_dt = pd.Timestamp("2026-06-01")
    df["date_filed_dt"] = df["date_filed_dt"].fillna(fallback_dt)
    df["date_filed"] = df["date_filed_dt"].dt.strftime("%Y-%m-%d")

    df["date_closed_dt"] = pd.to_datetime(df["date_closed"], errors="coerce")
    return df


def load_complaints(use_seed: bool = False) -> Tuple[pd.DataFrame, str]:
    """Load and normalize the active or seeded grievance CSV."""
    path = get_active_csv_path(use_seed=use_seed)
    df = pd.read_csv(path)
    df = normalize_dataframe(df)
    return df, path.name
