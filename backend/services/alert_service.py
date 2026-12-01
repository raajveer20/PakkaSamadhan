from typing import Dict, List, Optional
import numpy as np
import pandas as pd

from app.domain_types import AlertDict, ClusterAnalysis, WeeklySeriesPoint


def _build_alert_payload(
    cid: int,
    g: pd.DataFrame,
    counts_by_week: pd.Series,
    eval_weeks: pd.DatetimeIndex,
    meta: ClusterAnalysis,
    recent_avg: float,
    baseline_avg: float,
    z_score: float,
    pct_increase: float,
) -> AlertDict:
    severity = "high" if (z_score >= 2.3 or pct_increase >= 120.0) else (
        "medium" if (z_score >= 1.5 or pct_increase >= 75.0) else "low"
    )
    top_wards = g["ward"].value_counts().head(3).index.tolist()
    top_dept = g["department"].value_counts().index[0] if not g.empty else "General"
    tail_weeks = eval_weeks[-12:]
    weekly_series: List[WeeklySeriesPoint] = [
        {"week": w.strftime("%b %d"), "count": int(v), "baseline": round(baseline_avg, 1)}
        for w, v in zip(tail_weeks, counts_by_week.loc[tail_weeks], strict=True)
    ]
    actions = meta.get("recommended_actions") or []
    return {
        "id": f"ALT-{cid:03d}",
        "cluster_id": cid,
        "cluster_label": meta.get("label", f"Cluster {cid}"),
        "issue_title": meta.get("issue_title") or meta.get("label") or f"Cluster {cid}",
        "severity": severity,
        "z_score": z_score,
        "current_weekly_volume": int(round(recent_avg)),
        "baseline_weekly_avg": round(baseline_avg, 1),
        "pct_increase": pct_increase,
        "affected_wards": top_wards,
        "department": str(top_dept),
        "summary": (
            f"Weekly volume surged +{pct_increase}% above 12-month baseline "
            f"({recent_avg:.1f}/wk vs {baseline_avg:.1f}/wk avg, z={z_score}, latest week={int(counts_by_week.iloc[-1])})."
        ),
        "recommended_action": actions[0] if actions else f"Dispatch preventive field inspection to {', '.join(top_wards)}.",
        "weekly_series": weekly_series,
    }


def _evaluate_cluster_alert(
    cid: int,
    g: pd.DataFrame,
    eval_weeks: pd.DatetimeIndex,
    meta: ClusterAnalysis,
) -> Optional[AlertDict]:
    counts_by_week = g.groupby("week_start").size().reindex(eval_weeks, fill_value=0)
    values = counts_by_week.values.astype(float)
    if len(values) < 6 or values.sum() < 15:
        return None

    recent_avg = float(np.mean(values[-2:]))
    baseline_avg = float(np.mean(values[:-2]))
    if baseline_avg <= 0.1:
        return None

    z_score = round((recent_avg - baseline_avg) / max(float(np.std(values[:-2])), 1.0), 2)
    pct_increase = round(((recent_avg - baseline_avg) / baseline_avg) * 100.0, 1)
    if z_score < 1.3 and pct_increase < 75.0:
        return None

    return _build_alert_payload(cid, g, counts_by_week, eval_weeks, meta, recent_avg, baseline_avg, z_score, pct_increase)


def detect_early_warning_alerts(
    df: pd.DataFrame,
    cluster_meta: Dict[int, ClusterAnalysis],
) -> List[AlertDict]:
    """Detect rising complaint clusters using weekly baseline z-scores and surge percentages."""
    if df.empty:
        return []

    df = df.copy()
    max_date = df["date_filed_dt"].max()
    df["week_start"] = df["date_filed_dt"].dt.to_period("W-SUN").apply(lambda p: p.start_time)
    all_weeks = pd.date_range(df["week_start"].min(), df["week_start"].max(), freq="W-MON")

    eval_weeks = all_weeks[:-1] if len(all_weeks) >= 7 and (max_date - all_weeks[-1]).days < 4 else all_weeks
    if len(eval_weeks) < 6:
        return []

    alerts: List[AlertDict] = []
    for cid, g in df.groupby("cluster_id"):
        alert = _evaluate_cluster_alert(int(cid), g, eval_weeks, cluster_meta.get(int(cid), {}))
        if alert is not None:
            alerts.append(alert)

    sev_rank = {"high": 0, "medium": 1, "low": 2}
    alerts.sort(key=lambda a: (sev_rank.get(a["severity"], 3), -a["z_score"]))
    return alerts
