import subprocess
import sys
import time
from pathlib import Path
import httpx
import pytest

from app.config import settings

BACKEND_DIR = Path(__file__).resolve().parent.parent
BASE_URL = "http://127.0.0.1:8014"


@pytest.fixture(scope="module")
def api_client():
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8014"],
        cwd=str(BACKEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    deadline = time.time() + 20.0
    ready = False
    last_err: Exception | None = None
    while time.time() < deadline:
        try:
            r = httpx.get(f"{BASE_URL}/api/health", timeout=2.0)
            if r.status_code == 200:
                ready = True
                break
        except httpx.HTTPError as exc:
            last_err = exc
        time.sleep(0.3)

    if not ready:
        proc.terminate()
        out, _ = proc.communicate(timeout=5)
        raise RuntimeError(f"Test Uvicorn failed to start ({last_err}):\n{out}")

    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        yield client

    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def test_security_headers_and_cors_restricted(api_client: httpx.Client):
    resp = api_client.get("/api/health", headers={"Origin": "https://evil.example.com"})
    assert resp.status_code == 200
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    assert resp.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert "content-security-policy" in resp.headers
    assert "permissions-policy" in resp.headers
    assert resp.headers.get("cross-origin-opener-policy") == "same-origin"
    assert resp.headers.get("cross-origin-resource-policy") == "same-origin"
    assert "access-control-allow-origin" not in resp.headers

    ok_cors = api_client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert ok_cors.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_summary_clusters_hotspots_alerts_departments(api_client: httpx.Client):
    s = api_client.get("/api/summary")
    assert s.status_code == 200
    assert s.json()["total_complaints"] == 1500

    clusters = api_client.get("/api/clusters").json()
    assert len(clusters) >= 5

    detail = api_client.get(f"/api/clusters/{clusters[0]['id']}")
    assert detail.status_code == 200
    samples = detail.json()["sample_complaints"]
    assert len(samples) > 0
    assert all(sample["citizen_id"].startswith("ANON-") for sample in samples)

    assert api_client.get("/api/clusters/9999").status_code == 404
    assert api_client.get("/api/clusters/-1").status_code == 422
    assert api_client.get("/api/hotspots").status_code == 200
    assert api_client.get("/api/alerts").status_code == 200
    assert api_client.get("/api/departments").status_code == 200


def test_triage_validation_and_matching(api_client: httpx.Client):
    bad_short = api_client.post("/api/triage", json={"complaint_text": "hi"})
    assert bad_short.status_code == 422

    bad_cid = api_client.post(
        "/api/triage",
        json={"complaint_text": "Water pressure very low", "citizen_id": "<script>alert(1)</script>"},
    )
    assert bad_cid.status_code == 422

    extra_field = api_client.post(
        "/api/triage",
        json={"complaint_text": "Water pressure very low", "unexpected": "drop"},
    )
    assert extra_field.status_code == 422

    bad_reanalyze = api_client.post("/api/reanalyze", json={"use_seed": False, "unknown": 1})
    assert bad_reanalyze.status_code == 422

    good = api_client.post(
        "/api/triage",
        json={"complaint_text": "Paani ka pressure zero hai Ward 04 mein, pump trip ho gaya", "ward": "Ward 04"},
    )
    assert good.status_code == 200
    body = good.json()
    assert body["is_likely_repeat"] is True
    assert body["suggested_fix"]


def test_upload_rejects_bad_extension_mime_and_oversized(api_client: httpx.Client):
    bad_ext = api_client.post(
        "/api/upload",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    bad_mime = api_client.post(
        "/api/upload",
        files={"file": ("data.csv", b"complaint_text\ntest", "application/javascript")},
    )
    assert bad_mime.status_code == 400

    oversized_bytes = b"complaint_text\n" + (b"x" * (settings.MAX_UPLOAD_BYTES + 100))
    too_big = api_client.post(
        "/api/upload",
        files={"file": ("big.csv", oversized_bytes, "text/csv")},
    )
    assert too_big.status_code == 413


def test_dotfile_spa_blocked(api_client: httpx.Client):
    resp = api_client.get("/.env")
    assert resp.status_code == 404


def test_rate_limit_enforced_on_triage(api_client: httpx.Client):
    got_429 = False
    for _ in range(settings.RATE_LIMIT_TRIAGE_PER_MIN + 2):
        r = api_client.post("/api/triage", json={"complaint_text": "Water pressure low in ward 4"})
        if r.status_code == 429:
            assert "retry-after" in r.headers
            got_429 = True
            break
        assert r.status_code == 200
    assert got_429 is True
