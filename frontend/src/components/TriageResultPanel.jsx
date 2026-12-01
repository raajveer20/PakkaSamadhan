import React from "react";
import PropTypes from "prop-types";
import { AlertTriangle, CheckCircle2 } from "lucide-react";
import { StatusBadge } from "./Badges";
import { TriageResultShape } from "../constants/propTypes";

export default function TriageResultPanel({ result, onOpenCluster }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      <div className="pill-row">
        <span className={`badge ${result.is_likely_repeat ? "badge-severity-high" : "badge-severity-low"}`}>
          {result.is_likely_repeat ? (
            <AlertTriangle size={12} aria-hidden="true" />
          ) : (
            <CheckCircle2 size={12} aria-hidden="true" />
          )}
          <span>{result.is_likely_repeat ? "Likely Repeat Complaint" : "Low Repeat Risk"}</span>
        </span>
        <span className="tag">Similarity: {Math.round(result.similarity_score * 100)}%</span>
        <span className="tag">Cluster Repeat Rate: {result.cluster_repeat_rate}%</span>
      </div>

      <div
        style={{
          padding: 14,
          borderRadius: 10,
          border: "1px solid var(--border-subtle)",
          backgroundColor: "var(--bg-surface-muted)",
        }}
      >
        <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
          Matched Cluster: <strong>{result.matched_cluster_label}</strong> ({result.department})
        </div>
        <h3 style={{ fontSize: 16, fontWeight: 700, margin: "4px 0 0" }}>{result.issue_title}</h3>
        <p style={{ fontSize: 13, margin: "8px 0 0", color: "var(--text-secondary)" }}>{result.root_cause}</p>
        <div style={{ marginTop: 10 }}>
          <button type="button" className="btn" onClick={() => onOpenCluster(result.matched_cluster_id)}>
            Open Full Cluster Profile
          </button>
        </div>
      </div>

      <div>
        <h3 style={{ fontSize: 12.5, fontWeight: 650, margin: "0 0 6px" }}>Repeat Risk Signals</h3>
        <ul className="bullet-list">
          {result.repeat_reasons.map((r, i) => (
            <li key={i}>{r}</li>
          ))}
        </ul>
      </div>

      <div
        style={{
          padding: 12,
          borderRadius: 8,
          border: "1px solid var(--border-strong)",
          backgroundColor: "var(--accent-soft)",
        }}
      >
        <h3 style={{ fontSize: 11.5, fontWeight: 700, textTransform: "uppercase", margin: "0 0 4px" }}>
          Recommended Proven Fix (Do Not Just Close Ticket)
        </h3>
        <div style={{ fontSize: 13.5, fontWeight: 600 }}>{result.suggested_fix}</div>
        {result.recommended_actions.length > 1 && (
          <ul className="bullet-list" style={{ marginTop: 8 }}>
            {result.recommended_actions.slice(1).map((a, idx) => (
              <li key={idx}>{a}</li>
            ))}
          </ul>
        )}
      </div>

      <div>
        <h3 style={{ fontSize: 12.5, fontWeight: 650, margin: "0 0 8px" }}>Nearest Historical Complaints</h3>
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {result.similar_past_complaints.slice(0, 3).map((s) => (
            <article
              key={s.id}
              style={{
                padding: 10,
                borderRadius: 8,
                border: "1px solid var(--border-subtle)",
                fontSize: 12.5,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4, gap: 8, flexWrap: "wrap" }}>
                <strong>
                  {s.id} · {s.ward} ({s.date_filed})
                </strong>
                <StatusBadge status={s.status} />
              </div>
              <div style={{ color: "var(--text-secondary)" }}>{s.complaint_text}</div>
              <div style={{ fontSize: 11.5, color: "var(--text-secondary)", marginTop: 4 }}>
                Closure remark: {s.resolution_remark} · Match {Math.round(s.similarity * 100)}%
              </div>
            </article>
          ))}
        </div>
      </div>
    </div>
  );
}

TriageResultPanel.propTypes = {
  result: TriageResultShape.isRequired,
  onOpenCluster: PropTypes.func.isRequired,
};

