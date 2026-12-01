import React, { useEffect, useState } from "react";
import PropTypes from "prop-types";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";
import { api } from "../api/client";
import { ConfidenceBadge, SeverityBadge, StatusBadge } from "../components/Badges";
import ChartWithTable from "../components/ChartWithTable";
import { EmptyState, ErrorState, LoadingState } from "../components/StateBox";
import { CHART_AXIS_TICK_SM, CHART_TOOLTIP_STYLE } from "../constants/chartTheme";
import { ClusterListItemShape } from "../constants/propTypes";

export default function IssueExplorerPage({
  clusters,
  selectedClusterId,
  onSelectCluster,
  loading,
  error,
  onRetry,
}) {
  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState(null);
  const [search, setSearch] = useState("");

  const activeId =
    selectedClusterId !== null && selectedClusterId !== undefined
      ? selectedClusterId
      : clusters && clusters.length > 0
        ? clusters[0].id
        : null;

  useEffect(() => {
    if (activeId === null || activeId === undefined) return;
    let cancelled = false;
    setDetailLoading(true);
    setDetailError(null);
    api
      .getClusterDetail(activeId)
      .then((res) => {
        if (!cancelled) setDetail(res);
      })
      .catch((err) => {
        if (!cancelled) setDetailError(err.message);
      })
      .finally(() => {
        if (!cancelled) setDetailLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [activeId]);

  if (loading) return <LoadingState message="Loading recurring issue clusters..." />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!clusters || clusters.length === 0) {
    return <EmptyState message="No recurring clusters detected yet." />;
  }

  const filtered = clusters.filter(
    (c) =>
      c.label.toLowerCase().includes(search.toLowerCase()) ||
      c.issue_title.toLowerCase().includes(search.toLowerCase()) ||
      c.category.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="grid-explorer">
      <section className="card" aria-labelledby="clusters-list-heading" style={{ padding: 14 }}>
        <div style={{ marginBottom: 12 }}>
          <h2 id="clusters-list-heading" className="card-title" style={{ marginBottom: 8 }}>
            Detected Clusters ({clusters.length})
          </h2>
          <label htmlFor="cluster-filter-input" className="sr-only">
            Filter clusters or categories
          </label>
          <input
            id="cluster-filter-input"
            className="input"
            type="search"
            placeholder="Filter clusters or categories..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <div className="cluster-list" role="group" aria-label="Recurring issue clusters">
          {filtered.length === 0 ? (
            <EmptyState message="No clusters match your search." />
          ) : (
            filtered.map((c) => {
              const isSel = c.id === activeId;
              return (
                <button
                  type="button"
                  key={c.id}
                  aria-pressed={isSel}
                  className={`cluster-item ${isSel ? "selected" : ""}`}
                  onClick={() => onSelectCluster(c.id)}
                >
                  <span
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: 8,
                      marginBottom: 4,
                      flexWrap: "wrap",
                    }}
                  >
                    <strong style={{ fontSize: 13.5 }}>{c.label}</strong>
                    <SeverityBadge level={c.severity} />
                  </span>
                  <span style={{ display: "block", fontSize: 12, color: "var(--text-secondary)", marginBottom: 6 }}>
                    {c.category} · {c.count} complaints
                  </span>
                  <span style={{ display: "flex", gap: 12, fontSize: 11.5, color: "var(--text-secondary)", flexWrap: "wrap" }}>
                    <span>Repeat: {c.repeat_rate}%</span>
                    <span>Reopen: {c.reopen_rate}%</span>
                    <span>Shallow: {c.shallow_closure_rate}%</span>
                  </span>
                </button>
              );
            })
          )}
        </div>
      </section>

      <section
        aria-label="Selected cluster root-cause details"
        aria-live="polite"
        aria-busy={detailLoading}
        style={{ display: "flex", flexDirection: "column", gap: 18 }}
      >
        {detailLoading ? (
          <LoadingState message="Loading root-cause analysis..." />
        ) : detailError ? (
          <ErrorState message={detailError} />
        ) : !detail ? (
          <EmptyState message="Select a cluster on the left to inspect its root cause." />
        ) : (
          <>
            <article className="card">
              <div className="card-header">
                <div>
                  <div className="pill-row" style={{ marginBottom: 8 }}>
                    <SeverityBadge level={detail.severity} />
                    <ConfidenceBadge level={detail.confidence} />
                    <span className="tag">{detail.category}</span>
                    {detail.top_departments.map((d) => (
                      <span key={d} className="tag">
                        {d}
                      </span>
                    ))}
                  </div>
                  <h2 className="card-title" style={{ fontSize: 18 }}>
                    {detail.issue_title}
                  </h2>
                </div>
              </div>

              <div
                style={{
                  backgroundColor: "var(--bg-surface-muted)",
                  border: "1px solid var(--border-subtle)",
                  borderRadius: 10,
                  padding: 14,
                  marginBottom: 16,
                }}
              >
                <h3 style={{ margin: "0 0 4px", fontSize: 11.5, fontWeight: 700, textTransform: "uppercase", color: "var(--text-secondary)" }}>
                  Root Cause Diagnosis
                </h3>
                <p style={{ margin: 0, fontSize: 14, lineHeight: 1.55 }}>{detail.root_cause}</p>
              </div>

              <div className="grid-4" style={{ gap: 10, marginBottom: 16 }}>
                <div className="card" style={{ padding: 12 }}>
                  <div className="kpi-label">Cluster Size</div>
                  <div style={{ fontSize: 20, fontWeight: 700 }}>{detail.count}</div>
                </div>
                <div className="card" style={{ padding: 12 }}>
                  <div className="kpi-label">Repeat Rate</div>
                  <div style={{ fontSize: 20, fontWeight: 700 }}>{detail.repeat_rate}%</div>
                </div>
                <div className="card" style={{ padding: 12 }}>
                  <div className="kpi-label">Reopen Rate</div>
                  <div style={{ fontSize: 20, fontWeight: 700 }}>{detail.reopen_rate}%</div>
                </div>
                <div className="card" style={{ padding: 12 }}>
                  <div className="kpi-label">Shallow Closures</div>
                  <div style={{ fontSize: 20, fontWeight: 700 }}>{detail.shallow_closure_rate}%</div>
                </div>
              </div>

              <div className="grid-2">
                <div>
                  <h3 className="card-title" style={{ marginBottom: 8 }}>
                    Supporting Evidence
                  </h3>
                  <ul className="bullet-list">
                    {detail.evidence.map((item, idx) => (
                      <li key={idx}>{item}</li>
                    ))}
                  </ul>
                  <div style={{ marginTop: 12 }}>
                    <span style={{ fontSize: 12, color: "var(--text-secondary)" }}>Affected Wards: </span>
                    <span className="pill-row" style={{ marginTop: 6 }}>
                      {detail.affected_wards.map((w) => (
                        <span key={w} className="tag">
                          {w}
                        </span>
                      ))}
                    </span>
                  </div>
                </div>

                <div>
                  <h3 className="card-title" style={{ marginBottom: 8 }}>
                    Weekly Volume Timeline (Last 20 Weeks)
                  </h3>
                  <ChartWithTable
                    title={`${detail.label} Weekly Volume Timeline`}
                    summary={`Area chart over the last ${detail.timeline.length} weeks for ${detail.issue_title}.`}
                    columns={[
                      { key: "period", label: "Week" },
                      { key: "total", label: "Total" },
                      { key: "repeats", label: "Repeats" },
                      { key: "reopened", label: "Reopened" },
                    ]}
                    rows={detail.timeline}
                    height={190}
                  >
                    <ResponsiveContainer>
                      <AreaChart data={detail.timeline} margin={{ top: 6, right: 8, left: -16, bottom: 0 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                        <XAxis dataKey="period" tick={CHART_AXIS_TICK_SM} />
                        <YAxis tick={CHART_AXIS_TICK_SM} />
                        <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                        <Area
                          type="monotone"
                          dataKey="total"
                          name="Weekly Complaints"
                          stroke="var(--chart-1)"
                          fill="var(--chart-3)"
                          fillOpacity={0.35}
                          strokeWidth={2}
                        />
                        <Area
                          type="monotone"
                          dataKey="repeats"
                          name="Repeats"
                          stroke="var(--chart-2)"
                          fill="var(--chart-2)"
                          fillOpacity={0.2}
                          strokeWidth={1.5}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </ChartWithTable>
                </div>
              </div>
            </article>

            <div className="grid-2">
              <div className="card">
                <h3 className="card-title" style={{ marginBottom: 10 }}>
                  Recommended Source Fixes
                </h3>
                <ul className="bullet-list">
                  {detail.recommended_actions.map((act, idx) => (
                    <li key={idx}>{act}</li>
                  ))}
                </ul>
              </div>
              <div className="card">
                <h3 className="card-title" style={{ marginBottom: 10 }}>
                  Preventive Controls
                </h3>
                <ul className="bullet-list">
                  {detail.preventive_measures.map((pm, idx) => (
                    <li key={idx}>{pm}</li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <div>
                  <h3 className="card-title">Representative Complaints</h3>
                  <p className="card-subtitle">
                    Actual bilingual/varied grievances closest to the cluster centroid (citizen IDs anonymized)
                  </p>
                </div>
              </div>

              <div className="table-wrap" role="region" tabIndex={0} aria-label="Representative complaints table">
                <table className="data-table">
                  <caption className="sr-only">
                    Representative citizen complaints in the {detail.label} cluster
                  </caption>
                  <thead>
                    <tr>
                      <th scope="col">ID</th>
                      <th scope="col">Complaint Text</th>
                      <th scope="col">Ward</th>
                      <th scope="col">Filed</th>
                      <th scope="col">Status</th>
                      <th scope="col">Resolution Remark</th>
                    </tr>
                  </thead>
                  <tbody>
                    {detail.sample_complaints.map((s) => (
                      <tr key={s.id}>
                        <th scope="row" style={{ whiteSpace: "nowrap", fontWeight: 600 }}>
                          {s.id}
                        </th>
                        <td>
                          <div>{s.complaint_text}</div>
                          {s.is_repeat && s.repeat_reasons.length > 0 && (
                            <div style={{ fontSize: 11, color: "var(--text-secondary)", marginTop: 3 }}>
                              Repeat flag: {s.repeat_reasons.join(" · ")}
                            </div>
                          )}
                        </td>
                        <td style={{ whiteSpace: "nowrap" }}>{s.ward}</td>
                        <td style={{ whiteSpace: "nowrap" }}>{s.date_filed}</td>
                        <td>
                          <StatusBadge status={s.status} />
                        </td>
                        <td style={{ color: "var(--text-secondary)" }}>{s.resolution_remark}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}
      </section>
    </div>
  );
}

IssueExplorerPage.propTypes = {
  clusters: PropTypes.arrayOf(ClusterListItemShape),
  selectedClusterId: PropTypes.number,
  onSelectCluster: PropTypes.func.isRequired,
  loading: PropTypes.bool,
  error: PropTypes.string,
  onRetry: PropTypes.func.isRequired,
};
