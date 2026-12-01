import React from "react";
import PropTypes from "prop-types";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import axe from "axe-core";
import App from "../App";
import OverviewPage from "../pages/OverviewPage";
import HotspotsPage from "../pages/HotspotsPage";
import IssueExplorerPage from "../pages/IssueExplorerPage";
import AlertsPage from "../pages/AlertsPage";
import TriagePage from "../pages/TriagePage";
import DepartmentsPage from "../pages/DepartmentsPage";
import { api } from "../api/client";

vi.mock("recharts", () => {
  const Stub = ({ children }) => <div data-testid="recharts-stub">{children}</div>;
  Stub.propTypes = { children: PropTypes.node };
  return {
    ResponsiveContainer: Stub,
    LineChart: Stub,
    AreaChart: Stub,
    BarChart: Stub,
    Line: () => null,
    Area: () => null,
    Bar: () => null,
    XAxis: () => null,
    YAxis: () => null,
    CartesianGrid: () => null,
    Tooltip: () => null,
    Legend: () => null,
  };
});

vi.mock("leaflet", () => ({
  default: {
    map: () => ({
      getPane: () => ({ style: {} }),
      remove: () => {},
    }),
    tileLayer: () => ({ addTo: () => {} }),
    layerGroup: () => ({ addTo: () => {}, clearLayers: () => {} }),
    divIcon: () => ({}),
    marker: () => ({ bindTooltip: () => {}, addTo: () => {} }),
  },
}));

const MOCK_SUMMARY = {
  total_complaints: 1500,
  repeat_complaints: 940,
  repeat_rate: 62.7,
  recurring_issues_count: 8,
  open_alerts_count: 2,
  reopened_count: 400,
  reopen_rate: 31.2,
  avg_closure_quality: 48.5,
  llm_mode: "rule_based",
  embedding_mode: "tfidf-svd-fallback",
  dataset_name: "complaints_seed.csv",
  top_clusters: [
    {
      id: 0,
      label: "Water Pressure & Pump",
      issue_title: "Recurring Low Water Pressure & Tri-Weekly Pump Failures",
      count: 265,
      repeat_rate: 72.1,
      reopen_rate: 44.0,
      severity: "high",
    },
  ],
  trend: [{ period: "Nov 2026", total: 140, repeats: 88, reopened: 40 }],
};

const MOCK_CLUSTERS = [
  {
    id: 0,
    label: "Water Pressure & Pump",
    issue_title: "Recurring Low Water Pressure & Tri-Weekly Pump Failures",
    category: "Water Supply",
    count: 265,
    repeat_count: 191,
    repeat_rate: 72.1,
    reopen_rate: 44.0,
    shallow_closure_rate: 78.0,
    affected_wards: ["Ward 04", "Ward 07"],
    top_departments: ["Water Works"],
    confidence: "high",
    severity: "high",
    trend_direction: "persistent",
    root_cause_preview: "Aging feeder pipeline leaks...",
  },
];

const MOCK_DETAIL = {
  ...MOCK_CLUSTERS[0],
  root_cause: "Aging feeder pipeline leaks combined with booster pump starter failures.",
  evidence: ["265 complaints clustered around pressure drops."],
  recommended_actions: ["Replace starter relay and verify PSI."],
  preventive_measures: ["Schedule 15-day preventive pump maintenance."],
  timeline: [{ period: "Nov 23", total: 18, repeats: 12, reopened: 6 }],
  ward_breakdown: [{ ward: "Ward 04", count: 140, repeat_rate: 75.0 }],
  closure_remarks_breakdown: [{ remark: "issue resolved", count: 90 }],
  sample_complaints: [
    {
      id: "GRV-00001",
      complaint_text: "Paani bilkul nahi aa raha subah se",
      category: "Water Supply",
      ward: "Ward 04",
      department: "Water Works",
      date_filed: "2026-11-20",
      date_closed: "2026-11-21",
      status: "reopened",
      resolution_remark: "issue resolved",
      citizen_id: "ANON-1a2b3c4d",
      repeat_count: 2,
      is_repeat: true,
      repeat_reasons: ["Ticket reopened after closure"],
    },
  ],
};

