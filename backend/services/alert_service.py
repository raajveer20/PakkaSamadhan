from typing import List, Dict, Any
import numpy as np
import pandas as pd


def detect_early_warning_alerts(
    df: pd.DataFrame,
    cluster_meta: Dict[int, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Detects rising complaint clusters using weekly volume baseline vs. recent 2-week average.
    Computes z-score and percentage surge.
    """
    if df.empty:
        return []

    df = df.copy()
    # Align all dates to Monday week starts
    max_date = df["date_filed_dt"].max()
    df["week_start"] = df["date_filed_dt"].dt.to_period("W-SUN").apply(lambda p: p.start_time)
    all_weeks = pd.date_range(df["week_start"].min(), df["week_start"].max(), freq="W-MON")

    # Exclude trailing partial week (< 5 days) from surge average so mid-week end dates don't dilute velocity
    if len(all_weeks) >= 7 and (max_date - all_weeks[-1]).days < 4:
        eval_weeks = all_weeks[:-1]
    else:
        eval_weeks = all_weeks

    if len(eval_weeks) < 6:
        return []

    alerts: List[Dict[str, Any]] = []
    for cid, g in df.groupby("cluster_id"):
        cid = int(cid)
        counts_by_week = g.groupby("week_start").size().reindex(eval_weeks, fill_value=0)
        values = counts_by_week.values.astype(float)

        if len(values) < 6 or values.sum() < 15:
            continue

        # Compare last 2 complete/latest weeks vs prior baseline weeks
        recent_slice = values[-2:]
        baseline_slice = values[:-2]
        recent_avg = float(np.mean(recent_slice))
        recent_latest = int(values[-1])
        baseline_avg = float(np.mean(baseline_slice))
        baseline_std = float(np.std(baseline_slice))

        if baseline_avg <= 0.1:
            continue

        z_score = round((recent_avg - baseline_avg) / max(baseline_std, 1.0), 2)
        pct_increase = round(((recent_avg - baseline_avg) / baseline_avg) * 100.0, 1)

        if z_score < 1.3 and pct_increase < 75.0:
            continue

        if z_score >= 2.3 or pct_increase >= 120.0:
            severity = "high"
        elif z_score >= 1.5 or pct_increase >= 75.0:
            severity = "medium"
        else:
            severity = "low"

        meta = cluster_meta.get(cid, {})
        top_wards = g["ward"].value_counts().head(3).index.tolist()
        top_dept = g["department"].value_counts().index[0] if not g.empty else "General"

        # Last 12 complete weeks for chart visualization
        tail_weeks = eval_weeks[-12:]
        tail_vals = counts_by_week.loc[tail_weeks]
        weekly_series = [
            {
                "week": w.strftime("%b %d"),
                "count": int(v),
                "baseline": round(baseline_avg, 1),
            }
            for w, v in zip(tail_weeks, tail_vals, strict=True)
        ]

        issue_title = meta.get("issue_title") or meta.get("label") or f"Cluster {cid}"
        actions = meta.get("recommended_actions") or []
        rec_action = actions[0] if actions else f"Dispatch preventive field inspection to {', '.join(top_wards)}."

        alerts.append(
            {
                "id": f"ALT-{cid:03d}",
                "cluster_id": cid,
                "cluster_label": meta.get("label", f"Cluster {cid}"),
                "issue_title": issue_title,
                "severity": severity,
                "z_score": z_score,
                "current_weekly_volume": int(round(recent_avg)),
                "baseline_weekly_avg": round(baseline_avg, 1),
                "pct_increase": pct_increase,
                "affected_wards": top_wards,
                "department": top_dept,
                "summary": (
                    f"Weekly volume surged +{pct_increase}% above 12-month baseline "
                    f"({recent_avg:.1f}/wk vs {baseline_avg:.1f}/wk avg, z={z_score}, latest week={recent_latest})."
                ),
                "recommended_action": rec_action,
                "weekly_series": weekly_series,
            }
        )

    sev_rank = {"high": 0, "medium": 1, "low": 2}
    alerts.sort(key=lambda a: (sev_rank.get(a["severity"], 3), -a["z_score"]))
    return alerts

