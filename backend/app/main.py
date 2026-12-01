from contextlib import asynccontextmanager
import io
import logging
from pathlib import Path
from typing import Annotated
import pandas as pd
from fastapi import FastAPI, HTTPException, Path as ApiPath, Request, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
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
from app.rate_limit import SlidingWindowRateLimiter
from services.data_service import normalize_dataframe
from services.pipeline_service import (
    state,
    load_or_build_cache,
    run_full_pipeline,
    triage_new_complaint,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

rate_limiter = SlidingWindowRateLimiter(window_seconds=settings.RATE_LIMIT_WINDOW_SEC)

CSP_HEADER = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: https://*.tile.openstreetmap.org; "
    "connect-src 'self'; "
    "font-src 'self' data:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'"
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
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.middleware("http")
async def security_headers_and_rate_limit(request: Request, call_next):
    """Apply sliding-window rate limits to /api routes and security headers to all responses."""
    path = request.url.path
    if settings.RATE_LIMIT_ENABLED and path.startswith("/api/") and request.method != "OPTIONS":
        client_ip = request.client.host if request.client else "unknown"
        if path in ("/api/upload", "/api/reanalyze"):
            bucket, limit = "mutation", settings.RATE_LIMIT_MUTATION_PER_MIN
        elif path == "/api/triage":
            bucket, limit = "triage", settings.RATE_LIMIT_TRIAGE_PER_MIN
        else:
            bucket, limit = "read", settings.RATE_LIMIT_READ_PER_MIN

        allowed, retry_after = rate_limiter.check(client_ip, bucket, limit)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please wait before retrying."},
                headers={"Retry-After": str(retry_after)},
            )

    response = await call_next(request)
    response.headers["Content-Security-Policy"] = CSP_HEADER
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    if request.url.scheme == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"


def _ensure_ready() -> None:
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
def get_cluster_detail(cluster_id: int = ApiPath(..., ge=0, le=10000)):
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
async def post_upload(file: Annotated[UploadFile, File(...)]):
    safe_name = Path(file.filename or "").name
    ext = Path(safe_name).suffix.lower()
    if not safe_name or ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")

    content_type = (file.content_type or "").split(";")[0].strip().lower()
    if content_type not in settings.ALLOWED_UPLOAD_MIME_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported file MIME type; expected CSV.")

    raw_bytes = await file.read(settings.MAX_UPLOAD_BYTES + 1)
    if len(raw_bytes) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Uploaded CSV exceeds the {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit.",
        )

    try:
        text = raw_bytes.decode("utf-8-sig")
        df = pd.read_csv(io.StringIO(text))
        df = normalize_dataframe(df, enforce_row_limit=True)
        if df.empty:
            raise HTTPException(status_code=400, detail="Uploaded CSV contains no valid complaint rows.")
    except HTTPException:
        raise
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve)) from ve
    except Exception as exc:
        logger.exception("CSV parse failed for upload '%s'", safe_name)
        raise HTTPException(
            status_code=400,
            detail="Could not parse uploaded CSV file. Please check UTF-8 encoding and headers.",
        ) from exc

    settings.ACTIVE_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.drop(columns=["date_filed_dt", "date_closed_dt"], errors="ignore").to_csv(
        settings.ACTIVE_DATA_PATH, index=False
    )

    st = run_full_pipeline(use_seed=False)
    return {
        "status": "ok",
        "message": f"Ingested {len(df)} complaints from {safe_name} and rebuilt intelligence cache.",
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
    if full_path.startswith("api/") or any(part.startswith(".") for part in Path(full_path).parts):
        raise HTTPException(status_code=404, detail="Not found")
    index_file = FRONTEND_DIST / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Not found")
    dist_root = FRONTEND_DIST.resolve()
    candidate = (dist_root / full_path).resolve()
    if full_path and candidate.is_relative_to(dist_root) and candidate.is_file():
        return FileResponse(candidate)
    return FileResponse(index_file)