const MOCK_HOTSPOTS = {
  wards: [
    {
      ward: "Ward 04",
      zone: "West Zone",
      lat: 28.625,
      lng: 77.175,
      grid_row: 1,
      grid_col: 0,
      total_complaints: 180,
      repeat_complaints: 120,
      repeat_rate: 66.7,
      reopen_rate: 42.0,
      top_category: "Water Supply",
      top_cluster_id: 0,
      top_cluster_label: "Water Pressure & Pump",
      severity: "high",
    },
  ],
  categories: ["Water Supply"],
  matrix: [{ ward: "Ward 04", category: "Water Supply", count: 180, repeat_count: 120, repeat_rate: 66.7 }],
};

const MOCK_ALERTS = {
  total_alerts: 1,
  alerts: [
    {
      id: "ALT-001",
      cluster_id: 0,
      cluster_label: "Sewer & Drain Overflow",
      issue_title: "Main Sewer Trunk Siltation",
      severity: "high",
      z_score: 4.2,
      current_weekly_volume: 18,
      baseline_weekly_avg: 3.1,
      pct_increase: 480.6,
      affected_wards: ["Ward 03"],
      department: "Sanitation",
      summary: "Weekly volume surged +480.6% above baseline.",
      recommended_action: "Deploy suction jetting unit.",
      weekly_series: [{ week: "Nov 23", count: 18, baseline: 3.1 }],
    },
  ],
};

const MOCK_DEPTS = {
  departments: [
    {
      department: "Social Welfare",
      total_complaints: 175,
      open_count: 40,
      closed_count: 60,
      reopened_count: 75,
      reopen_rate: 55.6,
      repeat_count: 120,
      repeat_rate: 68.6,
      shallow_closure_count: 110,
      shallow_closure_rate: 81.5,
      closure_quality_score: 19.0,
      avg_resolution_days: 7.4,
      top_shallow_remarks: [{ remark: "forwarded", count: 40 }],
      quality_tier: "low",
    },
  ],
};

async function assertNoAxeViolations(container) {
  const results = await axe.run(container, {
    rules: {
      // Color contrast is evaluated and reported separately per project rules
      "color-contrast": { enabled: false },
      region: { enabled: false },
    },
  });
  expect(results.violations).toEqual([]);
}

