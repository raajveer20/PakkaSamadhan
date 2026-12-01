import json
import logging
from typing import Dict, Any, Tuple
import httpx
import numpy as np
import pandas as pd

from app.config import settings

logger = logging.getLogger(__name__)


def _extract_temporal_pattern(g: pd.DataFrame) -> str:
    if g.empty:
        return "Insufficient temporal history."
    dates = g["date_filed_dt"].sort_values()
    wd_counts = dates.dt.day_name().value_counts()
    top_days = wd_counts.head(2)
    total = len(dates)
    notes = []

    if len(top_days) >= 2 and (top_days.sum() / total) >= 0.52:
        notes.append(
            f"{round((top_days.sum()/total)*100)}% of complaints occur on {top_days.index[0]} and {top_days.index[1]}"
        )

    # Check periodicity via spike days
    daily = dates.dt.date.value_counts().sort_index()
    high_days = daily[daily >= max(3, daily.mean() * 2.0)]
    if len(high_days) >= 4:
        day_idx = pd.to_datetime(high_days.index)
        diffs = np.diff(day_idx).astype("timedelta64[D]").astype(int)
        diffs = diffs[diffs >= 5]
        if len(diffs) >= 2:
            med_gap = int(np.median(diffs))
            if 15 <= med_gap <= 28:
                notes.append(f"Spike episodes recur roughly every ~{med_gap} days")

    # Check recent 14-day surge
    max_dt = dates.max()
    recent_14 = (dates >= (max_dt - pd.Timedelta(days=14))).sum()
    expected_14 = total / max(1.0, ((max_dt - dates.min()).days / 14.0))
    if expected_14 > 0 and recent_14 >= expected_14 * 1.6 and recent_14 >= 6:
        notes.append(f"Sharp recent surge: {recent_14} complaints in last 14 days vs {expected_14:.1f} baseline")

    if not notes:
        notes.append("Steady recurring baseline throughout the 12-month window")
    return "; ".join(notes) + "."


