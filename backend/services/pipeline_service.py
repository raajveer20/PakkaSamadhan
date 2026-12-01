import json
import logging
from pathlib import Path
import threading
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from app.config import settings
from app.domain_types import (
    AlertDict,
    CachePayload,
    ClusterAnalysis,
    ClusterDetailDict,
    ClusterListItemDict,
    ClusterMetricsDict,
    ComplaintSampleDict,
    DepartmentDict,
    HotspotsDict,
    MatrixCellDict,
    SimilarComplaintDict,
    SummaryDict,
    TrendPointDict,
    TriageResultDict,
    WardHotspotDict,
)
from services.alert_service import detect_early_warning_alerts
from services.data_service import get_ward_geo, load_complaints, mask_citizen_id
from services.nlp_service import cluster_complaints, embed_query, ensure_query_embedder_ready
from services.repeat_service import compute_department_metrics, detect_repeats_and_quality
from services.rootcause_service import analyze_cluster_root_causes

logger = logging.getLogger(__name__)
_state_lock = threading.RLock()


class AnalysisState:
    """In-memory state holding the active analyzed grievance dataset and aggregates."""

    def __init__(self) -> None:
        self.ready: bool = False
        self.df: Optional[pd.DataFrame] = None
        self.embeddings: Optional[np.ndarray] = None
        self.centroids: Optional[np.ndarray] = None
        self.embedding_mode: str = "all-MiniLM-L6-v2"
        self.llm_mode: str = "rule_based"
        self.dataset_name: str = "complaints_seed.csv"
        self.cluster_analyses: Dict[int, ClusterAnalysis] = {}
        self.alerts: List[AlertDict] = []
        self.departments: List[DepartmentDict] = []
        self.clusters_list: List[ClusterListItemDict] = []
        self.cluster_details: Dict[int, ClusterDetailDict] = {}
        self.summary: SummaryDict = {}  # type: ignore[assignment]
        self.hotspots: HotspotsDict = {}  # type: ignore[assignment]


state = AnalysisState()


def _cache_paths() -> Dict[str, Path]:
    cdir = settings.CACHE_DIR
    return {
        "meta": cdir / "analysis_cache.json",
        "df_csv": cdir / "complaints_processed.csv",
        "emb": cdir / "embeddings.npy",
        "cent": cdir / "centroids.npy",
    }


def _build_monthly_trend(df: pd.DataFrame) -> List[TrendPointDict]:
    tmp = df.copy()
    tmp["month"] = tmp["date_filed_dt"].dt.to_period("M")
    grouped = (
        tmp.groupby("month")
        .agg(total=("id", "count"), repeats=("is_repeat", "sum"), reopened=("status", lambda s: int((s == "reopened").sum())))
        .sort_index()
    )
    return [
        {"period": idx.strftime("%b %Y"), "total": int(row["total"]), "repeats": int(row["repeats"]), "reopened": int(row["reopened"])}
        for idx, row in grouped.iterrows()
    ]


def _build_weekly_timeline(g: pd.DataFrame, all_weeks: pd.DatetimeIndex) -> List[TrendPointDict]:
    tmp = g.copy()
    tmp["week_start"] = tmp["date_filed_dt"].dt.to_period("W-SUN").apply(lambda p: p.start_time)
    grouped = tmp.groupby("week_start").agg(
        total=("id", "count"), repeats=("is_repeat", "sum"), reopened=("status", lambda s: int((s == "reopened").sum()))
    )
    grouped = grouped.reindex(all_weeks, fill_value=0).tail(20)
    return [
        {"period": idx.strftime("%b %d"), "total": int(row["total"]), "repeats": int(row["repeats"]), "reopened": int(row["reopened"])}
        for idx, row in grouped.iterrows()
    ]


