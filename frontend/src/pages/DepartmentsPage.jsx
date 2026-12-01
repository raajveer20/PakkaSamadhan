import React from "react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import { EmptyState, ErrorState, LoadingState } from "../components/StateBox";

export default function DepartmentsPage({ departmentsData, loading, error, onRetry }) {
  if (loading) return <LoadingState message="Auditing department closure quality..." />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!departmentsData || !departmentsData.departments || departmentsData.departments.length === 0) {
    return <EmptyState message="No department metrics available." />;
  }

  const depts = departmentsData.departments;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Department Reopen Rate vs. Shallow Closure Rate</h2>
            <p className="card-subtitle">
              Departments closing tickets with generic remarks (&ldquo;issue resolved&rdquo;, &ldquo;done&rdquo;) suffer the highest repeat &amp; reopen rates
            </p>
          </div>
        </div>
        <div style={{ width: "100%", height: 300 }}>
          <ResponsiveContainer>
            <BarChart data={depts} margin={{ top: 10, right: 16, left: -10, bottom: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
              <XAxis dataKey="department" tick={{ fill: "var(--chart-axis)", fontSize: 11 }} />
              <YAxis unit="%" tick={{ fill: "var(--chart-axis)", fontSize: 11 }} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "var(--chart-tooltip-bg)",
                  borderColor: "var(--chart-tooltip-border)",
                  borderRadius: 8,
                  fontSize: 12,
                }}
              />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="shallow_closure_rate" name="Shallow Closure %" fill="var(--chart-2)" radius={[4, 4, 0, 0]} />
              <Bar dataKey="reopen_rate" name="Reopen Rate %" fill="var(--chart-1)" radius={[4, 4, 0, 0]} />
              <Bar dataKey="repeat_rate" name="Repeat Rate %" fill="var(--chart-3)" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Closure Quality Scorecard</h2>
            <p className="card-subtitle">Sorted from lowest closure quality (highest intervention priority) to highest</p>
          </div>
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Department</th>
                <th>Tickets</th>
                <th>Reopen Rate</th>
                <th>Repeat Rate</th>
                <th>Shallow Closures</th>
                <th>Avg Days</th>
                <th>Quality Score</th>
                <th>Common Shallow Remarks</th>
              </tr>
            </thead>
            <tbody>
              {depts.map((d) => {
                const badgeCls =
                  d.quality_tier === "low"
                    ? "badge-severity-high"
                    : d.quality_tier === "medium"
                      ? "badge-severity-medium"
                      : "badge-severity-low";
                return (
                  <tr key={d.department}>
                    <td style={{ fontWeight: 650 }}>{d.department}</td>
                    <td>
                      {d.total_complaints}
                      <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                        {d.reopened_count} reopened / {d.open_count} open
                      </div>
                    </td>
                    <td style={{ fontWeight: 600 }}>{d.reopen_rate}%</td>
                    <td>{d.repeat_rate}%</td>
                    <td>{d.shallow_closure_rate}%</td>
                    <td>{d.avg_resolution_days}d</td>
                    <td style={{ minWidth: 130 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                        <strong>{d.closure_quality_score}</strong>
                        <span className={`badge ${badgeCls}`}>{d.quality_tier}</span>
                      </div>
                      <div className="progress-track">
                        <div
                          className="progress-fill"
                          style={{ width: `${d.closure_quality_score}%` }}
                        />
                      </div>
                    </td>
                    <td>
                      <div className="pill-row">
                        {d.top_shallow_remarks.map((r, i) => (
                          <span key={i} className="tag">
                            &ldquo;{r.remark}&rdquo; ({r.count})
                          </span>
                        ))}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

