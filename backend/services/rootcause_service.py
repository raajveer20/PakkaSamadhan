import json
import logging
from typing import Dict, List, Optional, Tuple
import httpx
import numpy as np
import pandas as pd

from app.config import settings
from app.domain_types import ClusterAnalysis, ClusterSummaryInput

logger = logging.getLogger(__name__)

_TOPIC_LABEL_RULES: List[Tuple[str, Tuple[str, ...]]] = [
    ("water", ("water", "pump")),
    ("garbage", ("garbage", "waste")),
    ("streetlight", ("streetlight",)),
    ("pension", ("pension",)),
    ("sewer", ("sewer", "drain")),
    ("potholes", ("pothole", "road")),
    ("voltage", ("voltage", "transformer")),
    ("civic", ("park", "encroachment")),
]

_TOPIC_TEXT_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "water": ("pressure", "paani", "pump", "pipeline", "booster"),
    "garbage": ("garbage", "kachra", "dustbin", "tipper"),
    "streetlight": ("streetlight", "street light", "barish", "drizzle"),
    "pension": ("pension", "aadhaar", "kyc", "widow", "buddha"),
    "sewer": ("sewer", "sewage", "naali", "naala", "manhole"),
    "potholes": ("pothole", "potholes", "gaddhe", "patchwork", "footpath"),
    "voltage": ("voltage", "transformer", "bijli", "fluctuation"),
}