def _compute_cluster_metrics(
    cid: int,
    g: pd.DataFrame,
    analysis: ClusterAnalysis,
    alert_map: Dict[int, AlertDict],
) -> ClusterMetricsDict:
    settled = g[g["status"].isin(["closed", "reopened"])]
    reopened = int((g["status"] == "reopened").sum())
    repeat_count = int(g["is_repeat"].sum())
    repeat_rate = round((repeat_count / len(g)) * 100, 1) if len(g) > 0 else 0.0
    reopen_rate = round((reopened / len(settled)) * 100, 1) if len(settled) > 0 else 0.0
    shallow_rate = round((int(g["is_shallow_closure"].sum()) / len(settled)) * 100, 1) if len(settled) > 0 else 0.0

    if cid in alert_map and alert_map[cid]["severity"] == "high":
        severity, trend_direction = "high", "rising"
    elif cid in alert_map or repeat_rate >= 45 or reopen_rate >= 35:
        severity = "high" if (repeat_rate >= 50 or cid in alert_map) else "medium"
        trend_direction = "rising" if cid in alert_map else "persistent"
    else:
        severity = "medium" if repeat_rate >= 25 else "low"
        trend_direction = "stable"

    root_cause_text = analysis.get("root_cause", "")
    return {
        "id": cid,
        "label": analysis.get("label", f"Cluster {cid}"),
        "issue_title": analysis.get("issue_title", analysis.get("label", f"Cluster {cid}")),
        "category": g["category"].value_counts().index[0] if not g.empty else "General",
        "count": len(g),
        "repeat_count": repeat_count,
        "repeat_rate": repeat_rate,
        "reopen_rate": reopen_rate,
        "shallow_closure_rate": shallow_rate,
        "affected_wards": analysis.get("affected_wards") or g["ward"].value_counts().head(3).index.tolist(),
        "top_departments": g["department"].value_counts().head(2).index.tolist(),
        "confidence": analysis.get("confidence", "medium"),
        "severity": severity,
        "trend_direction": trend_direction,
        "root_cause": root_cause_text,
        "root_cause_preview": root_cause_text[:155].rstrip() + ("..." if len(root_cause_text) > 155 else ""),
    }


def _build_sample_complaints(
    df: pd.DataFrame,
    cid: int,
    embeddings: np.ndarray,
    centroids: np.ndarray,
    limit: int = 15,
) -> List[ComplaintSampleDict]:
    idx_mask = df.index[df["cluster_id"] == cid].to_numpy()
    sims = embeddings[idx_mask] @ centroids[cid]
    top_indices = idx_mask[np.argsort(-sims)[:limit]]
    return [
        {
            "id": str(df.loc[idx, "id"]),
            "complaint_text": str(df.loc[idx, "complaint_text"]),
            "category": str(df.loc[idx, "category"]),
            "ward": str(df.loc[idx, "ward"]),
            "department": str(df.loc[idx, "department"]),
            "date_filed": str(df.loc[idx, "date_filed"]),
            "date_closed": str(df.loc[idx, "date_closed"]) or None,
            "status": str(df.loc[idx, "status"]),
            "resolution_remark": str(df.loc[idx, "resolution_remark"]) or "(none)",
            "citizen_id": mask_citizen_id(str(df.loc[idx, "citizen_id"])),
            "repeat_count": int(df.loc[idx, "repeat_count"]),
            "is_repeat": bool(df.loc[idx, "is_repeat"]),
            "repeat_reasons": list(df.loc[idx, "repeat_reasons"]),
        }
        for idx in top_indices
    ]


def _build_clusters_and_details(
    df: pd.DataFrame,
    embeddings: np.ndarray,
    centroids: np.ndarray,
    cluster_analyses: Dict[int, ClusterAnalysis],
    alerts: List[AlertDict],
) -> Tuple[List[ClusterListItemDict], Dict[int, ClusterDetailDict]]:
    alert_map = {a["cluster_id"]: a for a in alerts}
    week_starts = df["date_filed_dt"].dt.to_period("W-SUN").apply(lambda p: p.start_time)
    all_weeks = pd.date_range(week_starts.min(), week_starts.max(), freq="W-MON")

    clusters_list: List[ClusterListItemDict] = []
    cluster_details: Dict[int, ClusterDetailDict] = {}

    for cid_raw in sorted(df["cluster_id"].unique()):
        cid = int(cid_raw)
        g = df[df["cluster_id"] == cid]
        analysis = cluster_analyses.get(cid, {})
        m = _compute_cluster_metrics(cid, g, analysis, alert_map)
        settled = g[g["status"].isin(["closed", "reopened"])]

        clusters_list.append({k: v for k, v in m.items() if k != "root_cause"})  # type: ignore[arg-type]
        ward_breakdown = sorted(
            [
                {"ward": str(w), "count": len(wg), "repeat_rate": round((int(wg["is_repeat"].sum()) / len(wg)) * 100, 1)}
                for w, wg in g.groupby("ward")
            ],
            key=lambda x: -int(x["count"]),
        )
        remarks = settled["resolution_remark"].replace("", "(empty)").value_counts().head(6)
        cluster_details[cid] = {
            "id": m["id"], "label": m["label"], "issue_title": m["issue_title"], "category": m["category"],
            "count": m["count"], "repeat_count": m["repeat_count"], "repeat_rate": m["repeat_rate"],
            "reopen_rate": m["reopen_rate"], "shallow_closure_rate": m["shallow_closure_rate"],
            "root_cause": m["root_cause"], "evidence": analysis.get("evidence", []),
            "confidence": m["confidence"], "severity": m["severity"], "affected_wards": m["affected_wards"],
            "top_departments": m["top_departments"],
            "recommended_actions": analysis.get("recommended_actions", []),
            "preventive_measures": analysis.get("preventive_measures", []),
            "timeline": _build_weekly_timeline(g, all_weeks),
            "ward_breakdown": ward_breakdown,
            "closure_remarks_breakdown": [{"remark": str(k), "count": int(v)} for k, v in remarks.items()],
            "sample_complaints": _build_sample_complaints(df, cid, embeddings, centroids),
        }

    clusters_list.sort(key=lambda x: -x["count"])
    return clusters_list, cluster_details


