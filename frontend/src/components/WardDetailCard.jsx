import React from "react";
import PropTypes from "prop-types";
import { SeverityBadge } from "./Badges";
import { WardHotspotShape } from "../constants/propTypes";

export default function WardDetailCard({ ward, onOpenCluster }) {
  if (!ward) return null;

  return (
    <article
      className="card"
      aria-live="polite"
      style={{ backgroundColor: "var(--bg-surface-muted)", boxShadow: "none" }}
    >
      <div className="card-header" style={{ marginBottom: 10 }}>
        <div>
          <h3 className="card-title">
            {ward.ward} — {ward.zone}
          </h3>
          <p className="card-subtitle">Selected ward hotspot breakdown</p>
        </div>
        <SeverityBadge level={ward.severity} />
      </div>

      <div className="grid-2" style={{ gap: 10, marginBottom: 14 }}>
        <div className="card" style={{ padding: 12 }}>
          <div className="kpi-label">Complaints</div>
          <div style={{ fontSize: 22, fontWeight: 700 }}>{ward.total_complaints}</div>
        </div>
        <div className="card" style={{ padding: 12 }}>
          <div className="kpi-label">Repeat Rate</div>
          <div style={{ fontSize: 22, fontWeight: 700 }}>{ward.repeat_rate}%</div>
        </div>
        <div className="card" style={{ padding: 12 }}>
          <div className="kpi-label">Reopen Rate</div>
          <div style={{ fontSize: 22, fontWeight: 700 }}>{ward.reopen_rate}%</div>
        </div>
        <div className="card" style={{ padding: 12 }}>
          <div className="kpi-label">Top Category</div>
          <div style={{ fontSize: 14, fontWeight: 650, marginTop: 4 }}>{ward.top_category}</div>
        </div>
      </div>

      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12, flexWrap: "wrap" }}>
        <div style={{ fontSize: 13 }}>
          <span style={{ color: "var(--text-secondary)" }}>Dominant Cluster: </span>
          <strong>{ward.top_cluster_label}</strong>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => onOpenCluster(ward.top_cluster_id)}>
          Inspect Root Cause
        </button>
      </div>
    </article>
  );
}

WardDetailCard.propTypes = {
  ward: WardHotspotShape,
  onOpenCluster: PropTypes.func.isRequired,
};

