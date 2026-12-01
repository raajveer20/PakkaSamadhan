import React from "react";
import PropTypes from "prop-types";
import {
  LayoutDashboard,
  MapPin,
  SearchCheck,
  BellRing,
  Sparkles,
  Building2,
} from "lucide-react";
import { SummaryShape } from "../constants/propTypes";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "hotspots", label: "Hotspots", icon: MapPin },
  { id: "explorer", label: "Issue Explorer", icon: SearchCheck },
  { id: "alerts", label: "Alerts", icon: BellRing },
  { id: "triage", label: "New Triage", icon: Sparkles },
  { id: "departments", label: "Departments", icon: Building2 },
];

export default function Sidebar({ page, onSelectPage, openAlertsCount, summary }) {
  return (
    <aside className="sidebar" aria-label="Workspace navigation and dataset status">
      <div className="brand">
        <div className="brand-mark" aria-hidden="true">
          PS
        </div>
        <div>
          <div className="brand-title">PakkaSamadhan</div>
          <span className="brand-subtitle">Root-Cause Civic Intelligence</span>
        </div>
      </div>

      <nav className="nav-list" aria-label="Primary pages">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = page === item.id;
          return (
            <button
              type="button"
              key={item.id}
              className={`nav-btn ${isActive ? "active" : ""}`}
              aria-current={isActive ? "page" : undefined}
              onClick={() => onSelectPage(item.id)}
            >
              <span className="nav-btn-left">
                <Icon size={16} aria-hidden="true" />
                <span>{item.label}</span>
              </span>
              {item.id === "alerts" && openAlertsCount > 0 && (
                <span className="nav-count" aria-label={`${openAlertsCount} open alerts`}>
                  {openAlertsCount}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      <footer className="sidebar-footer">
        {summary && (
          <>
            <div className="meta-pill">
              <div>Embeddings: {summary.embedding_mode}</div>
              <div>Analysis: {summary.llm_mode}</div>
            </div>
            <div className="meta-pill">
              Active dataset: <strong>{summary.dataset_name}</strong>
            </div>
          </>
        )}
      </footer>
    </aside>
  );
}

Sidebar.propTypes = {
  page: PropTypes.string.isRequired,
  onSelectPage: PropTypes.func.isRequired,
  openAlertsCount: PropTypes.number.isRequired,
  summary: SummaryShape,
};

