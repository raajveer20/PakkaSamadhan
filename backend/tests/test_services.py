from unittest.mock import patch
import pandas as pd
import pytest

from app.rate_limit import SlidingWindowRateLimiter
from services.alert_service import detect_early_warning_alerts
from services.data_service import mask_citizen_id, normalize_dataframe, sanitize_cell_text
from services.repeat_service import detect_repeats_and_quality, is_shallow_remark
from services.rootcause_service import analyze_cluster_root_causes


def test_mask_citizen_id_anonymizes_deterministically():
    masked1 = mask_citizen_id("CIT-1042")
    masked2 = mask_citizen_id("CIT-1042")
    masked3 = mask_citizen_id("CIT-9999")
    assert masked1.startswith("ANON-")
    assert masked1 == masked2
    assert masked1 != masked3
    assert "CIT-1042" not in masked1
    assert mask_citizen_id(masked1) == masked1
    assert mask_citizen_id("") == ""


def test_sanitize_cell_text_blocks_formula_injection_and_control_chars():
    assert sanitize_cell_text("=CMD|'/C calc'!A0") == "'=CMD|'/C calc'!A0"
    assert sanitize_cell_text("+1+1") == "'+1+1"
    assert sanitize_cell_text("-CMD") == "'-CMD"
    assert sanitize_cell_text("@SUM(A1:A2)") == "'@SUM(A1:A2)"
    assert sanitize_cell_text("Water\x00 issue\x07") == "Water issue"
    assert len(sanitize_cell_text("a" * 3000, max_len=200)) == 200


def test_normalize_dataframe_validates_columns_and_row_limit():
    with pytest.raises(ValueError, match="complaint_text"):
        normalize_dataframe(pd.DataFrame({"ward": ["Ward 01"]}))

    big_df = pd.DataFrame({"complaint_text": ["Low pressure"] * 10_005})
    with pytest.raises(ValueError, match="maximum supported row limit"):
        normalize_dataframe(big_df, enforce_row_limit=True)


def test_repeat_detection_within_30_day_window_and_shallow_remarks():
    assert is_shallow_remark("issue resolved", "closed") is True
    assert is_shallow_remark("Replaced corroded starter relay and tested pressure", "closed") is False
    assert is_shallow_remark("", "open") is False

    rows = [
        {"id": "G-1", "complaint_text": "No water", "ward": "Ward 04", "category": "Water Supply", "date_filed": "2026-10-01", "status": "closed", "resolution_remark": "issue resolved", "citizen_id": "CIT-10", "repeat_count": 0},
        {"id": "G-2", "complaint_text": "Still no water", "ward": "Ward 04", "category": "Water Supply", "date_filed": "2026-10-15", "status": "closed", "resolution_remark": "Replaced valve", "citizen_id": "CIT-10", "repeat_count": 0},
        {"id": "G-3", "complaint_text": "No water later", "ward": "Ward 04", "category": "Water Supply", "date_filed": "2026-12-01", "status": "open", "resolution_remark": "", "citizen_id": "CIT-10", "repeat_count": 0},
    ]
    df = normalize_dataframe(pd.DataFrame(rows))
    df["cluster_id"] = [0, 0, 0]
    out = detect_repeats_and_quality(df).set_index("id")
    assert bool(out.loc["G-1", "is_repeat"]) is False
    assert bool(out.loc["G-2", "is_repeat"]) is True
    assert bool(out.loc["G-3", "is_repeat"]) is False
    assert bool(out.loc["G-1", "is_shallow_closure"]) is True
    assert bool(out.loc["G-2", "is_shallow_closure"]) is False


def test_early_warning_alert_detects_recent_surge():
    dates = []
    # 10 baseline weeks with 2 complaints/week
    base_start = pd.Timestamp("2026-08-03")
    for w in range(10):
        dates.extend([base_start + pd.Timedelta(days=w * 7 + 1)] * 2)
    # 2 recent surge weeks with 14 complaints/week
    for w in range(10, 12):
        dates.extend([base_start + pd.Timedelta(days=w * 7 + 1)] * 14)

    df = pd.DataFrame(
        {
            "id": [f"A-{i}" for i in range(len(dates))],
            "cluster_id": [0] * len(dates),
            "ward": ["Ward 03"] * len(dates),
            "department": ["Sanitation"] * len(dates),
            "date_filed_dt": dates,
        }
    )
    alerts = detect_early_warning_alerts(
        df,
        {0: {"label": "Sewer & Drain Overflow", "issue_title": "Sewer Surge", "recommended_actions": ["Desilt"]}},
    )
    assert len(alerts) == 1
    assert alerts[0]["severity"] == "high"
    assert alerts[0]["z_score"] > 2.3


def test_sliding_window_rate_limiter_enforces_limit_and_reset():
    limiter = SlidingWindowRateLimiter(window_seconds=60)
    assert limiter.check("127.0.0.1", "triage", 2) == (True, 0)
    assert limiter.check("127.0.0.1", "triage", 2) == (True, 0)
    allowed, retry_after = limiter.check("127.0.0.1", "triage", 2)
    assert allowed is False
    assert retry_after >= 1
    limiter.reset()
    assert limiter.check("127.0.0.1", "triage", 2) == (True, 0)


def test_rootcause_rule_based_and_gemini_fallback():
    df = normalize_dataframe(
        pd.DataFrame(
            [
                {
                    "id": "R-1",
                    "complaint_text": "Very low water pressure and pump failure in Ward 04",
                    "ward": "Ward 04",
                    "department": "Water Works",
                    "date_filed": "2026-10-01",
                    "status": "reopened",
                    "resolution_remark": "issue resolved",
                    "citizen_id": "CIT-1",
                    "repeat_count": 1,
                }
            ]
        )
    )
    df["cluster_id"] = [0]
    df["is_repeat"] = [True]
    df["is_shallow_closure"] = [True]

    with patch("services.rootcause_service.settings.GEMINI_API_KEY", ""):
        res, mode = analyze_cluster_root_causes(df, {0: "Water Pressure & Pump"})
    assert mode == "rule_based"
    assert "Pump" in res[0]["issue_title"]
    assert len(res[0]["recommended_actions"]) >= 2