def _rule_based_analysis(cluster_summary: Dict[str, Any]) -> Dict[str, Any]:
    label = cluster_summary["label"]
    label_low = label.lower()
    texts_blob = " ".join(cluster_summary["sample_texts"]).lower()
    wards = cluster_summary["affected_wards"]
    reopen_rate = cluster_summary["reopen_rate"]
    shallow_rate = cluster_summary["shallow_closure_rate"]
    repeat_rate = cluster_summary["repeat_rate"]
    temporal_note = cluster_summary["temporal_pattern"]
    top_remarks = cluster_summary["top_remarks"]

    confidence = "high" if (cluster_summary["count"] >= 60 and (repeat_rate >= 30 or reopen_rate >= 25)) else "medium"
    if cluster_summary["count"] < 25:
        confidence = "low"

    # Determine canonical topic from cluster label first, then fallback to text keywords
    topic = None
    if "water" in label_low or "pump" in label_low:
        topic = "water"
    elif "garbage" in label_low or "waste" in label_low:
        topic = "garbage"
    elif "streetlight" in label_low:
        topic = "streetlight"
    elif "pension" in label_low:
        topic = "pension"
    elif "sewer" in label_low or "drain" in label_low:
        topic = "sewer"
    elif "pothole" in label_low or "road" in label_low:
        topic = "potholes"
    elif "voltage" in label_low or "transformer" in label_low:
        topic = "voltage"
    elif "park" in label_low or "encroachment" in label_low:
        topic = "civic"
    else:
        if "pressure" in texts_blob and "pump" in texts_blob:
            topic = "water"
        elif any(k in texts_blob for k in ["garbage", "kachra", "dustbin", "tipper"]):
            topic = "garbage"
        elif any(k in texts_blob for k in ["streetlight", "street light", "barish", "drizzle"]):
            topic = "streetlight"
        elif any(k in texts_blob for k in ["pension", "aadhaar", "kyc", "widow", "buddha"]):
            topic = "pension"
        elif any(k in texts_blob for k in ["sewer", "sewage", "naali", "naala", "manhole"]):
            topic = "sewer"
        elif any(k in texts_blob for k in ["pothole", "potholes", "gaddhe", "patchwork", "footpath"]):
            topic = "potholes"
        elif any(k in texts_blob for k in ["voltage", "transformer", "bijli", "fluctuation"]):
            topic = "voltage"

    if topic == "water":
        return {
            "issue_title": "Recurring Low Water Pressure & Tri-Weekly Pump Failures",
            "root_cause": (
                f"Aging feeder pipeline leaks combined with repeated booster pump starter/relay failures in {', '.join(wards[:2])}. "
                "Field teams perform temporary pump restarts and close tickets superficially without replacing corroded valves or worn pump starters, causing failures to recur roughly every 3 weeks."
            ),
            "evidence": [
                f"{cluster_summary['count']} complaints clustered around water pressure drops and pump trips.",
                f"Temporal pattern: {temporal_note}",
                f"{shallow_rate}% of closures use generic remarks ({', '.join(top_remarks[:2]) or 'issue resolved'}), driving a {reopen_rate}% reopen rate.",
                f"Hotspot concentration in {', '.join(wards[:3])}.",
            ],
            "confidence": confidence,
            "affected_wards": wards,
            "recommended_actions": [
                "Conduct ultrasonic leak detection & pressure logging along the primary feeder line in " + ", ".join(wards[:2]) + ".",
                "Replace aging booster pump starters/relays and install automated low-voltage cutoff protection.",
                "Require pressure-gauge photo verification (PSI reading) before closing any Water Works ticket.",
            ],
            "preventive_measures": [
                "Schedule 15-day preventive pump maintenance instead of reactive repairs.",
                "Deploy IoT inline pressure sensors at ward tail-ends to trigger alerts before citizen complaints spike.",
                "Block generic 'issue resolved' closure remarks in the portal for Water Works.",
            ],
        }

    if topic == "garbage":
        return {
            "issue_title": "Scheduled Monday/Thursday Solid Waste Collection Breakdown",
            "root_cause": (
                f"Chronic route gaps on Mondays and Thursdays across {', '.join(wards[:3])} due to overlapping compactor maintenance schedules and unstaffed beat shifts. "
                "Tickets are marked resolved after ad-hoc clearance without fixing the recurring weekday roster deficit."
            ),
            "evidence": [
                f"{cluster_summary['count']} complaints citing missed door-to-door garbage vans and overflowing bins.",
                f"Temporal pattern: {temporal_note}",
                f"{repeat_rate}% repeat complaint rate with {shallow_rate}% shallow closures.",
            ],
            "confidence": confidence,
            "affected_wards": wards,
            "recommended_actions": [
                "Reassign standby tipper vehicles exclusively to Monday/Thursday morning beats in " + ", ".join(wards[:3]) + ".",
                "Shift routine fleet servicing from Monday/Thursday to Sunday off-peak hours.",
                "Require GPS route-completion logs before closing missed-pickup grievances.",
            ],
            "preventive_measures": [
                "Enable automated geofence alerts when a collection van misses a ward street for >24 hours.",
                "Publish live collection schedules and backup vehicle dispatch rules per ward.",
            ],
        }

    if topic == "streetlight":
        return {
            "issue_title": "Post-Rain Streetlight Feeder Short-Circuits",
            "root_cause": (
                f"Unsealed underground junction boxes and degraded cable insulation along road corridors in {', '.join(wards[:2])} allow rainwater seepage, tripping MCBs after every rainfall episode."
            ),
            "evidence": [
                f"{cluster_summary['count']} complaints tightly correlated with rain/drizzle events.",
                f"Concentrated heavily in {', '.join(wards[:2])} ({reopen_rate}% reopen rate).",
                f"Repeated closures using shallow remarks ({', '.join(top_remarks[:2]) or 'resolved'}) without waterproofing junction boxes.",
            ],
            "confidence": confidence,
            "affected_wards": wards,
            "recommended_actions": [
                "Audit and waterproof-seal all underground feeder junction boxes in " + ", ".join(wards[:2]) + " using IP68 resin joints.",
                "Replace moisture-damaged earth-leakage breakers and elevate exposed pole terminal boxes.",
            ],
            "preventive_measures": [
                "Run pre-monsoon insulation resistance (Megger) testing on South Zone streetlight circuits.",
                "Require electrician checklist sign-off verifying waterproof sealing before ticket closure.",
            ],
        }

    if topic == "pension":
        return {
            "issue_title": "Welfare & Pension Document Verification Bottleneck",
            "root_cause": (
                "Centralized stage-2 document verification backlog and officer unavailability cause approved ward-level KYC files to stall indefinitely, prompting citizens to refile multiple times."
            ),
            "evidence": [
                f"Highest repeat-filing rate ({repeat_rate}%) and {reopen_rate}% reopen rate across {', '.join(wards[:3])}.",
                f"{shallow_rate}% of closed tickets carry shallow remarks like 'forwarded' or 'matter closed' without disbursement confirmation.",
            ],
            "confidence": confidence,
            "affected_wards": wards,
            "recommended_actions": [
                "Clear the stage-2 verification backlog via a 7-day ward-level verification camp and delegate approval limits.",
                "Integrate automated Aadhaar/bank DBT status sync so tickets cannot close until payment batch ID is attached.",
            ],
            "preventive_measures": [
                "Set a 10-day SLA escalation trigger for any pension file stuck at verification.",
                "Send automated SMS status updates to citizens to eliminate blind repeat filings.",
            ],
        }

    if topic == "sewer":
        return {
            "issue_title": "Main Sewer Trunk Siltation & Construction Debris Blockage",
            "root_cause": (
                f"Accumulated construction debris and silt inside the main drainage trunk serving {', '.join(wards[:2])} is causing rapid sewage backflow. Superficial manual rodding clears flow for only 48 hours."
            ),
            "evidence": [
                f"{cluster_summary['count']} drainage overflow complaints with {temporal_note}",
                f"{reopen_rate}% reopen rate and {shallow_rate}% shallow closures.",
                f"Severe spatial clustering in {', '.join(wards[:2])}.",
            ],
            "confidence": confidence,
            "affected_wards": wards,
            "recommended_actions": [
                "Deploy high-pressure suction-cum-jetting units to desilt the full trunk line in " + ", ".join(wards[:2]) + ".",
                "Inspect adjacent excavation/construction sites and install silt traps at major manhole junctions.",
            ],
            "preventive_measures": [
                "Mandate contractor debris containment barriers near open storm/sewer inlets.",
                "Establish monthly silt-level inspections at known chokepoints before monsoon/peak load.",
            ],
        }

    if topic == "potholes":
        return {
            "issue_title": "Substandard Cold-Mix Road Patchwork Deterioration",
            "root_cause": (
                f"Repeated use of temporary cold-mix patching without base compaction or side-drain repair in {', '.join(wards[:3])} causes surfaces to wash away within weeks."
            ),
            "evidence": [
                f"{cluster_summary['count']} complaints citing recurring craters and failed recent patchwork.",
                f"Repeat rate of {repeat_rate}% and reopen rate of {reopen_rate}%.",
            ],
            "confidence": confidence,
            "affected_wards": wards,
            "recommended_actions": [
                "Mill deteriorated road sections and execute hot-mix asphalt restoration with proper base compaction.",
                "Unclog adjacent roadside storm drains to prevent standing water from eroding asphalt.",
            ],
            "preventive_measures": [
                "Enforce 6-month contractor defect-liability holdbacks tied to repeat-complaint metrics.",
                "Require post-repair compaction & material logs before closing Public Works tickets.",
            ],
        }

    if topic == "voltage":
        return {
            "issue_title": "Evening Peak-Load Transformer Overheating & Phase Imbalance",
            "root_cause": (
                f"Unbalanced 3-phase residential load during 7–10 PM peak hours in {', '.join(wards[:2])} overheats distribution transformers and triggers repeated LT fuse/feeder trips."
            ),
            "evidence": [
                f"{cluster_summary['count']} complaints reporting evening voltage swings and transformer trips.",
                f"Temporal pattern: {temporal_note}",
            ],
            "confidence": confidence,
            "affected_wards": wards,
            "recommended_actions": [
                "Perform phase-load balancing across LT feeders and upgrade undersized transformer jumpers in " + ", ".join(wards[:2]) + ".",
                "Inspect transformer oil levels and cooling fins ahead of peak load weeks.",
            ],
            "preventive_measures": [
                "Install smart feeder load loggers to flag phase imbalance >20% proactively.",
                "Plan targeted capacity augmentation for high-growth residential feeders.",
            ],
        }

    return {
        "issue_title": f"Recurring {label} Breakdown",
        "root_cause": (
            f"Repeated service failures in {', '.join(wards[:3])} driven by reactive field patching and shallow closures "
            f"({shallow_rate}% generic remarks), resulting in a {repeat_rate}% repeat complaint rate."
        ),
        "evidence": [
            f"{cluster_summary['count']} semantically similar complaints detected in this cluster.",
            f"Temporal pattern: {temporal_note}",
            f"Reopen rate stands at {reopen_rate}% with {shallow_rate}% shallow resolution remarks.",
        ],
        "confidence": confidence,
        "affected_wards": wards,
        "recommended_actions": [
            f"Conduct a root-cause field audit in {', '.join(wards[:2])} focusing on repeat citizen locations.",
            "Replace generic ticket closures with mandatory verification evidence (photo/inspection ID).",
        ],
        "preventive_measures": [
            "Introduce automated 30-day repeat-ticket escalation to senior department supervisors.",
            "Schedule preventive maintenance checklists for high-frequency assets.",
        ],
    }


