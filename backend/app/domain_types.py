from typing import Dict, List, Optional, TypedDict


class WardGeo(TypedDict):
    zone: str
    lat: float
    lng: float
    grid_row: int
    grid_col: int


class TrendPointDict(TypedDict):
    period: str
    total: int
    repeats: int
    reopened: int


class WeeklySeriesPoint(TypedDict):
    week: str
    count: int
    baseline: float


class WardBreakdownItem(TypedDict):
    ward: str
    count: int
    repeat_rate: float


class RemarkCountItem(TypedDict):
    remark: str
    count: int


class ClusterAnalysis(TypedDict, total=False):
    issue_title: str
    root_cause: str
    evidence: List[str]
    confidence: str
    affected_wards: List[str]
    recommended_actions: List[str]
    preventive_measures: List[str]
    label: str
    temporal_pattern: str


class ClusterSummaryInput(TypedDict):
    cluster_id: int
    label: str
    count: int
    repeat_rate: float
    reopen_rate: float
    shallow_closure_rate: float
    affected_wards: List[str]
    top_departments: List[str]
    temporal_pattern: str
    top_remarks: List[str]
    sample_texts: List[str]


class AlertDict(TypedDict):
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


class DepartmentDict(TypedDict):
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


class ComplaintSampleDict(TypedDict):
    id: str
    complaint_text: str
    category: str
    ward: str
    department: str
    date_filed: str
    date_closed: Optional[str]
    status: str
    resolution_remark: str
    citizen_id: str
    repeat_count: int
    is_repeat: bool
    repeat_reasons: List[str]


class ClusterListItemDict(TypedDict):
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


class ClusterMetricsDict(ClusterListItemDict):
    root_cause: str


class ClusterDetailDict(TypedDict):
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
    timeline: List[TrendPointDict]
    ward_breakdown: List[WardBreakdownItem]
    closure_remarks_breakdown: List[RemarkCountItem]
    sample_complaints: List[ComplaintSampleDict]


class WardHotspotDict(TypedDict):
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


class MatrixCellDict(TypedDict):
    ward: str
    category: str
    count: int
    repeat_count: int
    repeat_rate: float


class HotspotsDict(TypedDict):
    wards: List[WardHotspotDict]
    categories: List[str]
    matrix: List[MatrixCellDict]


class TopClusterDict(TypedDict):
    id: int
    label: str
    issue_title: str
    count: int
    repeat_rate: float
    reopen_rate: float
    severity: str


class SummaryDict(TypedDict):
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
    top_clusters: List[TopClusterDict]
    trend: List[TrendPointDict]


class SimilarComplaintDict(TypedDict):
    id: str
    complaint_text: str
    ward: str
    status: str
    date_filed: str
    resolution_remark: str
    similarity: float


class TriageResultDict(TypedDict):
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
    similar_past_complaints: List[SimilarComplaintDict]


CachePayload = Dict[str, object]