def _build_ward_hotspot(ward: str, idx: int, wg: pd.DataFrame, cluster_labels: Dict[int, str]) -> WardHotspotDict:
    geo = get_ward_geo(ward, idx)
    total = len(wg)
    rep = int(wg["is_repeat"].sum())
    rep_rate = round((rep / total) * 100, 1) if total > 0 else 0.0
    settled = wg[wg["status"].isin(["closed", "reopened"])]
    reop_rate = round((int((wg["status"] == "reopened").sum()) / len(settled)) * 100, 1) if len(settled) > 0 else 0.0
    top_cid = int(wg["cluster_id"].value_counts().index[0]) if not wg.empty else 0
    sev = "high" if (rep_rate >= 48 or total >= 160) else ("medium" if (rep_rate >= 30 or total >= 110) else "low")
    return {
        "ward": ward, "zone": geo["zone"], "lat": geo["lat"], "lng": geo["lng"],
        "grid_row": geo["grid_row"], "grid_col": geo["grid_col"],
        "total_complaints": total, "repeat_complaints": rep, "repeat_rate": rep_rate, "reopen_rate": reop_rate,
        "top_category": str(wg["category"].value_counts().index[0]) if not wg.empty else "General",
        "top_cluster_id": top_cid, "top_cluster_label": cluster_labels.get(top_cid, f"Cluster {top_cid}"), "severity": sev,
    }


def _build_hotspots(df: pd.DataFrame, cluster_labels: Dict[int, str]) -> HotspotsDict:
    wards_sorted = sorted(df["ward"].unique().tolist())
    categories_sorted = sorted(df["category"].unique().tolist())
    ward_items = [
        _build_ward_hotspot(str(ward), idx, df[df["ward"] == ward], cluster_labels)
        for idx, ward in enumerate(wards_sorted)
    ]
    matrix: List[MatrixCellDict] = []
    for ward in wards_sorted:
        for cat in categories_sorted:
            cell_g = df[(df["ward"] == ward) & (df["category"] == cat)]
            cnt = len(cell_g)
            rep = int(cell_g["is_repeat"].sum()) if cnt > 0 else 0
            matrix.append({
                "ward": str(ward), "category": str(cat), "count": cnt,
                "repeat_count": rep, "repeat_rate": round((rep / cnt) * 100, 1) if cnt > 0 else 0.0,
            })
    return {"wards": ward_items, "categories": [str(c) for c in categories_sorted], "matrix": matrix}


def _build_summary(
    df: pd.DataFrame,
    clusters_list: List[ClusterListItemDict],
    alerts: List[AlertDict],
    departments: List[DepartmentDict],
    llm_mode: str,
    emb_mode: str,
    dataset_name: str,
) -> SummaryDict:
    total = len(df)
    repeat_complaints = int(df["is_repeat"].sum())
    settled = df[df["status"].isin(["closed", "reopened"])]
    reopened_count = int((df["status"] == "reopened").sum())
    avg_quality = round(sum(d["closure_quality_score"] for d in departments) / len(departments), 1) if departments else 0.0
    return {
        "total_complaints": total,
        "repeat_complaints": repeat_complaints,
        "repeat_rate": round((repeat_complaints / total) * 100, 1) if total > 0 else 0.0,
        "recurring_issues_count": len(clusters_list),
        "open_alerts_count": len(alerts),
        "reopened_count": reopened_count,
        "reopen_rate": round((reopened_count / len(settled)) * 100, 1) if len(settled) > 0 else 0.0,
        "avg_closure_quality": avg_quality,
        "llm_mode": llm_mode,
        "embedding_mode": emb_mode,
        "dataset_name": dataset_name,
        "top_clusters": [
            {
                "id": c["id"], "label": c["label"], "issue_title": c["issue_title"], "count": c["count"],
                "repeat_rate": c["repeat_rate"], "reopen_rate": c["reopen_rate"], "severity": c["severity"],
            }
            for c in clusters_list[:5]
        ],
        "trend": _build_monthly_trend(df),
    }