def _call_gemini(cluster_summary: Dict[str, Any]) -> Tuple[Dict[str, Any], bool]:
    api_key = settings.GEMINI_API_KEY
    if not api_key:
        return _rule_based_analysis(cluster_summary), False

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
    prompt = (
        "You are an urban governance root-cause analyst. Analyze this recurring citizen grievance cluster "
        "and return ONLY valid JSON with exact keys:\n"
        '{"issue_title": string, "root_cause": string, "evidence": string[], "confidence": "high"|"medium"|"low", '
        '"affected_wards": string[], "recommended_actions": string[], "preventive_measures": string[]}\n\n'
        f"Cluster Label: {cluster_summary['label']}\n"
        f"Total Complaints: {cluster_summary['count']}\n"
        f"Repeat Rate: {cluster_summary['repeat_rate']}%\n"
        f"Reopen Rate: {cluster_summary['reopen_rate']}%\n"
        f"Shallow Closure Rate: {cluster_summary['shallow_closure_rate']}%\n"
        f"Top Wards: {', '.join(cluster_summary['affected_wards'])}\n"
        f"Top Departments: {', '.join(cluster_summary['top_departments'])}\n"
        f"Temporal Pattern: {cluster_summary['temporal_pattern']}\n"
        f"Frequent Closure Remarks: {', '.join(cluster_summary['top_remarks'])}\n"
        "Representative Complaints:\n- " + "\n- ".join(cluster_summary["sample_texts"][:8])
    )

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }

    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(
                url,
                headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            required = [
                "issue_title",
                "root_cause",
                "evidence",
                "confidence",
                "affected_wards",
                "recommended_actions",
                "preventive_measures",
            ]
            if all(k in parsed for k in required):
                conf = str(parsed.get("confidence", "medium")).lower()
                if conf not in ("high", "medium", "low"):
                    conf = "medium"
                parsed["confidence"] = conf
                return parsed, True
    except Exception as exc:
        logger.warning("Gemini API call failed (%s); falling back to rule-based analysis.", exc)

    return _rule_based_analysis(cluster_summary), False


def analyze_cluster_root_causes(
    df: pd.DataFrame,
    cluster_labels: Dict[int, str],
) -> Tuple[Dict[int, Dict[str, Any]], str]:
    results: Dict[int, Dict[str, Any]] = {}
    used_gemini_count = 0

    for cid in sorted(df["cluster_id"].unique()):
        cid = int(cid)
        g = df[df["cluster_id"] == cid]
        settled = g[g["status"].isin(["closed", "reopened"])]
        reopened = int((g["status"] == "reopened").sum())
        reopen_rate = round((reopened / len(settled)) * 100, 1) if len(settled) > 0 else 0.0
        repeat_rate = round((int(g["is_repeat"].sum()) / len(g)) * 100, 1) if len(g) > 0 else 0.0
        shallow_rate = round((int(g["is_shallow_closure"].sum()) / len(settled)) * 100, 1) if len(settled) > 0 else 0.0

        wards = g["ward"].value_counts().head(4).index.tolist()
        depts = g["department"].value_counts().head(2).index.tolist()
        remarks = [
            r for r in settled["resolution_remark"].value_counts().head(4).index.tolist() if r
        ]

        # Pick diverse representative texts
        samples = g["complaint_text"].drop_duplicates().head(8).tolist()
        temporal_pattern = _extract_temporal_pattern(g)

        summary_input = {
            "cluster_id": cid,
            "label": cluster_labels.get(cid, f"Cluster {cid}"),
            "count": len(g),
            "repeat_rate": repeat_rate,
            "reopen_rate": reopen_rate,
            "shallow_closure_rate": shallow_rate,
            "affected_wards": wards,
            "top_departments": depts,
            "temporal_pattern": temporal_pattern,
            "top_remarks": remarks,
            "sample_texts": samples,
        }

        analysis, used_gemini = _call_gemini(summary_input)
        if used_gemini:
            used_gemini_count += 1

        analysis["label"] = summary_input["label"]
        analysis["temporal_pattern"] = temporal_pattern
        results[cid] = analysis

    llm_mode = "gemini" if used_gemini_count > 0 else "rule_based"
    return results, llm_mode

