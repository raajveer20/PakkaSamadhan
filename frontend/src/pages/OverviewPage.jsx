import React from "react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import { SeverityBadge } from "../components/Badges";
import { EmptyState, ErrorState, LoadingState } from "../components/StateBox";

export default function OverviewPage({ summary, loading, error, onRetry, onOpenCluster, onNavigate }) {
  if (loading) return <LoadingState message="Loading overview dashboard..." />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!summary) return <EmptyState message="No summary data available." />;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div className="grid-4">
        <div className="card">
          <div className="kpi-label">Total Complaints</div>
          <div className="kpi-value">{summary.total_complaints.toLocaleString()}</div>
          <div className="kpi-hint">Dataset: {summary.dataset_name}</div>
        </div>

        <div className="card">
          <div className="kpi-label">Repeat Complaint Rate</div>
          <div className="kpi-value">{summary.repeat_rate}%</div>
          <div className="kpi-hint">
            {summary.repeat_complaints.toLocaleString()} repeat or reopened tickets
          </div>
        </div>

        <div className="card">
          <div className="kpi-label">Recurring Root Issues</div>
          <div className="kpi-value">{summary.recurring_issues_count}</div>
          <div className="kpi-hint">Detected via {summary.embedding_mode}</div>
        </div>

        <div
          className="card"
          style={{ cursor: "pointer" }}
          onClick={() => onNavigate("alerts")}
        >
          <div className="kpi-label">Open Early-Warning Alerts</div>
          <div className="kpi-value">{summary.open_alerts_count}</div>
          <div className="kpi-hint">
            Reopen rate: {summary.reopen_rate}% | Avg quality: {summary.avg_closure_quality}/100
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">12-Month Grievance & Repeat Trend</h2>
              <p className="card-subtitle">Monthly complaint volume vs. repeat and reopened tickets</p>
            </div>
          </div>
          {summary.trend && summary.trend.length > 0 ? (
            <div style={{ width: "100%", height: 290 }}>
              <ResponsiveContainer>
                <LineChart data={summary.trend} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                  <XAxis dataKey="period" tick={{ fill: "var(--chart-axis)", fontSize: 11 }} />
                  <YAxis tick={{ fill: "var(--chart-axis)", fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "var(--chart-tooltip-bg)",
                      borderColor: "var(--chart-tooltip-border)",
                      borderRadius: 8,
                      fontSize: 12,
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Line
                    type="monotone"
                    dataKey="total"
                    name="Total Filed"
                    stroke="var(--chart-1)"
                    strokeWidth={2.5}
                    dot={{ r: 3 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="repeats"
                    name="Repeat Complaints"
                    stroke="var(--chart-2)"
                    strokeWidth={2}
                    dot={{ r: 2.5 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="reopened"
                    name="Reopened"
                    stroke="var(--chart-3)"
                    strokeWidth={2}
                    strokeDasharray="4 4"
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState message="No timeline data to chart." />
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Top 5 Recurring Issues</h2>
              <p className="card-subtitle">Click any issue cluster to inspect root cause & prevention</p>
            </div>
            <button type="button" className="btn" onClick={() => onNavigate("explorer")}>
              View All
            </button>
          </div>

          {summary.top_clusters && summary.top_clusters.length > 0 ? (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Issue Cluster</th>
                    <th>Volume</th>
                    <th>Repeat %</th>
                    <th>Severity</th>
                  </tr>
                </thead>
                <tbody>
                  {summary.top_clusters.map((c) => (
                    <tr key={c.id} className="clickable" onClick={() => onOpenCluster(c.id)}>
                      <td>
                        <div style={{ fontWeight: 600 }}>{c.label}</div>
                        <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>{c.issue_title}</div>
                      </td>
                      <td>{c.count}</td>
                      <td>{c.repeat_rate}%</td>
                      <td>
                        <SeverityBadge level={c.severity} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <EmptyState message="No recurring clusters detected." />
          )}
        </div>
      </div>
    </div>
  );
}

