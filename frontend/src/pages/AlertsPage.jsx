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
} from "recharts";
import { SeverityBadge } from "../components/Badges";
import ChartWithTable from "../components/ChartWithTable";
import { EmptyState, ErrorState, LoadingState } from "../components/StateBox";
import { CHART_AXIS_TICK_SM, CHART_TOOLTIP_STYLE } from "../constants/chartTheme";
import { AlertsDataShape } from "../constants/propTypes";

export default function AlertsPage({ alertsData, loading, error, onRetry, onOpenCluster }) {
  if (loading) return <LoadingState message="Evaluating weekly baseline z-scores..." />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!alertsData || !alertsData.alerts || alertsData.alerts.length === 0) {
    return (
      <EmptyState message="No rising-volume anomalies detected right now. All clusters are within baseline." />
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      <section className="banner" aria-label="Early-warning detection threshold criteria">
        <div>
          <strong>Early-Warning Detection Active</strong> — Flagging clusters whose recent 2-week complaint velocity
          exceeds their 12-month moving baseline (z-score ≥ 1.3 or ≥ 75% surge).
        </div>
        <span className="tag">{alertsData.total_alerts} active alert(s)</span>
      </section>

      {alertsData.alerts.map((alert) => (
        <article key={alert.id} className="card" aria-labelledby={`alert-title-${alert.id}`}>
          <div className="card-header">
            <div>
              <div className="pill-row" style={{ marginBottom: 8 }}>
                <SeverityBadge level={alert.severity} />
                <span className="tag">z-score: {alert.z_score}</span>
                <span className="tag">+{alert.pct_increase}% vs baseline</span>
                <span className="tag">{alert.department}</span>
              </div>
              <h2 id={`alert-title-${alert.id}`} className="card-title" style={{ fontSize: 17 }}>
                {alert.issue_title}
              </h2>
              <p className="card-subtitle" style={{ marginTop: 4 }}>
                {alert.summary}
              </p>
            </div>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => onOpenCluster(alert.cluster_id)}
            >
              Investigate Cluster
            </button>
          </div>

          <div className="grid-2" style={{ alignItems: "center" }}>
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div className="grid-2" style={{ gap: 10 }}>
                <div className="card" style={{ padding: 12, backgroundColor: "var(--bg-surface-muted)" }}>
                  <div className="kpi-label">Recent Weekly Avg</div>
                  <div style={{ fontSize: 22, fontWeight: 700 }}>{alert.current_weekly_volume} / wk</div>
                </div>
                <div className="card" style={{ padding: 12, backgroundColor: "var(--bg-surface-muted)" }}>
                  <div className="kpi-label">12-Mo Baseline Avg</div>
                  <div style={{ fontSize: 22, fontWeight: 700 }}>{alert.baseline_weekly_avg} / wk</div>
                </div>
              </div>

              <div>
                <h3 style={{ margin: "0 0 4px", fontSize: 12, color: "var(--text-secondary)", fontWeight: 600 }}>
                  Hotspot Wards Triggering Surge
                </h3>
                <div className="pill-row">
                  {alert.affected_wards.map((w) => (
                    <span key={w} className="tag">
                      {w}
                    </span>
                  ))}
                </div>
              </div>

              <div
                style={{
                  padding: 12,
                  borderRadius: 8,
                  border: "1px solid var(--border-subtle)",
                  backgroundColor: "var(--bg-surface-muted)",
                  fontSize: 13,
                }}
              >
                <strong>Immediate Preventive Action: </strong>
                {alert.recommended_action}
              </div>
            </div>

            <ChartWithTable
              title={`${alert.issue_title} Weekly Surge`}
              summary={`Recent weekly volume ${alert.current_weekly_volume}/wk compared to 12-month baseline ${alert.baseline_weekly_avg}/wk (+${alert.pct_increase}%).`}
              columns={[
                { key: "week", label: "Week" },
                { key: "count", label: "Volume" },
                { key: "baseline", label: "Baseline" },
              ]}
              rows={alert.weekly_series}
              height={210}
            >
              <ResponsiveContainer>
                <LineChart data={alert.weekly_series} margin={{ top: 8, right: 10, left: -16, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
                  <XAxis dataKey="week" tick={CHART_AXIS_TICK_SM} />
                  <YAxis tick={CHART_AXIS_TICK_SM} />
                  <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
                  <Line
                    type="monotone"
                    dataKey="count"
                    name="Weekly Volume"
                    stroke="var(--chart-1)"
                    strokeWidth={2.5}
                    dot={{ r: 3 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="baseline"
                    name="Baseline Avg"
                    stroke="var(--chart-3)"
                    strokeDasharray="4 4"
                    strokeWidth={2}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </ChartWithTable>
          </div>
        </article>
      ))}
    </div>
  );
}

AlertsPage.propTypes = {
  alertsData: AlertsDataShape,
  loading: PropTypes.bool,
  error: PropTypes.string,
  onRetry: PropTypes.func.isRequired,
  onOpenCluster: PropTypes.func.isRequired,
};
