import React from "react";
import PropTypes from "prop-types";
import {
  AlertTriangle,
  AlertCircle,
  CheckCircle2,
  ShieldCheck,
  ShieldAlert,
  Shield,
  RotateCcw,
  Clock,
} from "lucide-react";

export function SeverityBadge({ level = "low" }) {
  const norm = String(level).toLowerCase();
  const cls =
    norm === "high"
      ? "badge-severity-high"
      : norm === "medium"
        ? "badge-severity-medium"
        : "badge-severity-low";
  const Icon = norm === "high" ? AlertTriangle : norm === "medium" ? AlertCircle : CheckCircle2;
  return (
    <span className={`badge ${cls}`}>
      <Icon size={12} aria-hidden="true" />
      <span>{norm} severity</span>
    </span>
  );
}

export function ConfidenceBadge({ level = "medium" }) {
  const norm = String(level).toLowerCase();
  const cls =
    norm === "high"
      ? "badge-confidence-high"
      : norm === "medium"
        ? "badge-confidence-medium"
        : "badge-confidence-low";
  const Icon = norm === "high" ? ShieldCheck : norm === "medium" ? Shield : ShieldAlert;
  return (
    <span className={`badge ${cls}`}>
      <Icon size={12} aria-hidden="true" />
      <span>{norm} confidence</span>
    </span>
  );
}

export function StatusBadge({ status = "open" }) {
  const norm = String(status).toLowerCase();
  const cls =
    norm === "reopened"
      ? "badge-status-reopened"
      : norm === "closed"
        ? "badge-status-closed"
        : "badge-status-open";
  const Icon = norm === "reopened" ? RotateCcw : norm === "closed" ? CheckCircle2 : Clock;
  return (
    <span className={`badge ${cls}`}>
      <Icon size={12} aria-hidden="true" />
      <span>{norm}</span>
    </span>
  );
}

SeverityBadge.propTypes = { level: PropTypes.string };
ConfidenceBadge.propTypes = { level: PropTypes.string };
StatusBadge.propTypes = { status: PropTypes.string };
