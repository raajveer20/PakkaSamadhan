import json
import logging
from pathlib import Path
import threading
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd

from app.config import settings
from services.data_service import load_complaints, get_ward_geo, mask_citizen_id
from services.nlp_service import cluster_complaints, embed_query, ensure_query_embedder_ready
from services.repeat_service import detect_repeats_and_quality, compute_department_metrics
from services.rootcause_service import analyze_cluster_root_causes
from services.alert_service import detect_early_warning_alerts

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
        self.cluster_analyses: Dict[int, Dict[str, Any]] = {}
        self.alerts: List[Dict[str, Any]] = []
        self.departments: List[Dict[str, Any]] = []
        self.clusters_list: List[Dict[str, Any]] = []
        self.cluster_details: Dict[int, Dict[str, Any]] = {}
        self.summary: Dict[str, Any] = {}
        self.hotspots: Dict[str, Any] = {}


state = AnalysisState()


def _cache_paths() -> Dict[str, Path]:
    cdir = settings.CACHE_DIR
    return {
        "meta": cdir / "analysis_cache.json",
        "df_csv": cdir / "complaints_processed.csv",
        "emb": cdir / "embeddings.npy",
        "cent": cdir / "centroids.npy",
    }


def _build_monthly_trend(df: pd.DataFrame) -> List[Dict[str, Any]]:
    tmp = df.copy()
    tmp["month"] = tmp["date_filed_dt"].dt.to_period("M")
    grouped = (
        tmp.groupby("month")
        .agg(
            total=("id", "count"),
            repeats=("is_repeat", "sum"),
            reopened=("status", lambda s: int((s == "reopened").sum())),
        )
        .sort_index()
    )
    return [
        {
            "period": idx.strftime("%b %Y"),
            "total": int(row["total"]),
            "repeats": int(row["repeats"]),
            "reopened": int(row["reopened"]),
        }
        for idx, row in grouped.iterrows()
    ]


def _build_weekly_timeline(g: pd.DataFrame, all_weeks: pd.DatetimeIndex) -> List[Dict[str, Any]]:
    tmp = g.copy()
    tmp["week_start"] = tmp["date_filed_dt"].dt.to_period("W-SUN").apply(lambda p: p.start_time)
    grouped = tmp.groupby("week_start").agg(
        total=("id", "count"),
        repeats=("is_repeat", "sum"),
        reopened=("status", lambda s: int((s == "reopened").sum())),
    )
    grouped = grouped.reindex(all_weeks, fill_value=0).tail(20)
    return [
        {
            "period": idx.strftime("%b %d"),
            "total": int(row["total"]),
            "repeats": int(row["repeats"]),
            "reopened": int(row["reopened"]),
        }
        for idx, row in grouped.iterrows()
    ]


def _compute_cluster_metrics(
    cid: int,
    g: pd.DataFrame,
    analysis: Dict[str, Any],
    alert_map: Dict[int, Dict[str, Any]],
) -> Dict[str, Any]:
    settled = g[g["status"].isin(["closed", "reopened"])]
    reopened = int((g["status"] == "reopened").sum())
    repeat_count = int(g["is_repeat"].sum())

    repeat_rate = round((repeat_count / len(g)) * 100, 1) if len(g) > 0 else 0.0
    reopen_rate = round((reopened / len(settled)) * 100, 1) if len(settled) > 0 else 0.0
    shallow_rate = round((int(g["is_shallow_closure"].sum()) / len(settled)) * 100, 1) if len(settled) > 0 else 0.0

    top_cat = g["category"].value_counts().index[0] if not g.empty else "General"
    affected_wards = analysis.get("affected_wards") or g["ward"].value_counts().head(3).index.tolist()
    top_depts = g["department"].value_counts().head(2).index.tolist()

    if cid in alert_map and alert_map[cid]["severity"] == "high":
        severity = "high"
        trend_direction = "rising"
    elif cid in alert_map or repeat_rate >= 45 or reopen_rate >= 35:
        severity = "high" if (repeat_rate >= 50 or cid in alert_map) else "medium"
        trend_direction = "rising" if cid in alert_map else "persistent"
    else:
        severity = "medium" if repeat_rate >= 25 else "low"
        trend_direction = "stable"

    root_cause_text = analysis.get("root_cause", "")
    preview = root_cause_text[:155].rstrip() + ("..." if len(root_cause_text) > 155 else "")

    return {
        "id": cid,
        "label": analysis.get("label", f"Cluster {cid}"),
        "issue_title": analysis.get("issue_title", analysis.get("label", f"Cluster {cid}")),
        "category": top_cat,
        "count": len(g),
        "repeat_count": repeat_count,
        "repeat_rate": repeat_rate,
        "reopen_rate": reopen_rate,
        "shallow_closure_rate": shallow_rate,
        "affected_wards": affected_wards,
        "top_departments": top_depts,
        "confidence": analysis.get("confidence", "medium"),
        "severity": severity,
        "trend_direction": trend_direction,
        "root_cause": root_cause_text,
        "root_cause_preview": preview,
    }


