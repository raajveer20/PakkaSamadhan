import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  LayoutDashboard,
  MapPin,
  SearchCheck,
  BellRing,
  Sparkles,
  Building2,
  Upload,
  RefreshCw,
} from "lucide-react";
import { api } from "./api/client";
import OverviewPage from "./pages/OverviewPage";
import HotspotsPage from "./pages/HotspotsPage";
import IssueExplorerPage from "./pages/IssueExplorerPage";
import AlertsPage from "./pages/AlertsPage";
import TriagePage from "./pages/TriagePage";
import DepartmentsPage from "./pages/DepartmentsPage";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "hotspots", label: "Hotspots", icon: MapPin },
  { id: "explorer", label: "Issue Explorer", icon: SearchCheck },
  { id: "alerts", label: "Alerts", icon: BellRing },
  { id: "triage", label: "New Triage", icon: Sparkles },
  { id: "departments", label: "Departments", icon: Building2 },
];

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
  const [selectedClusterId, setSelectedClusterId] = useState(null);

  const [summary, setSummary] = useState(null);
  const [clusters, setClusters] = useState([]);
  const [hotspots, setHotspots] = useState(null);
  const [alertsData, setAlertsData] = useState(null);
  const [departmentsData, setDepartmentsData] = useState(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [busyAction, setBusyAction] = useState(false);
  const [bannerMsg, setBannerMsg] = useState(null);

  const fileInputRef = useRef(null);
  const meta = PAGE_TITLES[page] || PAGE_TITLES.overview;

  useEffect(() => {
    document.title = `${meta.title} — PakkaSamadhan`;
  }, [meta.title]);

  const fetchAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sumRes, cluRes, hotRes, altRes, depRes] = await Promise.all([
        api.getSummary(),
        api.getClusters(),
        api.getHotspots(),
        api.getAlerts(),
        api.getDepartments(),
      ]);
      setSummary(sumRes);
      setClusters(cluRes);
      setHotspots(hotRes);
      setAlertsData(altRes);
      setDepartmentsData(depRes);
      if (cluRes && cluRes.length > 0) {
        setSelectedClusterId((prev) =>
          prev !== null && cluRes.some((c) => c.id === prev) ? prev : cluRes[0].id
        );
      }
    } catch (err) {
      setError(err.message || "Failed to connect to PakkaSamadhan backend.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  const handleOpenCluster = (clusterId) => {
    setSelectedClusterId(clusterId);
    setPage("explorer");
  };

  const handleUploadClick = () => {
    if (fileInputRef.current) fileInputRef.current.click();
  };

  const handleFileChange = async (e) => {
    const file = e.target.files && e.target.files[0];
    e.target.value = "";
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".csv")) {
      setBannerMsg("Upload failed: please select a .csv file.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setBannerMsg("Upload failed: CSV file must be 5 MB or smaller.");
      return;
    }
    setBusyAction(true);
    setBannerMsg(null);
    try {
      const res = await api.uploadCsv(file);
      setBannerMsg(res.message);
      await fetchAll();
    } catch (err) {
      setBannerMsg(`Upload failed: ${err.message}`);
    } finally {
      setBusyAction(false);
    }
  };

  const handleResetSeed = async () => {
    setBusyAction(true);
    setBannerMsg(null);
    try {
      const res = await api.reanalyze(true);
      setBannerMsg(res.message);
      await fetchAll();
    } catch (err) {
      setBannerMsg(`Reanalysis failed: ${err.message}`);
    } finally {
      setBusyAction(false);
    }
  };

  const openAlertsCount = summary ? summary.open_alerts_count : 0;

  return (
    <div className="app-shell">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>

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
                onClick={() => setPage(item.id)}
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

      <div className="main-area">
        <header className="topbar">
          <div>
            <h1 className="topbar-title">{meta.title}</h1>
            <p className="topbar-sub">{meta.subtitle}</p>
          </div>
          <div className="topbar-actions">
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,text/csv"
              aria-label="Upload complaints CSV file"
              style={{ display: "none" }}
              onChange={handleFileChange}
            />
            <button
              type="button"
              className="btn"
              onClick={handleUploadClick}
              disabled={busyAction}
            >
              <Upload size={15} aria-hidden="true" />
              <span>{busyAction ? "Processing..." : "Upload CSV"}</span>
            </button>
            <button
              type="button"
              className="btn"
              onClick={handleResetSeed}
              disabled={busyAction}
              aria-label="Reset to 1,500 seeded grievances and re-run clustering"
            >
              <RefreshCw size={15} aria-hidden="true" />
              <span>Use Seed Dataset</span>
            </button>
          </div>
        </header>

        <main
          id="main-content"
          className="content"
          tabIndex={-1}
          aria-busy={loading || busyAction}
        >
          {bannerMsg && (
            <div className="banner" role="status" aria-live="polite">
              <span>{bannerMsg}</span>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => setBannerMsg(null)}
              >
                Dismiss
              </button>
            </div>
          )}

          {page === "overview" && (
            <OverviewPage
              summary={summary}
              loading={loading}
              error={error}
              onRetry={fetchAll}
              onOpenCluster={handleOpenCluster}
              onNavigate={setPage}
            />
          )}

          {page === "hotspots" && (
            <HotspotsPage
              hotspots={hotspots}
              loading={loading}
              error={error}
              onRetry={fetchAll}
              onOpenCluster={handleOpenCluster}
            />
          )}

          {page === "explorer" && (
            <IssueExplorerPage
              clusters={clusters}
              selectedClusterId={selectedClusterId}
              onSelectCluster={setSelectedClusterId}
              loading={loading}
              error={error}
              onRetry={fetchAll}
            />
          )}

          {page === "alerts" && (
            <AlertsPage
              alertsData={alertsData}
              loading={loading}
              error={error}
              onRetry={fetchAll}
              onOpenCluster={handleOpenCluster}
            />
          )}

          {page === "triage" && (
            <TriagePage hotspots={hotspots} onOpenCluster={handleOpenCluster} />
          )}

          {page === "departments" && (
            <DepartmentsPage
              departmentsData={departmentsData}
              loading={loading}
              error={error}
              onRetry={fetchAll}
            />
          )}
        </main>
      </div>
    </div>
  );
}
