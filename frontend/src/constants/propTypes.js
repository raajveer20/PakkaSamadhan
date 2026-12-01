import PropTypes from "prop-types";

export const TrendPointShape = PropTypes.shape({
  period: PropTypes.string.isRequired,
  total: PropTypes.number.isRequired,
  repeats: PropTypes.number.isRequired,
  reopened: PropTypes.number.isRequired,
});

export const TopClusterShape = PropTypes.shape({
  id: PropTypes.number.isRequired,
  label: PropTypes.string.isRequired,
  issue_title: PropTypes.string.isRequired,
  count: PropTypes.number.isRequired,
  repeat_rate: PropTypes.number.isRequired,
  reopen_rate: PropTypes.number.isRequired,
  severity: PropTypes.string.isRequired,
});

export const SummaryShape = PropTypes.shape({
  total_complaints: PropTypes.number.isRequired,
  repeat_complaints: PropTypes.number.isRequired,
  repeat_rate: PropTypes.number.isRequired,
  recurring_issues_count: PropTypes.number.isRequired,
  open_alerts_count: PropTypes.number.isRequired,
  reopened_count: PropTypes.number.isRequired,
  reopen_rate: PropTypes.number.isRequired,
  avg_closure_quality: PropTypes.number.isRequired,
  llm_mode: PropTypes.string.isRequired,
  embedding_mode: PropTypes.string.isRequired,
  dataset_name: PropTypes.string.isRequired,
  top_clusters: PropTypes.arrayOf(TopClusterShape).isRequired,
  trend: PropTypes.arrayOf(TrendPointShape).isRequired,
});

export const WardHotspotShape = PropTypes.shape({
  ward: PropTypes.string.isRequired,
  zone: PropTypes.string.isRequired,
  lat: PropTypes.number.isRequired,
  lng: PropTypes.number.isRequired,
  grid_row: PropTypes.number.isRequired,
  grid_col: PropTypes.number.isRequired,
  total_complaints: PropTypes.number.isRequired,
  repeat_complaints: PropTypes.number.isRequired,
  repeat_rate: PropTypes.number.isRequired,
  reopen_rate: PropTypes.number.isRequired,
  top_category: PropTypes.string.isRequired,
  top_cluster_id: PropTypes.number.isRequired,
  top_cluster_label: PropTypes.string.isRequired,
  severity: PropTypes.string.isRequired,
});

export const MatrixCellShape = PropTypes.shape({
  ward: PropTypes.string.isRequired,
  category: PropTypes.string.isRequired,
  count: PropTypes.number.isRequired,
  repeat_count: PropTypes.number.isRequired,
  repeat_rate: PropTypes.number.isRequired,
});

export const HotspotsShape = PropTypes.shape({
  wards: PropTypes.arrayOf(WardHotspotShape).isRequired,
  categories: PropTypes.arrayOf(PropTypes.string).isRequired,
  matrix: PropTypes.arrayOf(MatrixCellShape).isRequired,
});

export const ClusterListItemShape = PropTypes.shape({
  id: PropTypes.number.isRequired,
  label: PropTypes.string.isRequired,
  issue_title: PropTypes.string.isRequired,
  category: PropTypes.string.isRequired,
  count: PropTypes.number.isRequired,
  repeat_count: PropTypes.number.isRequired,
  repeat_rate: PropTypes.number.isRequired,
  reopen_rate: PropTypes.number.isRequired,
  shallow_closure_rate: PropTypes.number.isRequired,
  affected_wards: PropTypes.arrayOf(PropTypes.string).isRequired,
  top_departments: PropTypes.arrayOf(PropTypes.string).isRequired,
  confidence: PropTypes.string.isRequired,
  severity: PropTypes.string.isRequired,
  trend_direction: PropTypes.string.isRequired,
  root_cause_preview: PropTypes.string.isRequired,
});

export const AlertItemShape = PropTypes.shape({
  id: PropTypes.string.isRequired,
  cluster_id: PropTypes.number.isRequired,
  cluster_label: PropTypes.string.isRequired,
  issue_title: PropTypes.string.isRequired,
  severity: PropTypes.string.isRequired,
  z_score: PropTypes.number.isRequired,
  current_weekly_volume: PropTypes.number.isRequired,
  baseline_weekly_avg: PropTypes.number.isRequired,
  pct_increase: PropTypes.number.isRequired,
  affected_wards: PropTypes.arrayOf(PropTypes.string).isRequired,
  department: PropTypes.string.isRequired,
  summary: PropTypes.string.isRequired,
  recommended_action: PropTypes.string.isRequired,
  weekly_series: PropTypes.arrayOf(
    PropTypes.shape({
      week: PropTypes.string.isRequired,
      count: PropTypes.number.isRequired,
      baseline: PropTypes.number.isRequired,
    })
  ).isRequired,
});

