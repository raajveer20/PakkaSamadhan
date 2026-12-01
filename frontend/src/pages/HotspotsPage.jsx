import React, { useState } from "react";
import PropTypes from "prop-types";
import WardLeafletMap from "../components/WardLeafletMap";
import WardDetailCard from "../components/WardDetailCard";
import WardCategoryMatrix, { getHeatClass } from "../components/WardCategoryMatrix";
import { EmptyState, ErrorState, LoadingState } from "../components/StateBox";
import { HotspotsShape } from "../constants/propTypes";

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
                  const isSel = Boolean(activeWard && activeWard.ward === w.ward);
                  return (
                    <button
                      type="button"
                      key={w.ward}
                      onClick={() => setSelectedWard(w)}
                      aria-pressed={isSel}
                      className={`ward-tile ${getHeatClass(w.total_complaints, maxWardTotal)}${isSel ? " selected" : ""}`}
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
                  onSelectWard={setSelectedWard}
                />
              </div>
            )}
          </div>

          <WardDetailCard ward={activeWard} onOpenCluster={onOpenCluster} />
        </div>
      </section>

      <WardCategoryMatrix wards={wards} categories={categories} matrix={matrix} />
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
