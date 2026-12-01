import React from "react";

export function SeverityBadge({ level = "low" }) {
  const norm = String(level).toLowerCase();
  const cls =
    norm === "high"
      ? "badge-severity-high"
      : norm === "medium"
        ? "badge-severity-medium"
        : "badge-severity-low";
  return <span className={`badge ${cls}`}>{norm} severity</span>;
}

export function ConfidenceBadge({ level = "medium" }) {
  const norm = String(level).toLowerCase();
  const cls =
    norm === "high"
      ? "badge-confidence-high"
      : norm === "medium"
        ? "badge-confidence-medium"
        : "badge-confidence-low";
  return <span className={`badge ${cls}`}>{norm} confidence</span>;
}

export function StatusBadge({ status = "open" }) {
  const norm = String(status).toLowerCase();
  const cls =
    norm === "reopened"
      ? "badge-status-reopened"
      : norm === "closed"
        ? "badge-status-closed"
        : "badge-status-open";
  return <span className={`badge ${cls}`}>{norm}</span>;
}

