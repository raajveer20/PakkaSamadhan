"""
End-to-end HTTP verification script for PakkaSamadhan backend API & pipeline.
Spawns a real Uvicorn server on port 8011 and tests all 9 FastAPI endpoints via httpx.
"""
import subprocess
import sys
import time
from pathlib import Path
import httpx

BACKEND_DIR = Path(__file__).resolve().parent.parent


def wait_for_server(base_url: str, timeout: float = 20.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(f"{base_url}/api/health", timeout=2.0)
            if r.status_code == 200:
                return r.json()
        except httpx.HTTPError:
            time.sleep(0.4)
            continue
        time.sleep(0.4)
    raise RuntimeError("Uvicorn server did not become ready within timeout.")


def _verify_read_endpoints(client: httpx.Client) -> None:
    r = client.get("/")
    assert r.status_code == 200 and "PakkaSamadhan" in r.text
    print("SPA ROOT OK:", r.status_code, "| bytes:", len(r.text))

    summary = client.get("/api/summary").json()
    assert summary["total_complaints"] == 1500 and len(summary["top_clusters"]) == 5
    print("SUMMARY:", summary["total_complaints"], "complaints |", summary["recurring_issues_count"], "clusters")

    clusters = client.get("/api/clusters").json()
    detail = client.get(f"/api/clusters/{clusters[0]['id']}").json()
    for key in ("issue_title", "root_cause", "evidence", "confidence", "affected_wards", "recommended_actions", "preventive_measures"):
        assert key in detail
    print("CLUSTER DETAIL OK:", detail["issue_title"])

    hotspots = client.get("/api/hotspots").json()
    assert len(hotspots["wards"]) == 12
    print("HOTSPOTS OK:", len(hotspots["wards"]), "wards")

    alerts = client.get("/api/alerts").json()
    assert alerts["total_alerts"] >= 1
    print("ALERTS OK:", alerts["total_alerts"], "active alerts")

    depts = client.get("/api/departments").json()["departments"]
    assert len(depts) >= 5
    print("DEPARTMENTS OK:", len(depts), "departments")


def _verify_mutations(client: httpx.Client) -> None:
    triage = client.post(
        "/api/triage",
        json={"complaint_text": "Subah se paani ka pressure bilkul zero hai Ward 04 mein, booster pump fir trip ho gaya", "ward": "Ward 04"},
    ).json()
    assert triage["is_likely_repeat"] is True
    print("TRIAGE OK:", triage["matched_cluster_label"], "| sim:", triage["similarity_score"])

    sample_csv = (
        "id,complaint_text,category,ward,department,date_filed,date_closed,status,resolution_remark,citizen_id,repeat_count\n"
        "U-1,Water pressure very low in Ward 04,Water Supply,Ward 04,Water Works,2026-11-01,2026-11-02,reopened,issue resolved,CIT-U1,2\n"
        "U-2,Paani nahi aa raha Ward 04 mein,Water Supply,Ward 04,Water Works,2026-11-05,2026-11-06,closed,issue resolved,CIT-U1,1\n"
        "U-3,Garbage van missed Monday pickup,Solid Waste,Ward 02,Sanitation,2026-11-10,2026-11-11,reopened,done,CIT-U2,1\n"
        "U-4,Kachra gadi nahi aayi Thursday ko,Solid Waste,Ward 02,Sanitation,2026-11-14,,open,,CIT-U2,1\n"
        "U-5,Streetlight failed after rain,Streetlights,Ward 06,Electrical Maintenance,2026-11-18,2026-11-19,closed,resolved,CIT-U3,0\n"
        "U-6,Pension verification pending 3 months,Welfare & Pension,Ward 05,Social Welfare,2026-11-20,,open,,CIT-U4,2\n"
    )
    up = client.post("/api/upload", files={"file": ("test_upload.csv", sample_csv.encode("utf-8"), "text/csv")}).json()
    assert up["total_complaints"] == 6
    print("UPLOAD OK:", up["message"])

    re = client.post("/api/reanalyze", json={"use_seed": True}).json()
    assert re["total_complaints"] == 1500
    print("REANALYZE RESET OK:", re["message"])


def main() -> None:
    base_url = "http://127.0.0.1:8011"
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8011"],
        cwd=str(BACKEND_DIR), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    try:
        health = wait_for_server(base_url)
        print("HEALTH:", health)
        with httpx.Client(base_url=base_url, timeout=60.0) as client:
            _verify_read_endpoints(client)
            _verify_mutations(client)
        print("ALL E2E HTTP TESTS PASSED!")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