_TOPIC_TEMPLATES: Dict[str, Dict[str, object]] = {
    "water": {
        "issue_title": "Recurring Low Water Pressure & Tri-Weekly Pump Failures",
        "root_cause": (
            "Aging feeder pipeline leaks combined with repeated booster pump starter/relay failures in {wards_2}. "
            "Field teams perform temporary pump restarts and close tickets superficially without replacing corroded valves or worn starters."
        ),
        "recommended_actions": [
            "Conduct ultrasonic leak detection & pressure logging along the primary feeder line in {wards_2}.",
            "Replace aging booster pump starters/relays and install automated low-voltage cutoff protection.",
            "Require pressure-gauge photo verification (PSI reading) before closing any Water Works ticket.",
        ],
        "preventive_measures": [
            "Schedule 15-day preventive pump maintenance instead of reactive repairs.",
            "Deploy IoT inline pressure sensors at ward tail-ends to trigger alerts before citizen complaints spike.",
            "Block generic 'issue resolved' closure remarks in the portal for Water Works.",
        ],
    },
    "garbage": {
        "issue_title": "Scheduled Monday/Thursday Solid Waste Collection Breakdown",
        "root_cause": (
            "Chronic route gaps on Mondays and Thursdays across {wards_3} due to overlapping compactor maintenance "
            "schedules and unstaffed beat shifts. Tickets are closed after ad-hoc clearance without fixing the roster deficit."
        ),
        "recommended_actions": [
            "Reassign standby tipper vehicles exclusively to Monday/Thursday morning beats in {wards_3}.",
            "Shift routine fleet servicing from Monday/Thursday to Sunday off-peak hours.",
            "Require GPS route-completion logs before closing missed-pickup grievances.",
        ],
        "preventive_measures": [
            "Enable automated geofence alerts when a collection van misses a ward street for >24 hours.",
            "Publish live collection schedules and backup vehicle dispatch rules per ward.",
        ],
    },
    "streetlight": {
        "issue_title": "Post-Rain Streetlight Feeder Short-Circuits",
        "root_cause": (
            "Unsealed underground junction boxes and degraded cable insulation along road corridors in {wards_2} "
            "allow rainwater seepage, tripping MCBs after every rainfall episode."
        ),
        "recommended_actions": [
            "Audit and waterproof-seal all underground feeder junction boxes in {wards_2} using IP68 resin joints.",
            "Replace moisture-damaged earth-leakage breakers and elevate exposed pole terminal boxes.",
        ],
        "preventive_measures": [
            "Run pre-monsoon insulation resistance (Megger) testing on South Zone streetlight circuits.",
            "Require electrician checklist sign-off verifying waterproof sealing before ticket closure.",
        ],
    },
    "pension": {
        "issue_title": "Welfare & Pension Document Verification Bottleneck",
        "root_cause": (
            "Centralized stage-2 document verification backlog and officer unavailability cause approved ward-level "
            "KYC files to stall indefinitely, prompting citizens to refile multiple times."
        ),
        "recommended_actions": [
            "Clear the stage-2 verification backlog via a 7-day ward-level verification camp and delegate approval limits.",
            "Integrate automated Aadhaar/bank DBT status sync so tickets cannot close until payment batch ID is attached.",
        ],
        "preventive_measures": [
            "Set a 10-day SLA escalation trigger for any pension file stuck at verification.",
            "Send automated SMS status updates to citizens to eliminate blind repeat filings.",
        ],
    },
    "sewer": {
        "issue_title": "Main Sewer Trunk Siltation & Construction Debris Blockage",
        "root_cause": (
            "Accumulated construction debris and silt inside the main drainage trunk serving {wards_2} causes rapid "
            "sewage backflow. Superficial manual rodding clears flow for only 48 hours."
        ),
        "recommended_actions": [
            "Deploy high-pressure suction-cum-jetting units to desilt the full trunk line in {wards_2}.",
            "Inspect adjacent excavation/construction sites and install silt traps at major manhole junctions.",
        ],
        "preventive_measures": [
            "Mandate contractor debris containment barriers near open storm/sewer inlets.",
            "Establish monthly silt-level inspections at known chokepoints before monsoon/peak load.",
        ],
    },
    "potholes": {
        "issue_title": "Substandard Cold-Mix Road Patchwork Deterioration",
        "root_cause": (
            "Repeated use of temporary cold-mix patching without base compaction or side-drain repair in {wards_3} "
            "causes road surfaces to wash away within weeks."
        ),
        "recommended_actions": [
            "Mill deteriorated road sections and execute hot-mix asphalt restoration with proper base compaction.",
            "Unclog adjacent roadside storm drains to prevent standing water from eroding asphalt.",
        ],
        "preventive_measures": [
            "Enforce 6-month contractor defect-liability holdbacks tied to repeat-complaint metrics.",
            "Require post-repair compaction & material logs before closing Public Works tickets.",
        ],
    },
    "voltage": {
        "issue_title": "Evening Peak-Load Transformer Overheating & Phase Imbalance",
        "root_cause": (
            "Unbalanced 3-phase residential load during 7–10 PM peak hours in {wards_2} overheats distribution "
            "transformers and triggers repeated LT fuse/feeder trips."
        ),
        "recommended_actions": [
            "Perform phase-load balancing across LT feeders and upgrade undersized transformer jumpers in {wards_2}.",
            "Inspect transformer oil levels and cooling fins ahead of peak load weeks.",
        ],
        "preventive_measures": [
            "Install smart feeder load loggers to flag phase imbalance >20% proactively.",
            "Plan targeted capacity augmentation for high-growth residential feeders.",
        ],
    },
}


