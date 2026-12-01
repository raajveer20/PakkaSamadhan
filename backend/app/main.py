from contextlib import asynccontextmanager
import io
from pathlib import Path
import pandas as pd
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.models import (
    SummaryResponse,
    ClusterListItem,
    ClusterDetailResponse,
    HotspotsResponse,
    AlertsResponse,
    DepartmentsResponse,
    TriageRequest,
    TriageResponse,
    ReanalyzeRequest,
    StatusActionResponse,
)
from services.data_service import normalize_dataframe
from services.pipeline_service import (
    state,
    load_or_build_cache,
    run_full_pipeline,
    triage_new_complaint,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    load_or_build_cache()
    yield


app = FastAPI(
    title="PakkaSamadhan API",
    description="Grievance Root-Cause Intelligence and Repeat-Complaint Prevention",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"


def _ensure_ready():
    if not state.ready:
        load_or_build_cache()


@app.get("/")
def root():
    _ensure_ready()
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {
        "service": "PakkaSamadhan API",
        "status": "ok",
        "docs": "/docs",
        "frontend": "http://localhost:5173",
    }


@app.get("/api/health")
def health():
    _ensure_ready()
    return {
        "status": "ok",
        "ready": state.ready,
        "complaints": state.summary.get("total_complaints", 0),
        "embedding_mode": state.embedding_mode,
        "llm_mode": state.llm_mode,
    }


@app.get("/api/summary", response_model=SummaryResponse)
def get_summary():
    _ensure_ready()
    return state.summary


@app.get("/api/clusters", response_model=list[ClusterListItem])
def get_clusters():
    _ensure_ready()
    return state.clusters_list


@app.get("/api/clusters/{cluster_id}", response_model=ClusterDetailResponse)
def get_cluster_detail(cluster_id: int):
    _ensure_ready()
    if cluster_id not in state.cluster_details:
        raise HTTPException(status_code=404, detail=f"Cluster {cluster_id} not found")
    return state.cluster_details[cluster_id]


@app.get("/api/hotspots", response_model=HotspotsResponse)
def get_hotspots():
    _ensure_ready()
    return state.hotspots


@app.get("/api/alerts", response_model=AlertsResponse)
def get_alerts():
    _ensure_ready()
    return {"alerts": state.alerts, "total_alerts": len(state.alerts)}


@app.get("/api/departments", response_model=DepartmentsResponse)
def get_departments():
    _ensure_ready()
    return {"departments": state.departments}


@app.post("/api/triage", response_model=TriageResponse)
def post_triage(req: TriageRequest):
    _ensure_ready()
    return triage_new_complaint(
        complaint_text=req.complaint_text,
        category=req.category,
        ward=req.ward,
        department=req.department,
        citizen_id=req.citizen_id,
    )


@app.post("/api/upload", response_model=StatusActionResponse)
async def post_upload(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")

    try:
        raw_bytes = await file.read()
        text = raw_bytes.decode("utf-8-sig")
        df = pd.read_csv(io.StringIO(text))
        df = normalize_dataframe(df)
        if df.empty:
            raise HTTPException(status_code=400, detail="Uploaded CSV contains no valid complaint rows.")
    except HTTPException:
        raise
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {exc}")

    settings.ACTIVE_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.drop(columns=["date_filed_dt", "date_closed_dt"], errors="ignore").to_csv(
        settings.ACTIVE_DATA_PATH, index=False
    )

    st = run_full_pipeline(use_seed=False)
    return {
        "status": "ok",
        "message": f"Ingested {len(df)} complaints from {file.filename} and rebuilt intelligence cache.",
        "total_complaints": st.summary["total_complaints"],
        "clusters_found": st.summary["recurring_issues_count"],
        "alerts_triggered": st.summary["open_alerts_count"],
    }


@app.post("/api/reanalyze", response_model=StatusActionResponse)
def post_reanalyze(req: ReanalyzeRequest | None = None):
    use_seed = bool(req.use_seed) if req else False
    if use_seed and settings.ACTIVE_DATA_PATH.exists():
        settings.ACTIVE_DATA_PATH.unlink()
    st = run_full_pipeline(use_seed=use_seed)
    return {
        "status": "ok",
        "message": f"Re-analyzed {st.summary['total_complaints']} complaints ({st.dataset_name}).",
        "total_complaints": st.summary["total_complaints"],
        "clusters_found": st.summary["recurring_issues_count"],
        "alerts_triggered": st.summary["open_alerts_count"],
    }


if (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")


@app.get("/{full_path:path}", include_in_schema=False)
def serve_spa(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="API endpoint not found")
    index_file = FRONTEND_DIST / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Not found")
    dist_root = FRONTEND_DIST.resolve()
    candidate = (dist_root / full_path).resolve()
    if full_path and candidate.is_relative_to(dist_root) and candidate.is_file():
        return FileResponse(candidate)
    return FileResponse(index_file)