export const AlertsDataShape = PropTypes.shape({
  alerts: PropTypes.arrayOf(AlertItemShape).isRequired,
  total_alerts: PropTypes.number.isRequired,
});

export const DepartmentMetricShape = PropTypes.shape({
  department: PropTypes.string.isRequired,
  total_complaints: PropTypes.number.isRequired,
  open_count: PropTypes.number.isRequired,
  closed_count: PropTypes.number.isRequired,
  reopened_count: PropTypes.number.isRequired,
  reopen_rate: PropTypes.number.isRequired,
  repeat_count: PropTypes.number.isRequired,
  repeat_rate: PropTypes.number.isRequired,
  shallow_closure_count: PropTypes.number.isRequired,
  shallow_closure_rate: PropTypes.number.isRequired,
  closure_quality_score: PropTypes.number.isRequired,
  avg_resolution_days: PropTypes.number.isRequired,
  top_shallow_remarks: PropTypes.arrayOf(
    PropTypes.shape({ remark: PropTypes.string.isRequired, count: PropTypes.number.isRequired })
  ).isRequired,
  quality_tier: PropTypes.string.isRequired,
});

export const DepartmentsDataShape = PropTypes.shape({
  departments: PropTypes.arrayOf(DepartmentMetricShape).isRequired,
});

export const ComplaintSampleShape = PropTypes.shape({
  id: PropTypes.string.isRequired,
  complaint_text: PropTypes.string.isRequired,
  category: PropTypes.string.isRequired,
  ward: PropTypes.string.isRequired,
  department: PropTypes.string.isRequired,
  date_filed: PropTypes.string.isRequired,
  date_closed: PropTypes.string,
  status: PropTypes.string.isRequired,
  resolution_remark: PropTypes.string.isRequired,
  citizen_id: PropTypes.string.isRequired,
  repeat_count: PropTypes.number.isRequired,
  is_repeat: PropTypes.bool,
  repeat_reasons: PropTypes.arrayOf(PropTypes.string),
});

export const ClusterDetailShape = PropTypes.shape({
  id: PropTypes.number.isRequired,
  label: PropTypes.string.isRequired,
  issue_title: PropTypes.string.isRequired,
  category: PropTypes.string.isRequired,
  count: PropTypes.number.isRequired,
  repeat_count: PropTypes.number.isRequired,
  repeat_rate: PropTypes.number.isRequired,
  reopen_rate: PropTypes.number.isRequired,
  shallow_closure_rate: PropTypes.number.isRequired,
  root_cause: PropTypes.string.isRequired,
  evidence: PropTypes.arrayOf(PropTypes.string).isRequired,
  confidence: PropTypes.string.isRequired,
  severity: PropTypes.string.isRequired,
  affected_wards: PropTypes.arrayOf(PropTypes.string).isRequired,
  top_departments: PropTypes.arrayOf(PropTypes.string).isRequired,
  recommended_actions: PropTypes.arrayOf(PropTypes.string).isRequired,
  preventive_measures: PropTypes.arrayOf(PropTypes.string).isRequired,
  timeline: PropTypes.arrayOf(TrendPointShape).isRequired,
  sample_complaints: PropTypes.arrayOf(ComplaintSampleShape).isRequired,
});

export const TriageResultShape = PropTypes.shape({
  matched_cluster_id: PropTypes.number.isRequired,
  matched_cluster_label: PropTypes.string.isRequired,
  issue_title: PropTypes.string.isRequired,
  category: PropTypes.string.isRequired,
  department: PropTypes.string.isRequired,
  similarity_score: PropTypes.number.isRequired,
  is_likely_repeat: PropTypes.bool.isRequired,
  repeat_reasons: PropTypes.arrayOf(PropTypes.string).isRequired,
  cluster_repeat_rate: PropTypes.number.isRequired,
  root_cause: PropTypes.string.isRequired,
  suggested_fix: PropTypes.string.isRequired,
  recommended_actions: PropTypes.arrayOf(PropTypes.string).isRequired,
  preventive_measures: PropTypes.arrayOf(PropTypes.string).isRequired,
  similar_past_complaints: PropTypes.arrayOf(
    PropTypes.shape({
      id: PropTypes.string.isRequired,
      complaint_text: PropTypes.string.isRequired,
      ward: PropTypes.string.isRequired,
      status: PropTypes.string.isRequired,
      date_filed: PropTypes.string.isRequired,
      resolution_remark: PropTypes.string.isRequired,
      similarity: PropTypes.number.isRequired,
    })
  ).isRequired,
});
