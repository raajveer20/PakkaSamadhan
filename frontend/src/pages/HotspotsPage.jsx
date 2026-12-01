import React, { useState } from "react";
import PropTypes from "prop-types";
import WardLeafletMap from "../components/WardLeafletMap";
import { SeverityBadge } from "../components/Badges";
import { EmptyState, ErrorState, LoadingState } from "../components/StateBox";
import { HotspotsShape } from "../constants/propTypes";

function getHeatClass(value, maxVal) {
  if (!value || maxVal <= 0) return "heat-0";
  const ratio = value / maxVal;
  if (ratio >= 0.75) return "heat-4";
  if (ratio >= 0.5) return "heat-3";
  if (ratio >= 0.25) return "heat-2";
  return "heat-1";
}

export default function HotspotsPage({ hotspots, loading, error, onRetry, onOpenCluster }) {
  const [viewMode, setViewMode] = useState("grid");
  const [selectedWard, setSelectedWard] = useState(null);

  if (loading) return <LoadingState message="Computing ward hotspots & category matrix..." />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!hotspots || !hotspots.wards || hotspots.wards.length === 0) {
    return <EmptyState message="No ward hotspot data available." />;
  }

  const { wards, categories, matrix } = hotspots;
  const maxWardTotal = Math.max(...wards.map((w) => w.total_complaints), 1);
  const maxMatrixCount = Math.max(...matrix.map((m) => m.count), 1);

  const cellLookup = {};
  matrix.forEach((m) => {
    cellLookup[`${m.ward}__${m.category}`] = m;
  });

  const activeWard = selectedWard || wards[0];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <section className="card" aria-labelledby="hotspot-heading">
        <div className="card-header">
          <div>
            <h2 id="hotspot-heading" className="card-title">
              Ward Repeat-Complaint Hotspots
            </h2>
            <p className="card-subtitle">
              Switch between Ward Grid heatmap and interactive Leaflet spatial map
            </p>
          </div>
          <div role="group" aria-label="Hotspot visualization mode" style={{ display: "flex", gap: 8 }}>
            <button
              type="button"
              className={`btn ${viewMode === "grid" ? "btn-primary" : ""}`}
              aria-pressed={viewMode === "grid"}
              onClick={() => setViewMode("grid")}
            >
              Ward Grid
            </button>
            <button
              type="button"
              className={`btn ${viewMode === "map" ? "btn-primary" : ""}`}
              aria-pressed={viewMode === "map"}
              onClick={() => setViewMode("map")}
            >
              Leaflet Map
            </button>
          </div>
        </div>

        <div className="grid-2" style={{ alignItems: "start" }}>
          <div>
            {viewMode === "grid" ? (
              <div className="ward-grid" role="group" aria-label="Select a ward to inspect details">
                {wards.map((w) => {
                  const heatCls = getHeatClass(w.total_complaints, maxWardTotal);
                  const isSel = Boolean(activeWard && activeWard.ward === w.ward);
                  return (
                    <button
                      type="button"
                      key={w.ward}
                      onClick={() => setSelectedWard(w)}
                      aria-pressed={isSel}
                      className={`ward-tile ${heatCls}${isSel ? " selected" : ""}`}
                    >
                      <span style={{ display: "flex", justifyContent: "space-between", width: "100%" }}>
                        <strong>{w.ward}</strong>
                        <span style={{ fontSize: 11 }}>{w.zone}</span>
                      </span>
                      <span style={{ fontSize: 18, fontWeight: 700 }}>{w.total_complaints}</span>
                      <span style={{ fontSize: 11.5 }}>
                        Repeat: {w.repeat_rate}% | Reopen: {w.reopen_rate}%
                      </span>
                    </button>
                  );
                })}
              </div>
            ) : (
              <div>
                <p className="sr-only">
                  Spatial map of {wards.length} municipal wards. The Ward Grid view and Ward by Category matrix below provide full tabular data.
                </p>
                <WardLeafletMap
                  wards={wards}
                  selectedWard={activeWard ? activeWard.ward : null}
                  onSelectWard={(w) => setSelectedWard(w)}
                />
              </div>
            )}
          </div>

          {activeWard && (
            <article
              className="card"
              aria-live="polite"
              style={{ backgroundColor: "var(--bg-surface-muted)", boxShadow: "none" }}
            >
              <div className="card-header" style={{ marginBottom: 10 }}>
                <div>
                  <h3 className="card-title">
                    {activeWard.ward} — {activeWard.zone}
                  </h3>
                  <p className="card-subtitle">Selected ward hotspot breakdown</p>
                </div>
                <SeverityBadge level={activeWard.severity} />
              </div>

              <div className="grid-2" style={{ gap: 10, marginBottom: 14 }}>
                <div className="card" style={{ padding: 12 }}>
                  <div className="kpi-label">Complaints</div>
                  <div style={{ fontSize: 22, fontWeight: 700 }}>{activeWard.total_complaints}</div>
                </div>
                <div className="card" style={{ padding: 12 }}>
                  <div className="kpi-label">Repeat Rate</div>
                  <div style={{ fontSize: 22, fontWeight: 700 }}>{activeWard.repeat_rate}%</div>
                </div>
                <div className="card" style={{ padding: 12 }}>
                  <div className="kpi-label">Reopen Rate</div>
                  <div style={{ fontSize: 22, fontWeight: 700 }}>{activeWard.reopen_rate}%</div>
                </div>
                <div className="card" style={{ padding: 12 }}>
                  <div className="kpi-label">Top Category</div>
                  <div style={{ fontSize: 14, fontWeight: 650, marginTop: 4 }}>
                    {activeWard.top_category}
                  </div>
                </div>
              </div>

              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
                <div style={{ fontSize: 13 }}>
                  <span style={{ color: "var(--text-secondary)" }}>Dominant Cluster: </span>
                  <strong>{activeWard.top_cluster_label}</strong>
                </div>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => onOpenCluster(activeWard.top_cluster_id)}
                >
                  Inspect Root Cause
                </button>
              </div>
            </article>
          )}
        </div>
      </section>

      <section className="card" aria-labelledby="matrix-heading">
        <div className="card-header">
          <div>
            <h2 id="matrix-heading" className="card-title">
              Ward × Category Matrix
            </h2>
            <p className="card-subtitle">
              Complaint volume &amp; repeat concentration across every ward and service category
            </p>
          </div>
        </div>

        <div className="table-wrap" role="region" tabIndex={0} aria-label="Ward by Category complaint matrix">
          <table className="data-table">
            <caption className="sr-only">
              Ward by service category complaint count and repeat percentage matrix
            </caption>
            <thead>
              <tr>
                <th scope="col">Ward</th>
                {categories.map((cat) => (
                  <th key={cat} scope="col">
                    {cat}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {wards.map((w) => (
                <tr key={w.ward}>
                  <th scope="row" style={{ fontWeight: 600, whiteSpace: "nowrap" }}>
                    {w.ward}
                  </th>
                  {categories.map((cat) => {
                    const cell = cellLookup[`${w.ward}__${cat}`] || { count: 0, repeat_rate: 0 };
                    const cls = getHeatClass(cell.count, maxMatrixCount);
                    return (
                      <td
                        key={cat}
                        className={`matrix-cell ${cls}`}
                        aria-label={`${w.ward}, ${cat}: ${cell.count} complaints, ${cell.repeat_rate}% repeat`}
                      >
                        {cell.count > 0 ? (
                          <div>
                            <div>{cell.count}</div>
                            <div style={{ fontSize: 10 }}>{cell.repeat_rate}% rep</div>
                          </div>
                        ) : (
                          <span aria-hidden="true">—</span>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

HotspotsPage.propTypes = {
  hotspots: HotspotsShape,
  loading: PropTypes.bool,
  error: PropTypes.string,
  onRetry: PropTypes.func.isRequired,
  onOpenCluster: PropTypes.func.isRequired,
};