describe("PakkaSamadhan Accessibility & Keyboard Navigation", () => {
  beforeEach(() => {
    window.HTMLCanvasElement.prototype.getContext = () => null;
    vi.spyOn(api, "getSummary").mockResolvedValue(MOCK_SUMMARY);
    vi.spyOn(api, "getClusters").mockResolvedValue(MOCK_CLUSTERS);
    vi.spyOn(api, "getClusterDetail").mockResolvedValue(MOCK_DETAIL);
    vi.spyOn(api, "getHotspots").mockResolvedValue(MOCK_HOTSPOTS);
    vi.spyOn(api, "getAlerts").mockResolvedValue(MOCK_ALERTS);
    vi.spyOn(api, "getDepartments").mockResolvedValue(MOCK_DEPTS);
    vi.spyOn(api, "triageComplaint").mockResolvedValue({
      matched_cluster_id: 0,
      matched_cluster_label: "Water Pressure & Pump",
      issue_title: "Recurring Low Water Pressure & Tri-Weekly Pump Failures",
      category: "Water Supply",
      department: "Water Works",
      similarity_score: 0.88,
      is_likely_repeat: true,
      repeat_reasons: ["Matches high-recurrence cluster (72.1% repeat rate)"],
      cluster_repeat_rate: 72.1,
      root_cause: "Aging feeder pipeline leaks combined with booster pump failures.",
      suggested_fix: "Replace starter relay and verify PSI.",
      recommended_actions: ["Replace starter relay and verify PSI.", "Audit line valves."],
      preventive_measures: ["Schedule 15-day preventive pump maintenance."],
      similar_past_complaints: [
        {
          id: "GRV-00001",
          complaint_text: "Paani bilkul nahi aa raha subah se",
          ward: "Ward 04",
          status: "reopened",
          date_filed: "2026-11-20",
          resolution_remark: "issue resolved",
          similarity: 0.89,
        },
      ],
    });
  });

  it("App shell has skip link, landmarks, aria-current, and passes axe", async () => {
    const { container } = render(<App />);
    await waitFor(() => expect(screen.getByText("1,500")).toBeTruthy());

    const skip = screen.getByText("Skip to main content");
    expect(skip.getAttribute("href")).toBe("#main-content");
    expect(screen.getByRole("button", { name: /overview/i }).getAttribute("aria-current")).toBe("page");

    await assertNoAxeViolations(container);
  });

  it("OverviewPage passes axe and toggles accessible chart data table", async () => {
    const { container } = render(
      <OverviewPage
        summary={MOCK_SUMMARY}
        loading={false}
        error={null}
        onRetry={() => {}}
        onOpenCluster={() => {}}
        onNavigate={() => {}}
      />
    );
    await assertNoAxeViolations(container);

    const toggle = screen.getByRole("button", { name: /view data table/i });
    expect(toggle.getAttribute("aria-expanded")).toBe("false");
    fireEvent.click(toggle);
    expect(toggle.getAttribute("aria-expanded")).toBe("true");
    expect(screen.getByText("Nov 2026")).toBeTruthy();
  });

  it("HotspotsPage passes axe and updates aria-pressed on toggle", async () => {
    const { container } = render(
      <HotspotsPage
        hotspots={MOCK_HOTSPOTS}
        loading={false}
        error={null}
        onRetry={() => {}}
        onOpenCluster={() => {}}
      />
    );
    await assertNoAxeViolations(container);

    const mapBtn = screen.getByRole("button", { name: "Leaflet Map" });
    fireEvent.click(mapBtn);
    expect(mapBtn.getAttribute("aria-pressed")).toBe("true");
  });

  it("IssueExplorerPage passes axe", async () => {
    const { container } = render(
      <IssueExplorerPage
        clusters={MOCK_CLUSTERS}
        selectedClusterId={0}
        onSelectCluster={() => {}}
        loading={false}
        error={null}
        onRetry={() => {}}
      />
    );
    await waitFor(() => expect(screen.getByText("Representative Complaints")).toBeTruthy());
    await assertNoAxeViolations(container);
  });

  it("AlertsPage and DepartmentsPage pass axe", async () => {
    const alertsView = render(
      <AlertsPage
        alertsData={MOCK_ALERTS}
        loading={false}
        error={null}
        onRetry={() => {}}
        onOpenCluster={() => {}}
      />
    );
    await assertNoAxeViolations(alertsView.container);

    const deptView = render(
      <DepartmentsPage
        departmentsData={MOCK_DEPTS}
        loading={false}
        error={null}
        onRetry={() => {}}
      />
    );
    expect(screen.getByRole("progressbar")).toBeTruthy();
    await assertNoAxeViolations(deptView.container);
  });

  it("TriagePage validates form with accessible role=alert and passes axe", async () => {
    const { container } = render(<TriagePage hotspots={MOCK_HOTSPOTS} onOpenCluster={() => {}} />);
    await assertNoAxeViolations(container);

    fireEvent.click(screen.getByRole("button", { name: /analyze & match root cause/i }));
    const alert = screen.getByRole("alert");
    expect(alert.textContent).toMatch(/at least 5 characters/i);
  });

  it("navigates across pages via sidebar buttons and completes triage workflow", async () => {
    render(<App />);
    await waitFor(() => expect(screen.getByText("1,500")).toBeTruthy());

    const triageNav = screen.getByRole("button", { name: /new triage/i });
    fireEvent.click(triageNav);
    expect(triageNav.getAttribute("aria-current")).toBe("page");

    const sampleBtn = screen.getByRole("button", { name: /low water pressure \(hinglish\)/i });
    fireEvent.click(sampleBtn);
    fireEvent.click(screen.getByRole("button", { name: /analyze & match root cause/i }));

    await waitFor(() => expect(screen.getByText("Likely Repeat Complaint")).toBeTruthy());
    fireEvent.click(screen.getByRole("button", { name: /open full cluster profile/i }));

    await waitFor(() => expect(screen.getByText("Representative Complaints")).toBeTruthy());
    expect(screen.getByRole("button", { name: /issue explorer/i }).getAttribute("aria-current")).toBe("page");
  });
});