def _extract_temporal_pattern(g: pd.DataFrame) -> str:
    if g.empty:
        return "Insufficient temporal history."
    dates = g["date_filed_dt"].sort_values()
    wd_counts = dates.dt.day_name().value_counts()
    top_days = wd_counts.head(2)
    total = len(dates)
    notes: List[str] = []

    if len(top_days) >= 2 and (top_days.sum() / total) >= 0.52:
        notes.append(f"{round((top_days.sum() / total) * 100)}% of complaints occur on {top_days.index[0]} and {top_days.index[1]}")

    daily = dates.dt.date.value_counts().sort_index()
    high_days = daily[daily >= max(3, daily.mean() * 2.0)]
    if len(high_days) >= 4:
        diffs = np.diff(pd.to_datetime(high_days.index)).astype("timedelta64[D]").astype(int)
        diffs = diffs[diffs >= 5]
        if len(diffs) >= 2 and 15 <= int(np.median(diffs)) <= 28:
            notes.append(f"Spike episodes recur roughly every ~{int(np.median(diffs))} days")

    max_dt = dates.max()
    recent_14 = int((dates >= (max_dt - pd.Timedelta(days=14))).sum())
    expected_14 = total / max(1.0, ((max_dt - dates.min()).days / 14.0))
    if expected_14 > 0 and recent_14 >= expected_14 * 1.6 and recent_14 >= 6:
        notes.append(f"Sharp recent surge: {recent_14} complaints in last 14 days vs {expected_14:.1f} baseline")

    return ("; ".join(notes) if notes else "Steady recurring baseline throughout the 12-month window") + "."


def _detect_topic(label: str, sample_texts: List[str]) -> Optional[str]:
    label_low = label.lower()
    for topic, keys in _TOPIC_LABEL_RULES:
        if any(k in label_low for k in keys):
            return topic
    blob = " ".join(sample_texts).lower()
    for topic, keywords in _TOPIC_TEXT_KEYWORDS.items():
        if any(k in blob for k in keywords):
            return topic
    return None


def _rule_based_analysis(summary: ClusterSummaryInput) -> ClusterAnalysis:
    wards = summary["affected_wards"]
    wards_2 = ", ".join(wards[:2]) or "affected wards"
    wards_3 = ", ".join(wards[:3]) or "affected wards"
    confidence = "low" if summary["count"] < 25 else (
        "high" if (summary["count"] >= 60 and (summary["repeat_rate"] >= 30 or summary["reopen_rate"] >= 25)) else "medium"
    )
    remarks = ", ".join(summary["top_remarks"][:2]) or "issue resolved"
    evidence = [
        f"{summary['count']} semantically similar complaints detected in this cluster.",
        f"Temporal pattern: {summary['temporal_pattern']}",
        f"{summary['shallow_closure_rate']}% shallow closures ({remarks}) driving {summary['reopen_rate']}% reopen and {summary['repeat_rate']}% repeat rates.",
        f"Primary concentration in {wards_3}.",
    ]

    topic = _detect_topic(summary["label"], summary["sample_texts"])
    template = _TOPIC_TEMPLATES.get(topic or "")
    if template:
        return {
            "issue_title": str(template["issue_title"]),
            "root_cause": str(template["root_cause"]).format(wards_2=wards_2, wards_3=wards_3),
            "evidence": evidence,
            "confidence": confidence,
            "affected_wards": wards,
            "recommended_actions": [str(a).format(wards_2=wards_2, wards_3=wards_3) for a in template["recommended_actions"]],
            "preventive_measures": [str(p) for p in template["preventive_measures"]],
        }

    return {
        "issue_title": f"Recurring {summary['label']} Breakdown",
        "root_cause": f"Repeated failures in {wards_3} driven by shallow closures ({summary['shallow_closure_rate']}% generic remarks) and {summary['repeat_rate']}% repeat filings.",
        "evidence": evidence,
        "confidence": confidence,
        "affected_wards": wards,
        "recommended_actions": [
            f"Conduct a root-cause field audit in {wards_2} focusing on repeat citizen locations.",
            "Replace generic ticket closures with mandatory verification evidence (photo/inspection ID).",
        ],
        "preventive_measures": [
            "Introduce automated 30-day repeat-ticket escalation to senior department supervisors.",
            "Schedule preventive maintenance checklists for high-frequency assets.",
        ],
    }


