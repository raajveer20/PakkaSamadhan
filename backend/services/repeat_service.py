from collections import Counter
from typing import Dict, List, Any
import pandas as pd

from app.config import settings


def is_shallow_remark(remark: str, status: str) -> bool:
    if status == "open":
        return False
    cleaned = (remark or "").strip().lower().rstrip(".")
    if not cleaned:
        return True
    if cleaned in settings.SHALLOW_REMARKS:
        return True
    if len(cleaned) < 22 and any(tok in cleaned for tok in ["resolved", "closed", "done", "ok", "attended", "forwarded"]):
        return True
    return False


def detect_repeats_and_quality(df: pd.DataFrame) -> pd.DataFrame:
    """
    Adds:
      - is_repeat (bool)
      - repeat_reasons (list[str])
      - is_shallow_closure (bool)
      - resolution_days (float | None)
    """
    df = df.copy()
    window = settings.REPEAT_WINDOW_DAYS

    # Build lookup for same-citizen repeat within N days in same cluster or ward+category
    df = df.sort_values("date_filed_dt").reset_index(drop=True)
    reasons_list: List[List[str]] = [[] for _ in range(len(df))]

    # Group by (citizen_id, cluster_id)
    citizen_cluster_indices: Dict[tuple, List[int]] = {}
    citizen_ward_cat_indices: Dict[tuple, List[int]] = {}

    for idx, row in df.iterrows():
        cid = row["citizen_id"]
        if cid:
            citizen_cluster_indices.setdefault((cid, int(row["cluster_id"])), []).append(idx)
            citizen_ward_cat_indices.setdefault((cid, row["ward"], row["category"]), []).append(idx)

    citizen_window_repeat = set()
    for _, idxs in citizen_cluster_indices.items():
        if len(idxs) > 1:
            for i in range(1, len(idxs)):
                prev_dt = df.loc[idxs[i - 1], "date_filed_dt"]
                curr_dt = df.loc[idxs[i], "date_filed_dt"]
                if (curr_dt - prev_dt).days <= window:
                    citizen_window_repeat.add(idxs[i])

    for _, idxs in citizen_ward_cat_indices.items():
        if len(idxs) > 1:
            for i in range(1, len(idxs)):
                prev_dt = df.loc[idxs[i - 1], "date_filed_dt"]
                curr_dt = df.loc[idxs[i], "date_filed_dt"]
                if (curr_dt - prev_dt).days <= window:
                    citizen_window_repeat.add(idxs[i])

    is_repeat_col = []
    shallow_col = []
    res_days_col = []

    for idx, row in df.iterrows():
        reasons = []
        if row["status"] == "reopened":
            reasons.append("Ticket reopened after closure")
        if int(row["repeat_count"]) >= 1:
            reasons.append(f"Repeat count ({int(row['repeat_count'])})")
        if idx in citizen_window_repeat:
            reasons.append(f"Same citizen refiled within {window}d")

        is_rep = len(reasons) > 0
        is_repeat_col.append(is_rep)
        reasons_list[idx] = reasons

        shallow = is_shallow_remark(row["resolution_remark"], row["status"])
        shallow_col.append(shallow)

        if pd.notna(row["date_closed_dt"]) and pd.notna(row["date_filed_dt"]):
            days = max(0, (row["date_closed_dt"] - row["date_filed_dt"]).days)
            res_days_col.append(float(days))
        else:
            res_days_col.append(None)

    df["is_repeat"] = is_repeat_col
    df["repeat_reasons"] = reasons_list
    df["is_shallow_closure"] = shallow_col
    df["resolution_days"] = res_days_col
    return df


def compute_department_metrics(df: pd.DataFrame) -> List[Dict[str, Any]]:
    metrics = []
    for dept, g in df.groupby("department"):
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

        # Quality score out of 100: penalizes shallow closures and reopen rates
        quality_score = round(max(0.0, min(100.0, 100.0 - (0.55 * shallow_rate + 0.65 * reopen_rate))), 1)

        valid_days = g["resolution_days"].dropna()
        avg_days = round(float(valid_days.mean()), 1) if len(valid_days) > 0 else 0.0

        shallow_remarks = g[g["is_shallow_closure"]]["resolution_remark"].tolist()
        remark_counts = Counter([r if r else "(empty remark)" for r in shallow_remarks])
        top_shallow = [{"remark": k, "count": v} for k, v in remark_counts.most_common(4)]

        if quality_score >= 65:
            tier = "high"
        elif quality_score >= 42:
            tier = "medium"
        else:
            tier = "low"

        metrics.append(
            {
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
                "top_shallow_remarks": top_shallow,
                "quality_tier": tier,
            }
        )

    metrics.sort(key=lambda x: x["closure_quality_score"])
    return metrics