def _build_sample_complaints(
    df: pd.DataFrame,
    cid: int,
    embeddings: np.ndarray,
    centroids: np.ndarray,
    limit: int = 15,
) -> List[Dict[str, Any]]:
    idx_mask = df.index[df["cluster_id"] == cid].to_numpy()
    cluster_embs = embeddings[idx_mask]
    sims = cluster_embs @ centroids[cid]
    top_indices = idx_mask[np.argsort(-sims)[:limit]]

    samples: List[Dict[str, Any]] = []
    for idx in top_indices:
        row = df.loc[idx]
        samples.append(
            {
                "id": row["id"],
                "complaint_text": row["complaint_text"],
                "category": row["category"],
                "ward": row["ward"],
                "department": row["department"],
                "date_filed": row["date_filed"],
                "date_closed": row["date_closed"] or None,
                "status": row["status"],
                "resolution_remark": row["resolution_remark"] or "(none)",
                "citizen_id": mask_citizen_id(row["citizen_id"]),
                "repeat_count": int(row["repeat_count"]),
                "is_repeat": bool(row["is_repeat"]),
                "repeat_reasons": list(row["repeat_reasons"]),
            }
        )
    return samples


def _build_clusters_and_details(
    df: pd.DataFrame,
    embeddings: np.ndarray,
    centroids: np.ndarray,
    cluster_analyses: Dict[int, Dict[str, Any]],
    alerts: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[int, Dict[str, Any]]]:
    alert_map = {a["cluster_id"]: a for a in alerts}
    df_tmp = df.copy()
    df_tmp["week_start"] = df_tmp["date_filed_dt"].dt.to_period("W-SUN").apply(lambda p: p.start_time)
    all_weeks = pd.date_range(df_tmp["week_start"].min(), df_tmp["week_start"].max(), freq="W-MON")

    clusters_list: List[Dict[str, Any]] = []
    cluster_details: Dict[int, Dict[str, Any]] = {}

    for cid in sorted(df["cluster_id"].unique()):
        cid = int(cid)
        g = df[df["cluster_id"] == cid]
        analysis = cluster_analyses.get(cid, {})
        metrics = _compute_cluster_metrics(cid, g, analysis, alert_map)
        settled = g[g["status"].isin(["closed", "reopened"])]

        clusters_list.append({k: v for k, v in metrics.items() if k != "root_cause"})

        ward_breakdown = [
            {
                "ward": w,
                "count": int(len(wg)),
                "repeat_rate": round((int(wg["is_repeat"].sum()) / len(wg)) * 100, 1),
            }
            for w, wg in g.groupby("ward")
        ]
        ward_breakdown.sort(key=lambda x: -x["count"])

        remarks_series = settled["resolution_remark"].replace("", "(empty)").value_counts().head(6)
        closure_remarks_breakdown = [{"remark": k, "count": int(v)} for k, v in remarks_series.items()]

        cluster_details[cid] = {
            **{k: v for k, v in metrics.items() if k not in ("trend_direction", "root_cause_preview")},
            "evidence": analysis.get("evidence", []),
            "recommended_actions": analysis.get("recommended_actions", []),
            "preventive_measures": analysis.get("preventive_measures", []),
            "timeline": _build_weekly_timeline(g, all_weeks),
            "ward_breakdown": ward_breakdown,
            "closure_remarks_breakdown": closure_remarks_breakdown,
            "sample_complaints": _build_sample_complaints(df, cid, embeddings, centroids),
        }

    clusters_list.sort(key=lambda x: -x["count"])
    return clusters_list, cluster_details