def _build_gemini_prompt(cluster_summary: ClusterSummaryInput) -> str:
    return (
        "You are an urban governance root-cause analyst. Analyze this recurring citizen grievance cluster "
        "and return ONLY valid JSON with exact keys:\n"
        '{"issue_title": string, "root_cause": string, "evidence": string[], "confidence": "high"|"medium"|"low", '
        '"affected_wards": string[], "recommended_actions": string[], "preventive_measures": string[]}\n\n'
        f"Cluster Label: {cluster_summary['label']}\nTotal Complaints: {cluster_summary['count']}\n"
        f"Repeat Rate: {cluster_summary['repeat_rate']}%\nReopen Rate: {cluster_summary['reopen_rate']}%\n"
        f"Shallow Closure Rate: {cluster_summary['shallow_closure_rate']}%\n"
        f"Top Wards: {', '.join(cluster_summary['affected_wards'])}\n"
        f"Top Departments: {', '.join(cluster_summary['top_departments'])}\n"
        f"Temporal Pattern: {cluster_summary['temporal_pattern']}\n"
        f"Frequent Closure Remarks: {', '.join(cluster_summary['top_remarks'])}\n"
        "Representative Complaints:\n- " + "\n- ".join(cluster_summary["sample_texts"][:8])
    )


def _call_gemini(cluster_summary: ClusterSummaryInput) -> Tuple[ClusterAnalysis, bool]:
    api_key = settings.GEMINI_API_KEY
    if not api_key:
        return _rule_based_analysis(cluster_summary), False

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": _build_gemini_prompt(cluster_summary)}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
    }
    required = ("issue_title", "root_cause", "evidence", "confidence", "affected_wards", "recommended_actions", "preventive_measures")

    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(url, headers={"x-goog-api-key": api_key, "Content-Type": "application/json"}, json=payload)
            resp.raise_for_status()
            parsed = json.loads(resp.json()["candidates"][0]["content"]["parts"][0]["text"])
            if all(k in parsed for k in required):
                conf = str(parsed.get("confidence", "medium")).lower()
                parsed["confidence"] = conf if conf in ("high", "medium", "low") else "medium"
                return parsed, True
    except Exception as exc:
        logger.warning("Gemini API call failed (%s); falling back to rule-based analysis.", exc)

    return _rule_based_analysis(cluster_summary), False


def analyze_cluster_root_causes(
    df: pd.DataFrame,
    cluster_labels: Dict[int, str],
) -> Tuple[Dict[int, ClusterAnalysis], str]:
    """Synthesize structured root-cause summaries for each cluster via Gemini or rule fallback."""
    results: Dict[int, ClusterAnalysis] = {}
    used_gemini_count = 0

    for cid_raw in sorted(df["cluster_id"].unique()):
        cid = int(cid_raw)
        g = df[df["cluster_id"] == cid]
        settled = g[g["status"].isin(["closed", "reopened"])]
        summary_input: ClusterSummaryInput = {
            "cluster_id": cid,
            "label": cluster_labels.get(cid, f"Cluster {cid}"),
            "count": len(g),
            "repeat_rate": round((int(g["is_repeat"].sum()) / len(g)) * 100, 1) if len(g) > 0 else 0.0,
            "reopen_rate": round((int((g["status"] == "reopened").sum()) / len(settled)) * 100, 1) if len(settled) > 0 else 0.0,
            "shallow_closure_rate": round((int(g["is_shallow_closure"].sum()) / len(settled)) * 100, 1) if len(settled) > 0 else 0.0,
            "affected_wards": g["ward"].value_counts().head(4).index.tolist(),
            "top_departments": g["department"].value_counts().head(2).index.tolist(),
            "temporal_pattern": _extract_temporal_pattern(g),
            "top_remarks": [r for r in settled["resolution_remark"].value_counts().head(4).index.tolist() if r],
            "sample_texts": g["complaint_text"].drop_duplicates().head(8).tolist(),
        }
        analysis, used_gemini = _call_gemini(summary_input)
        used_gemini_count += int(used_gemini)
        analysis["label"] = summary_input["label"]
        analysis["temporal_pattern"] = summary_input["temporal_pattern"]
        results[cid] = analysis

    return results, ("gemini" if used_gemini_count > 0 else "rule_based")
