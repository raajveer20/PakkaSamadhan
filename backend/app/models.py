import re
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _clean_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = _CONTROL_CHAR_RE.sub("", value).strip()
    return cleaned or None


class TrendPoint(BaseModel):
    period: str
    total: int
    repeats: int
    reopened: int


class WardBreakdownItem(BaseModel):
    ward: str
    count: int
    repeat_rate: float


class RemarkCountItem(BaseModel):
    remark: str
    count: int


class WeeklySeriesPoint(BaseModel):
    week: str
    count: int
    baseline: float


class TopClusterSummary(BaseModel):
    id: int
    label: str
    issue_title: str
    count: int
    repeat_rate: float
    reopen_rate: float
    severity: str


class SummaryResponse(BaseModel):
    total_complaints: int
    repeat_complaints: int
    repeat_rate: float
    recurring_issues_count: int
    open_alerts_count: int
    reopened_count: int
    reopen_rate: float
    avg_closure_quality: float
    llm_mode: str
    embedding_mode: str
    dataset_name: str
    top_clusters: List[TopClusterSummary]
    trend: List[TrendPoint]


class ClusterListItem(BaseModel):
    id: int
    label: str
    issue_title: str
    category: str
    count: int
    repeat_count: int
    repeat_rate: float
    reopen_rate: float
    shallow_closure_rate: float
    affected_wards: List[str]
    top_departments: List[str]
    confidence: str
    severity: str
    trend_direction: str
    root_cause_preview: str


class ComplaintSample(BaseModel):
    id: str
    complaint_text: str
    category: str
    ward: str
    department: str
    date_filed: str
    date_closed: Optional[str] = None
    status: str
    resolution_remark: str
    citizen_id: str
    repeat_count: int
    is_repeat: bool = False
    repeat_reasons: List[str] = Field(default_factory=list)


class ClusterDetailResponse(BaseModel):
    id: int
    label: str
    issue_title: str
    category: str
    count: int
    repeat_count: int
    repeat_rate: float
    reopen_rate: float
    shallow_closure_rate: float
    root_cause: str
    evidence: List[str]
    confidence: str
    severity: str
    affected_wards: List[str]
    top_departments: List[str]
    recommended_actions: List[str]
    preventive_measures: List[str]
    timeline: List[TrendPoint]
    ward_breakdown: List[WardBreakdownItem]
    closure_remarks_breakdown: List[RemarkCountItem]
    sample_complaints: List[ComplaintSample]


class WardHotspot(BaseModel):
    ward: str
    zone: str
    lat: float
    lng: float
    grid_row: int
    grid_col: int
    total_complaints: int
    repeat_complaints: int
    repeat_rate: float
    reopen_rate: float
    top_category: str
    top_cluster_id: int
    top_cluster_label: str
    severity: str


class MatrixCell(BaseModel):
    ward: str
    category: str
    count: int
    repeat_count: int
    repeat_rate: float


class HotspotsResponse(BaseModel):
    wards: List[WardHotspot]
    categories: List[str]
    matrix: List[MatrixCell]


class AlertItem(BaseModel):
    id: str
    cluster_id: int
    cluster_label: str
    issue_title: str
    severity: str
    z_score: float
    current_weekly_volume: int
    baseline_weekly_avg: float
    pct_increase: float
    affected_wards: List[str]
    department: str
    summary: str
    recommended_action: str
    weekly_series: List[WeeklySeriesPoint]


class AlertsResponse(BaseModel):
    alerts: List[AlertItem]
    total_alerts: int


class DepartmentMetric(BaseModel):
    department: str
    total_complaints: int
    open_count: int
    closed_count: int
    reopened_count: int
    reopen_rate: float
    repeat_count: int
    repeat_rate: float
    shallow_closure_count: int
    shallow_closure_rate: float
    closure_quality_score: float
    avg_resolution_days: float
    top_shallow_remarks: List[RemarkCountItem]
    quality_tier: str


class DepartmentsResponse(BaseModel):
    departments: List[DepartmentMetric]


class TriageRequest(BaseModel):
    """Strict validated payload for incoming grievance triage."""

    model_config = ConfigDict(extra="forbid")

    complaint_text: str = Field(..., min_length=5, max_length=2000)
    category: Optional[str] = Field(default=None, max_length=80)
    ward: Optional[str] = Field(default=None, max_length=60)
    department: Optional[str] = Field(default=None, max_length=80)
    citizen_id: Optional[str] = Field(default=None, max_length=40, pattern=r"^[A-Za-z0-9_-]*$")

    @field_validator("complaint_text")
    @classmethod
    def validate_complaint_text(cls, value: str) -> str:
        cleaned = _clean_text(value)
        if not cleaned or len(cleaned) < 5:
            raise ValueError("complaint_text must contain at least 5 non-whitespace characters.")
        return cleaned

    @field_validator("category", "ward", "department", "citizen_id")
    @classmethod
    def sanitize_optional(cls, value: Optional[str]) -> Optional[str]:
        return _clean_text(value)


class SimilarComplaint(BaseModel):
    id: str
    complaint_text: str
    ward: str
    status: str
    date_filed: str
    resolution_remark: str
    similarity: float


class TriageResponse(BaseModel):
    matched_cluster_id: int
    matched_cluster_label: str
    issue_title: str
    category: str
    department: str
    similarity_score: float
    is_likely_repeat: bool
    repeat_reasons: List[str]
    cluster_repeat_rate: float
    root_cause: str
    suggested_fix: str
    recommended_actions: List[str]
    preventive_measures: List[str]
    similar_past_complaints: List[SimilarComplaint]


class ReanalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    use_seed: bool = False


class StatusActionResponse(BaseModel):
    status: str
    message: str
    total_complaints: int
    clusters_found: int
    alerts_triggered: int
