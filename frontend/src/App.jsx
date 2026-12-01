import React, { useEffect, useState } from "react";
import Sidebar from "./components/Sidebar";
import Topbar from "./components/Topbar";
import { useDashboardData } from "./hooks/useDashboardData";
import OverviewPage from "./pages/OverviewPage";
import HotspotsPage from "./pages/HotspotsPage";
import IssueExplorerPage from "./pages/IssueExplorerPage";
import AlertsPage from "./pages/AlertsPage";
import TriagePage from "./pages/TriagePage";
import DepartmentsPage from "./pages/DepartmentsPage";

const PAGE_TITLES = {
  overview: {
    title: "Grievance Root-Cause Overview",
    subtitle: "Recurring pattern detection, repeat rate, and prevention intelligence",
  },
  hotspots: {
    title: "Ward & Category Hotspots",
    subtitle: "Geographic concentration and ward × category repeat matrix",
  },
  explorer: {
    title: "Issue Explorer",
    subtitle: "Clustered grievance themes, evidence, timelines, and source-level fixes",
  },
  alerts: {
    title: "Early-Warning Alerts",
    subtitle: "Rising complaint clusters exceeding historical weekly baselines",
  },
  triage: {
    title: "New Complaint Triage",
    subtitle: "Match incoming grievances to known root causes and proven fixes",
  },
  departments: {
    title: "Department Performance",
    subtitle: "Reopen rates, shallow resolution remarks, and closure quality audit",
  },
};

export default function App() {
  const [page, setPage] = useState("overview");
  const data = useDashboardData();
  const meta = PAGE_TITLES[page] || PAGE_TITLES.overview;

  useEffect(() => {
    document.title = `${meta.title} — PakkaSamadhan`;
  }, [meta.title]);

  const handleOpenCluster = (clusterId) => {
    data.setSelectedClusterId(clusterId);
    setPage("explorer");
  };

  return (
    <div className="app-shell">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

      <Sidebar
        page={page}
        onSelectPage={setPage}
        openAlertsCount={data.summary ? data.summary.open_alerts_count : 0}
        summary={data.summary}
      />

      <div className="main-area">
        <Topbar
          title={meta.title}
          subtitle={meta.subtitle}
          busyAction={data.busyAction}
          onUploadFile={data.uploadCsvFile}
          onResetSeed={data.resetToSeed}
        />

        <main
          id="main-content"
          className="content"
          tabIndex={-1}
          aria-busy={data.loading || data.busyAction}
        >
          {data.bannerMsg && (
            <div className="banner" role="status" aria-live="polite">
              <span>{data.bannerMsg}</span>
              <button type="button" className="btn btn-sm" onClick={() => data.setBannerMsg(null)}>
                Dismiss
              </button>
            </div>
          )}

          {page === "overview" && (
            <OverviewPage
              summary={data.summary}
              loading={data.loading}
              error={data.error}
              onRetry={data.fetchAll}
              onOpenCluster={handleOpenCluster}
              onNavigate={setPage}
            />
          )}
          {page === "hotspots" && (
            <HotspotsPage
              hotspots={data.hotspots}
              loading={data.loading}
              error={data.error}
              onRetry={data.fetchAll}
              onOpenCluster={handleOpenCluster}
            />
          )}
          {page === "explorer" && (
            <IssueExplorerPage
              clusters={data.clusters}
              selectedClusterId={data.selectedClusterId}
              onSelectCluster={data.setSelectedClusterId}
              loading={data.loading}
              error={data.error}
              onRetry={data.fetchAll}
            />
          )}
          {page === "alerts" && (
            <AlertsPage
              alertsData={data.alertsData}
              loading={data.loading}
              error={data.error}
              onRetry={data.fetchAll}
              onOpenCluster={handleOpenCluster}
            />
          )}
          {page === "triage" && (
            <TriagePage hotspots={data.hotspots} onOpenCluster={handleOpenCluster} />
          )}
          {page === "departments" && (
            <DepartmentsPage
              departmentsData={data.departmentsData}
              loading={data.loading}
              error={data.error}
              onRetry={data.fetchAll}
            />
          )}
        </main>
      </div>
    </div>
  );
}