def run_full_pipeline(use_seed: bool = False) -> AnalysisState:
    """Run ingestion, embedding, clustering, repeat audit, root-cause synthesis, and caching."""
    with _state_lock:
        df, dataset_name = load_complaints(use_seed=use_seed)
        df, embeddings, centroids, cluster_labels, emb_mode = cluster_complaints(df)
        df = detect_repeats_and_quality(df)
        cluster_analyses, llm_mode = analyze_cluster_root_causes(df, cluster_labels)
        alerts = detect_early_warning_alerts(df, cluster_analyses)
        departments = compute_department_metrics(df)
        clusters_list, cluster_details = _build_clusters_and_details(df, embeddings, centroids, cluster_analyses, alerts)

        state.df = df
        state.embeddings = embeddings
        state.centroids = centroids
        state.embedding_mode = emb_mode
        state.llm_mode = llm_mode
        state.dataset_name = dataset_name
        state.cluster_analyses = cluster_analyses
        state.alerts = alerts
        state.departments = departments
        state.clusters_list = clusters_list
        state.cluster_details = cluster_details
        state.hotspots = _build_hotspots(df, cluster_labels)
        state.summary = _build_summary(df, clusters_list, alerts, departments, llm_mode, emb_mode, dataset_name)
        state.ready = True
        save_cache()
        return state


def save_cache() -> None:
    """Persist processed dataset, embeddings, centroids, and summary JSON to disk."""
    with _state_lock:
        if not state.ready or state.df is None:
            return
        paths = _cache_paths()
        paths["meta"].parent.mkdir(parents=True, exist_ok=True)
        df_to_save = state.df.copy()
        df_to_save["repeat_reasons"] = df_to_save["repeat_reasons"].apply(json.dumps)
        df_to_save.drop(columns=["date_filed_dt", "date_closed_dt"], errors="ignore").to_csv(paths["df_csv"], index=False)
        np.save(paths["emb"], state.embeddings)
        np.save(paths["cent"], state.centroids)
        payload: CachePayload = {
            "embedding_mode": state.embedding_mode, "llm_mode": state.llm_mode, "dataset_name": state.dataset_name,
            "cluster_analyses": {str(k): v for k, v in state.cluster_analyses.items()},
            "alerts": state.alerts, "departments": state.departments, "clusters_list": state.clusters_list,
            "cluster_details": {str(k): v for k, v in state.cluster_details.items()},
            "summary": state.summary, "hotspots": state.hotspots,
        }
        paths["meta"].write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_or_build_cache() -> AnalysisState:
    """Load precomputed analysis artifacts from disk or run the full pipeline."""
    with _state_lock:
        paths = _cache_paths()
        if all(paths[k].exists() for k in ("meta", "df_csv", "emb", "cent")):
            try:
                payload = json.loads(paths["meta"].read_text(encoding="utf-8"))
                df = pd.read_csv(paths["df_csv"])
                for col in ("complaint_text", "resolution_remark", "date_closed"):
                    df[col] = df[col].fillna("").astype(str)
                df["citizen_id"] = df["citizen_id"].fillna("").astype(str).apply(mask_citizen_id)
                df["repeat_reasons"] = df["repeat_reasons"].apply(lambda x: json.loads(x) if isinstance(x, str) else [])
                df["date_filed_dt"] = pd.to_datetime(df["date_filed"], errors="coerce")
                df["date_closed_dt"] = pd.to_datetime(df["date_closed"], errors="coerce")

                details = {int(k): v for k, v in payload["cluster_details"].items()}
                for det in details.values():
                    for sample in det.get("sample_complaints", []):
                        sample["citizen_id"] = mask_citizen_id(sample.get("citizen_id", ""))

                state.df, state.embeddings, state.centroids = df, np.load(paths["emb"]), np.load(paths["cent"])
                state.embedding_mode, state.llm_mode, state.dataset_name = payload["embedding_mode"], payload["llm_mode"], payload["dataset_name"]
                state.cluster_analyses = {int(k): v for k, v in payload["cluster_analyses"].items()}
                state.alerts, state.departments, state.clusters_list = payload["alerts"], payload["departments"], payload["clusters_list"]
                state.cluster_details, state.summary, state.hotspots = details, payload["summary"], payload["hotspots"]
                state.ready = True
                return state
            except Exception as exc:
                logger.warning("Failed to load analysis cache (%s); rebuilding pipeline.", exc)
        return run_full_pipeline(use_seed=False)


