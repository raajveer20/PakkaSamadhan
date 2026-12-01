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


def wait_for_server(base_url: str, timeout: float = 20.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(f"{base_url}/api/health", timeout=2.0)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        time.sleep(0.4)
    raise RuntimeError("Uvicorn server did not become ready within timeout.")


def main():
    base_url = "http://127.0.0.1:8011"
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8011"],
        cwd=str(BACKEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        try:
            health = wait_for_server(base_url)
        except Exception:
            proc.terminate()
            out, _ = proc.communicate(timeout=5)
            print("SERVER LOG:\n", out)
            raise
        print("HEALTH:", health)

        with httpx.Client(base_url=base_url, timeout=60.0) as client:
            # 0. Root SPA check
            r = client.get("/")
            assert r.status_code == 200, r.text
            assert "PakkaSamadhan" in r.text
            print("SPA ROOT OK:", r.status_code, "| bytes:", len(r.text))

            # 1. Summary
            r = client.get("/api/summary")
            assert r.status_code == 200, r.text
            summary = r.json()
            print(
                "SUMMARY:",
                summary["total_complaints"],
                "complaints |",
                summary["recurring_issues_count"],
                "clusters |",
                summary["open_alerts_count"],
                "alerts | repeat_rate:",
                f"{summary['repeat_rate']}%",
            )
            assert summary["total_complaints"] == 1500
            assert len(summary["top_clusters"]) == 5
            assert summary["open_alerts_count"] >= 1

            # 2. Clusters & Cluster Detail
            r = client.get("/api/clusters")
            assert r.status_code == 200, r.text
            clusters = r.json()
            assert len(clusters) >= 5
            first_cid = clusters[0]["id"]

            r = client.get(f"/api/clusters/{first_cid}")
            assert r.status_code == 200, r.text
            detail = r.json()
            for key in [
                "issue_title",
                "root_cause",
                "evidence",
                "confidence",
                "affected_wards",
                "recommended_actions",
                "preventive_measures",
            ]:
                assert key in detail, f"Missing {key}"
            print("CLUSTER DETAIL OK:", detail["issue_title"], "| confidence:", detail["confidence"])

            # 3. Hotspots
            r = client.get("/api/hotspots")
            assert r.status_code == 200, r.text
            hotspots = r.json()
            assert len(hotspots["wards"]) == 12
            assert len(hotspots["categories"]) >= 6
            assert len(hotspots["matrix"]) == len(hotspots["wards"]) * len(hotspots["categories"])
            print("HOTSPOTS OK:", len(hotspots["wards"]), "wards x", len(hotspots["categories"]), "categories")

            # 4. Alerts
            r = client.get("/api/alerts")
            assert r.status_code == 200, r.text
            alerts = r.json()
            assert alerts["total_alerts"] >= 1
            for a in alerts["alerts"]:
                print("ALERT:", a["severity"].upper(), "|", a["issue_title"], "| z=", a["z_score"], "| +", a["pct_increase"], "%")

            # 5. Departments
            r = client.get("/api/departments")
            assert r.status_code == 200, r.text
            depts = r.json()["departments"]
            assert len(depts) >= 5
            print("DEPARTMENTS OK:", len(depts), "departments | lowest quality:", depts[0]["department"], depts[0]["closure_quality_score"])

            # 6. Triage
            r = client.post(
                "/api/triage",
                json={
                    "complaint_text": "Subah se paani ka pressure bilkul zero hai Ward 04 mein, booster pump fir trip ho gaya",
                    "ward": "Ward 04",
                },
            )
            assert r.status_code == 200, r.text
            triage = r.json()
            assert triage["is_likely_repeat"] is True
            print("TRIAGE OK:", triage["matched_cluster_label"], "| sim:", triage["similarity_score"], "| fix:", triage["suggested_fix"][:70])

            # 7. Upload CSV
            sample_csv = (
                "id,complaint_text,category,ward,department,date_filed,date_closed,status,resolution_remark,citizen_id,repeat_count\n"
                "U-1,Water pressure very low in Ward 04,Water Supply,Ward 04,Water Works,2026-11-01,2026-11-02,reopened,issue resolved,CIT-U1,2\n"
                "U-2,Paani nahi aa raha Ward 04 mein,Water Supply,Ward 04,Water Works,2026-11-05,2026-11-06,closed,issue resolved,CIT-U1,1\n"
                "U-3,Garbage van missed Monday pickup,Solid Waste,Ward 02,Sanitation,2026-11-10,2026-11-11,reopened,done,CIT-U2,1\n"
                "U-4,Kachra gadi nahi aayi Thursday ko,Solid Waste,Ward 02,Sanitation,2026-11-14,,open,,CIT-U2,1\n"
                "U-5,Streetlight failed after rain,Streetlights,Ward 06,Electrical Maintenance,2026-11-18,2026-11-19,closed,resolved,CIT-U3,0\n"
                "U-6,Pension verification pending 3 months,Welfare & Pension,Ward 05,Social Welfare,2026-11-20,,open,,CIT-U4,2\n"
            )
            r = client.post(
                "/api/upload",
                files={"file": ("test_upload.csv", sample_csv.encode("utf-8"), "text/csv")},
            )
            assert r.status_code == 200, r.text
            up = r.json()
            assert up["total_complaints"] == 6
            print("UPLOAD OK:", up["message"])

            # 8. Reset to seed via reanalyze
            r = client.post("/api/reanalyze", json={"use_seed": True})
            assert r.status_code == 200, r.text
            re = r.json()
            assert re["total_complaints"] == 1500
            print("REANALYZE RESET OK:", re["message"])

        print("ALL E2E HTTP TESTS PASSED!")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
