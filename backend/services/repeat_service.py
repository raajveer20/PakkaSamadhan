from collections import Counter
from typing import Dict, List, Optional, Set, Tuple
import pandas as pd

from app.config import settings
from app.domain_types import DepartmentDict


def is_shallow_remark(remark: str, status: str) -> bool:
    """Return True if a settled ticket carries a missing or generic closure remark."""
    if status == "open":
        return False
    cleaned = (remark or "").strip().lower().rstrip(".")
    if not cleaned or cleaned in settings.SHALLOW_REMARKS:
        return True
    shallow_tokens = ("resolved", "closed", "done", "ok", "attended", "forwarded")
    return len(cleaned) < 22 and any(tok in cleaned for tok in shallow_tokens)


def _find_window_repeats(df: pd.DataFrame, window: int) -> Set[int]:
    cluster_groups: Dict[Tuple[str, int], List[int]] = {}
    ward_cat_groups: Dict[Tuple[str, str, str], List[int]] = {}

    for idx, row in df.iterrows():
        cid = row["citizen_id"]
        if cid:
            cluster_groups.setdefault((cid, int(row["cluster_id"])), []).append(idx)
            ward_cat_groups.setdefault((cid, row["ward"], row["category"]), []).append(idx)

    flagged: Set[int] = set()
    for groups in (cluster_groups, ward_cat_groups):
        for idxs in groups.values():
            for pos in range(1, len(idxs)):
                prev_dt = df.loc[idxs[pos - 1], "date_filed_dt"]
                curr_dt = df.loc[idxs[pos], "date_filed_dt"]
                if (curr_dt - prev_dt).days <= window:
                    flagged.add(idxs[pos])
    return flagged


def _build_repeat_reasons(row: pd.Series, in_window: bool, window: int) -> List[str]:
    reasons: List[str] = []
    if row["status"] == "reopened":
        reasons.append("Ticket reopened after closure")
    if int(row["repeat_count"]) >= 1:
        reasons.append(f"Repeat count ({int(row['repeat_count'])})")
    if in_window:
        reasons.append(f"Same citizen refiled within {window}d")
    return reasons


def detect_repeats_and_quality(df: pd.DataFrame) -> pd.DataFrame:
    """Flag repeat complaints, shallow closures, and compute resolution duration."""
    df = df.sort_values("date_filed_dt").reset_index(drop=True)
    window = settings.REPEAT_WINDOW_DAYS
    window_repeats = _find_window_repeats(df, window)

    reasons_list: List[List[str]] = []
    is_repeat_col: List[bool] = []
    shallow_col: List[bool] = []
    res_days_col: List[Optional[float]] = []

    for idx, row in df.iterrows():
        reasons = _build_repeat_reasons(row, idx in window_repeats, window)
        reasons_list.append(reasons)
        is_repeat_col.append(len(reasons) > 0)
        shallow_col.append(is_shallow_remark(row["resolution_remark"], row["status"]))

        if pd.notna(row["date_closed_dt"]) and pd.notna(row["date_filed_dt"]):
            res_days_col.append(float(max(0, (row["date_closed_dt"] - row["date_filed_dt"]).days)))
        else:
            res_days_col.append(None)

    df["is_repeat"] = is_repeat_col
    df["repeat_reasons"] = reasons_list
    df["is_shallow_closure"] = shallow_col
    df["resolution_days"] = res_days_col
    return df


def _score_department(dept: str, g: pd.DataFrame) -> DepartmentDict:
    total = len(g)
    open_count = int((g["status"] == "open").sum())
    closed_count = int((g["status"] == "closed").sum())
    reopened_count = int((g["status"] == "reopened").sum())
    settled_count = closed_count + reopened_count

    reopen_rate = round((reopened_count / settled_count) * 100, 1) if settled_count > 0 else 0.0
    repeat_count = int(g["is_repeat"].sum())
    repeat_rate = round((repeat_count / total) * 100, 1) if total > 0 else 0.0
    shallow_count = int(g["is_shallow_closure"].sum())
    shallow_rate = round((shallow_count / settled_count) * 100, 1) if settled_count > 0 else 0.0
    quality_score = round(max(0.0, min(100.0, 100.0 - (0.55 * shallow_rate + 0.65 * reopen_rate))), 1)

    valid_days = g["resolution_days"].dropna()
    avg_days = round(float(valid_days.mean()), 1) if len(valid_days) > 0 else 0.0
    remark_counts = Counter(
        [r if r else "(empty remark)" for r in g[g["is_shallow_closure"]]["resolution_remark"].tolist()]
    )
    tier = "high" if quality_score >= 65 else ("medium" if quality_score >= 42 else "low")

    return {
        "department": dept,
        "total_complaints": total,
        "open_count": open_count,
        "closed_count": closed_count,
        "reopened_count": reopened_count,
        "reopen_rate": reopen_rate,
        "repeat_count": repeat_count,
        "repeat_rate": repeat_rate,
        "shallow_closure_count": shallow_count,
        "shallow_closure_rate": shallow_rate,
        "closure_quality_score": quality_score,
        "avg_resolution_days": avg_days,
        "top_shallow_remarks": [{"remark": k, "count": v} for k, v in remark_counts.most_common(4)],
        "quality_tier": tier,
    }


def compute_department_metrics(df: pd.DataFrame) -> List[DepartmentDict]:
    """Compute reopen, shallow-closure, and overall closure quality metrics per department."""
    metrics = [_score_department(str(dept), g) for dept, g in df.groupby("department")]
    metrics.sort(key=lambda x: x["closure_quality_score"])
    return metrics