def _compute_repeat_signals(
    detail: ClusterDetailDict,
    ward: Optional[str],
    citizen_id: Optional[str],
    best_cid: int,
    top_sim: float,
) -> List[str]:
    reasons: List[str] = []
    if detail["repeat_rate"] >= 30:
        reasons.append(f"Matches high-recurrence cluster ({detail['repeat_rate']}% repeat rate)")
    if ward and ward in detail["affected_wards"]:
        reasons.append(f"Ward '{ward}' is a primary hotspot for this issue")
    if citizen_id and state.df is not None:
        masked_cid = mask_citizen_id(citizen_id)
        prior = state.df[(state.df["citizen_id"] == masked_cid) & (state.df["cluster_id"] == best_cid)]
        if len(prior) > 0:
            reasons.append(f"Citizen ({masked_cid}) has {len(prior)} prior complaint(s) in this cluster")
    if top_sim >= 0.72:
        reasons.append("Near-duplicate text match with historical complaints")
    return reasons


def triage_new_complaint(
    complaint_text: str,
    category: Optional[str] = None,
    ward: Optional[str] = None,
    department: Optional[str] = None,
    citizen_id: Optional[str] = None,
) -> TriageResultDict:
    """Match an incoming complaint to its closest cluster, repeat risk, and proven fix."""
    with _state_lock:
        if not state.ready:
            load_or_build_cache()
        if state.df is None or state.embeddings is None or state.centroids is None:
            raise RuntimeError("Analysis state is not initialized.")
        ensure_query_embedder_ready(state.df["complaint_text"].tolist(), state.embedding_mode)

        q_emb = embed_query(complaint_text, state.embedding_mode)
        centroid_sims = state.centroids @ q_emb
        best_cid, best_sim = int(np.argmax(centroid_sims)), float(np.max(centroid_sims))
        all_sims = state.embeddings @ q_emb
        top_idx = np.argsort(-all_sims)[:5]
        neighbor_cids = [int(state.df.loc[i, "cluster_id"]) for i in top_idx]
        if best_sim < 0.35 and neighbor_cids:
            best_cid = max(set(neighbor_cids), key=neighbor_cids.count)
            best_sim = float(all_sims[top_idx[0]])

        detail = state.cluster_details[best_cid]
        repeat_reasons = _compute_repeat_signals(detail, ward, citizen_id, best_cid, float(all_sims[top_idx[0]]))
        actions = detail.get("recommended_actions", [])
        similar_list: List[SimilarComplaintDict] = [
            {
                "id": str(state.df.loc[idx, "id"]), "complaint_text": str(state.df.loc[idx, "complaint_text"]),
                "ward": str(state.df.loc[idx, "ward"]), "status": str(state.df.loc[idx, "status"]),
                "date_filed": str(state.df.loc[idx, "date_filed"]),
                "resolution_remark": str(state.df.loc[idx, "resolution_remark"]) or "(none)",
                "similarity": round(float(all_sims[idx]), 3),
            }
            for idx in top_idx
        ]
        return {
            "matched_cluster_id": best_cid, "matched_cluster_label": detail["label"],
            "issue_title": detail["issue_title"], "category": category or detail["category"],
            "department": department or (detail["top_departments"][0] if detail["top_departments"] else "General"),
            "similarity_score": round(max(0.0, min(1.0, best_sim)), 3),
            "is_likely_repeat": len(repeat_reasons) > 0 or detail["reopen_rate"] >= 28,
            "repeat_reasons": repeat_reasons or ["New incident matching an existing systemic cluster"],
            "cluster_repeat_rate": detail["repeat_rate"], "root_cause": detail["root_cause"],
            "suggested_fix": actions[0] if actions else "Perform full root-cause inspection before ticket closure.",
            "recommended_actions": actions, "preventive_measures": detail.get("preventive_measures", []),
            "similar_past_complaints": similar_list,
        }
