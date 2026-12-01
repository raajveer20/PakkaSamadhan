import React from "react";
import PropTypes from "prop-types";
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
import ChartWithTable from "../components/ChartWithTable";
import { EmptyState, ErrorState, LoadingState } from "../components/StateBox";
import { CHART_AXIS_TICK, CHART_TOOLTIP_STYLE } from "../constants/chartTheme";
import { SummaryShape } from "../constants/propTypes";

export default function OverviewPage({ summary, loading, error, onRetry, onOpenCluster, onNavigate }) {
  if (loading) return <LoadingState message="Loading overview dashboard..." />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!summary) return <EmptyState message="No summary data available." />;

  const trend = summary.trend || [];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <section aria-label="Summary key metrics" className="grid-4">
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

        <button
          type="button"
          className="card card-interactive"
          onClick={() => onNavigate("alerts")}
          aria-label={`Open Early-Warning Alerts: ${summary.open_alerts_count} open alerts. View alerts page.`}
        >
          <span className="kpi-label">Open Early-Warning Alerts</span>
          <span className="kpi-value">{summary.open_alerts_count}</span>
          <span className="kpi-hint">
            Reopen rate: {summary.reopen_rate}% | Avg quality: {summary.avg_closure_quality}/100
          </span>
        </button>
      </section>

      <section aria-label="Trends and top recurring issues" className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">12-Month Grievance &amp; Repeat Trend</h2>
              <p className="card-subtitle">Monthly complaint volume vs. repeat and reopened tickets</p>
            </div>
          </div>
          {trend.length > 0 ? (
            <ChartWithTable
              title="12-Month Grievance and Repeat Trend"
              summary={`Line chart across ${trend.length} months showing ${summary.total_complaints} total complaints and ${summary.repeat_complaints} repeat complaints (${summary.repeat_rate}%).`}
              columns={[
                { key: "period", label: "Month" },
                { key: "total", label: "Total Filed" },
                { key: "repeats", label: "Repeats" },
                { key: "reopened", label: "Reopened" },
              ]}
              rows={trend}
              height={290}
            >
              <ResponsiveContainer>
                <LineChart data={trend} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                  <XAxis dataKey="period" tick={CHART_AXIS_TICK} />
                  <YAxis tick={CHART_AXIS_TICK} />
                  <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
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
            </ChartWithTable>
          ) : (
            <EmptyState message="No timeline data to chart." />
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Top 5 Recurring Issues</h2>
              <p className="card-subtitle">Select any issue cluster to inspect root cause &amp; prevention</p>
            </div>
            <button type="button" className="btn" onClick={() => onNavigate("explorer")}>
              View All Issues
            </button>
          </div>

          {summary.top_clusters && summary.top_clusters.length > 0 ? (
            <div className="table-wrap" role="region" tabIndex={0} aria-label="Top 5 recurring issues table">
              <table className="data-table">
                <caption className="sr-only">
                  Top 5 recurring grievance clusters ranked by complaint volume
                </caption>
                <thead>
                  <tr>
                    <th scope="col">Issue Cluster</th>
                    <th scope="col">Volume</th>
                    <th scope="col">Repeat %</th>
                    <th scope="col">Severity</th>
                  </tr>
                </thead>
                <tbody>
                  {summary.top_clusters.map((c) => (
                    <tr key={c.id}>
                      <td>
                        <button
                          type="button"
                          className="link-btn"
                          onClick={() => onOpenCluster(c.id)}
                        >
                          <span>{c.label}</span>
                          <span style={{ fontSize: 11.5, fontWeight: 400, color: "var(--text-secondary)" }}>
                            {c.issue_title}
                          </span>
                        </button>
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
      </section>
    </div>
  );
}

OverviewPage.propTypes = {
  summary: SummaryShape,
  loading: PropTypes.bool,
  error: PropTypes.string,
  onRetry: PropTypes.func.isRequired,
  onOpenCluster: PropTypes.func.isRequired,
  onNavigate: PropTypes.func.isRequired,
};