def _build_hotspots(df: pd.DataFrame, cluster_labels: Dict[int, str]) -> Dict[str, Any]:
    wards_sorted = sorted(df["ward"].unique().tolist())
    categories_sorted = sorted(df["category"].unique().tolist())

    ward_items = []
    for idx, ward in enumerate(wards_sorted):
        wg = df[df["ward"] == ward]
        geo = get_ward_geo(ward, idx)
        total = len(wg)
        rep = int(wg["is_repeat"].sum())
        rep_rate = round((rep / total) * 100, 1) if total > 0 else 0.0
        settled = wg[wg["status"].isin(["closed", "reopened"])]
        reop = int((wg["status"] == "reopened").sum())
        reop_rate = round((reop / len(settled)) * 100, 1) if len(settled) > 0 else 0.0

        top_cat = wg["category"].value_counts().index[0] if not wg.empty else "General"
        top_cid = int(wg["cluster_id"].value_counts().index[0]) if not wg.empty else 0

        if rep_rate >= 48 or total >= 160:
            sev = "high"
        elif rep_rate >= 30 or total >= 110:
            sev = "medium"
        else:
            sev = "low"

        ward_items.append(
            {
                "ward": ward,
                "zone": geo["zone"],
                "lat": geo["lat"],
                "lng": geo["lng"],
                "grid_row": geo["grid_row"],
                "grid_col": geo["grid_col"],
                "total_complaints": total,
                "repeat_complaints": rep,
                "repeat_rate": rep_rate,
                "reopen_rate": reop_rate,
                "top_category": top_cat,
                "top_cluster_id": top_cid,
                "top_cluster_label": cluster_labels.get(top_cid, f"Cluster {top_cid}"),
                "severity": sev,
            }
        )

    matrix = []
    for ward in wards_sorted:
        for cat in categories_sorted:
            cell_g = df[(df["ward"] == ward) & (df["category"] == cat)]
            cnt = int(len(cell_g))
            rep = int(cell_g["is_repeat"].sum()) if cnt > 0 else 0
            rr = round((rep / cnt) * 100, 1) if cnt > 0 else 0.0
            matrix.append(
                {
                    "ward": ward,
                    "category": cat,
                    "count": cnt,
                    "repeat_count": rep,
                    "repeat_rate": rr,
                }
            )

    return {
        "wards": ward_items,
        "categories": categories_sorted,
        "matrix": matrix,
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
        clusters_list, cluster_details = _build_clusters_and_details(
            df, embeddings, centroids, cluster_analyses, alerts
        )
        hotspots = _build_hotspots(df, cluster_labels)

        total = len(df)
        repeat_complaints = int(df["is_repeat"].sum())
        repeat_rate = round((repeat_complaints / total) * 100, 1) if total > 0 else 0.0
        settled = df[df["status"].isin(["closed", "reopened"])]
        reopened_count = int((df["status"] == "reopened").sum())
        reopen_rate = round((reopened_count / len(settled)) * 100, 1) if len(settled) > 0 else 0.0
        avg_quality = (
            round(sum(d["closure_quality_score"] for d in departments) / len(departments), 1)
            if departments
            else 0.0
        )

        top_clusters = [
            {
                "id": c["id"],
                "label": c["label"],
                "issue_title": c["issue_title"],
                "count": c["count"],
                "repeat_rate": c["repeat_rate"],
                "reopen_rate": c["reopen_rate"],
                "severity": c["severity"],
            }
            for c in clusters_list[:5]
        ]

        summary = {
            "total_complaints": total,
            "repeat_complaints": repeat_complaints,
            "repeat_rate": repeat_rate,
            "recurring_issues_count": len(clusters_list),
            "open_alerts_count": len(alerts),
            "reopened_count": reopened_count,
            "reopen_rate": reopen_rate,
            "avg_closure_quality": avg_quality,
            "llm_mode": llm_mode,
            "embedding_mode": emb_mode,
            "dataset_name": dataset_name,
            "top_clusters": top_clusters,
            "trend": _build_monthly_trend(df),
        }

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
        state.summary = summary
        state.hotspots = hotspots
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
        df_to_save.drop(columns=["date_filed_dt", "date_closed_dt"], errors="ignore").to_csv(
            paths["df_csv"], index=False
        )
        np.save(paths["emb"], state.embeddings)
        np.save(paths["cent"], state.centroids)

        payload = {
            "embedding_mode": state.embedding_mode,
            "llm_mode": state.llm_mode,
            "dataset_name": state.dataset_name,
            "cluster_analyses": {str(k): v for k, v in state.cluster_analyses.items()},
            "alerts": state.alerts,
            "departments": state.departments,
            "clusters_list": state.clusters_list,
            "cluster_details": {str(k): v for k, v in state.cluster_details.items()},
            "summary": state.summary,
            "hotspots": state.hotspots,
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
                df["complaint_text"] = df["complaint_text"].fillna("").astype(str)
                df["resolution_remark"] = df["resolution_remark"].fillna("").astype(str)
                df["date_closed"] = df["date_closed"].fillna("").astype(str)
                df["citizen_id"] = df["citizen_id"].fillna("").astype(str).apply(mask_citizen_id)
                df["repeat_reasons"] = df["repeat_reasons"].apply(
                    lambda x: json.loads(x) if isinstance(x, str) else []
                )
                df["date_filed_dt"] = pd.to_datetime(df["date_filed"], errors="coerce")
                df["date_closed_dt"] = pd.to_datetime(df["date_closed"], errors="coerce")

                state.df = df
                state.embeddings = np.load(paths["emb"])
                state.centroids = np.load(paths["cent"])
                state.embedding_mode = payload["embedding_mode"]
                state.llm_mode = payload["llm_mode"]
                state.dataset_name = payload["dataset_name"]
                state.cluster_analyses = {int(k): v for k, v in payload["cluster_analyses"].items()}
                state.alerts = payload["alerts"]
                state.departments = payload["departments"]
                state.clusters_list = payload["clusters_list"]
                details = {int(k): v for k, v in payload["cluster_details"].items()}
                for det in details.values():
                    for sample in det.get("sample_complaints", []):
                        sample["citizen_id"] = mask_citizen_id(sample.get("citizen_id", ""))
                state.cluster_details = details
                state.summary = payload["summary"]
                state.hotspots = payload["hotspots"]
                state.ready = True
                return state
            except Exception as exc:
                logger.warning("Failed to load analysis cache (%s); rebuilding pipeline.", exc)

        return run_full_pipeline(use_seed=False)


def triage_new_complaint(
    complaint_text: str,
    category: Optional[str] = None,
    ward: Optional[str] = None,
    department: Optional[str] = None,
    citizen_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Match an incoming complaint to its closest cluster, repeat risk, and proven fix."""
    with _state_lock:
        if not state.ready:
            load_or_build_cache()

        ensure_query_embedder_ready(state.df["complaint_text"].tolist(), state.embedding_mode)

        q_emb = embed_query(complaint_text, state.embedding_mode)
        centroid_sims = state.centroids @ q_emb
        best_cid = int(np.argmax(centroid_sims))
        best_sim = float(centroid_sims[best_cid])

        all_sims = state.embeddings @ q_emb
        top_idx = np.argsort(-all_sims)[:5]

        neighbor_cids = [int(state.df.loc[i, "cluster_id"]) for i in top_idx]
        if best_sim < 0.35 and neighbor_cids:
            best_cid = max(set(neighbor_cids), key=neighbor_cids.count)
            best_sim = float(all_sims[top_idx[0]])

        detail = state.cluster_details[best_cid]

        repeat_reasons: List[str] = []
        if detail["repeat_rate"] >= 30:
            repeat_reasons.append(f"Matches high-recurrence cluster ({detail['repeat_rate']}% repeat rate)")
        if ward and ward in detail["affected_wards"]:
            repeat_reasons.append(f"Ward '{ward}' is a primary hotspot for this issue")
        if citizen_id:
            masked_cid = mask_citizen_id(citizen_id)
            prior = state.df[
                (state.df["citizen_id"] == masked_cid)
                & (state.df["cluster_id"] == best_cid)
            ]
            if len(prior) > 0:
                repeat_reasons.append(f"Citizen ({masked_cid}) has {len(prior)} prior complaint(s) in this cluster")

        if float(all_sims[top_idx[0]]) >= 0.72:
            repeat_reasons.append("Near-duplicate text match with historical complaints")

        is_likely_repeat = len(repeat_reasons) > 0 or detail["reopen_rate"] >= 28

        actions = detail.get("recommended_actions", [])
        suggested_fix = actions[0] if actions else "Perform full root-cause inspection before ticket closure."

        similar_list = []
        for idx in top_idx:
            row = state.df.loc[idx]
            similar_list.append(
                {
                    "id": row["id"],
                    "complaint_text": row["complaint_text"],
                    "ward": row["ward"],
                    "status": row["status"],
                    "date_filed": row["date_filed"],
                    "resolution_remark": row["resolution_remark"] or "(none)",
                    "similarity": round(float(all_sims[idx]), 3),
                }
            )

        return {
            "matched_cluster_id": best_cid,
            "matched_cluster_label": detail["label"],
            "issue_title": detail["issue_title"],
            "category": category or detail["category"],
            "department": department or (detail["top_departments"][0] if detail["top_departments"] else "General"),
            "similarity_score": round(max(0.0, min(1.0, best_sim)), 3),
            "is_likely_repeat": is_likely_repeat,
            "repeat_reasons": repeat_reasons or ["New incident matching an existing systemic cluster"],
            "cluster_repeat_rate": detail["repeat_rate"],
            "root_cause": detail["root_cause"],
            "suggested_fix": suggested_fix,
            "recommended_actions": actions,
            "preventive_measures": detail.get("preventive_measures", []),
            "similar_past_complaints": similar_list,
        }
