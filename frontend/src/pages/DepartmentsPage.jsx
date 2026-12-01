import React from "react";
import PropTypes from "prop-types";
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
import { AlertTriangle, AlertCircle, CheckCircle2 } from "lucide-react";
import ChartWithTable from "../components/ChartWithTable";
import { EmptyState, ErrorState, LoadingState } from "../components/StateBox";
import { CHART_AXIS_TICK, CHART_TOOLTIP_STYLE } from "../constants/chartTheme";
import { DepartmentsDataShape } from "../constants/propTypes";

export default function DepartmentsPage({ departmentsData, loading, error, onRetry }) {
  if (loading) return <LoadingState message="Auditing department closure quality..." />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!departmentsData || !departmentsData.departments || departmentsData.departments.length === 0) {
    return <EmptyState message="No department metrics available." />;
  }

  const depts = departmentsData.departments;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <section className="card" aria-labelledby="dept-chart-heading">
        <div className="card-header">
          <div>
            <h2 id="dept-chart-heading" className="card-title">
              Department Reopen Rate vs. Shallow Closure Rate
            </h2>
            <p className="card-subtitle">
              Departments closing tickets with generic remarks (&ldquo;issue resolved&rdquo;, &ldquo;done&rdquo;) suffer the highest repeat &amp; reopen rates
            </p>
          </div>
        </div>
        <ChartWithTable
          title="Department Reopen Rate vs Shallow Closure Rate"
          summary={`Grouped bar chart comparing ${depts.length} departments on shallow closure rate, reopen rate, and repeat rate.`}
          columns={[
            { key: "department", label: "Department" },
            { key: "shallow_closure_rate", label: "Shallow %" },
            { key: "reopen_rate", label: "Reopen %" },
            { key: "repeat_rate", label: "Repeat %" },
          ]}
          rows={depts.map((d) => ({
            department: d.department,
            shallow_closure_rate: d.shallow_closure_rate,
            reopen_rate: d.reopen_rate,
            repeat_rate: d.repeat_rate,
          }))}
          height={300}
        >
          <ResponsiveContainer>
            <BarChart data={depts} margin={{ top: 10, right: 16, left: -10, bottom: 10 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--chart-grid)" />
              <XAxis dataKey="department" tick={CHART_AXIS_TICK} />
              <YAxis unit="%" tick={CHART_AXIS_TICK} />
              <Tooltip contentStyle={CHART_TOOLTIP_STYLE} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="shallow_closure_rate" name="Shallow Closure %" fill="var(--chart-2)" radius={[4, 4, 0, 0]} />
              <Bar dataKey="reopen_rate" name="Reopen Rate %" fill="var(--chart-1)" radius={[4, 4, 0, 0]} />
              <Bar dataKey="repeat_rate" name="Repeat Rate %" fill="var(--chart-3)" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </ChartWithTable>
      </section>

      <section className="card" aria-labelledby="dept-scorecard-heading">
        <div className="card-header">
          <div>
            <h2 id="dept-scorecard-heading" className="card-title">
              Closure Quality Scorecard
            </h2>
            <p className="card-subtitle">
              Sorted from lowest closure quality (highest intervention priority) to highest
            </p>
          </div>
        </div>

        <div className="table-wrap" role="region" tabIndex={0} aria-label="Department closure quality scorecard">
          <table className="data-table">
            <caption className="sr-only">
              Department performance scorecard with reopen rate, repeat rate, shallow closures, and quality score
            </caption>
            <thead>
              <tr>
                <th scope="col">Department</th>
                <th scope="col">Tickets</th>
                <th scope="col">Reopen Rate</th>
                <th scope="col">Repeat Rate</th>
                <th scope="col">Shallow Closures</th>
                <th scope="col">Avg Days</th>
                <th scope="col">Quality Score</th>
                <th scope="col">Common Shallow Remarks</th>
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
                const TierIcon =
                  d.quality_tier === "low"
                    ? AlertTriangle
                    : d.quality_tier === "medium"
                      ? AlertCircle
                      : CheckCircle2;
                return (
                  <tr key={d.department}>
                    <th scope="row" style={{ fontWeight: 650 }}>
                      {d.department}
                    </th>
                    <td>
                      {d.total_complaints}
                      <div style={{ fontSize: 11, color: "var(--text-secondary)" }}>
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
                        <span className={`badge ${badgeCls}`}>
                          <TierIcon size={12} aria-hidden="true" />
                          <span>{d.quality_tier}</span>
                        </span>
                      </div>
                      <div
                        className="progress-track"
                        role="progressbar"
                        aria-label={`${d.department} closure quality score`}
                        aria-valuenow={d.closure_quality_score}
                        aria-valuemin={0}
                        aria-valuemax={100}
                      >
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
      </section>
    </div>
  );
}

DepartmentsPage.propTypes = {
  departmentsData: DepartmentsDataShape,
  loading: PropTypes.bool,
  error: PropTypes.string,
  onRetry: PropTypes.func.isRequired,
};
