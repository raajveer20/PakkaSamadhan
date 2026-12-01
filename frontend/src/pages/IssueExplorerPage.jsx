import React, { useEffect, useState } from "react";
import PropTypes from "prop-types";
import { api } from "../api/client";
import { SeverityBadge } from "../components/Badges";
import ClusterDetailPanel from "../components/ClusterDetailPanel";
import { EmptyState, ErrorState, LoadingState } from "../components/StateBox";
import { ClusterListItemShape } from "../constants/propTypes";

export default function IssueExplorerPage({
  clusters,
  selectedClusterId,
  onSelectCluster,
  loading,
  error,
  onRetry,
}) {
  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState(null);
  const [search, setSearch] = useState("");

  const activeId =
    selectedClusterId !== null && selectedClusterId !== undefined
      ? selectedClusterId
      : clusters && clusters.length > 0
        ? clusters[0].id
        : null;

  useEffect(() => {
    if (activeId === null || activeId === undefined) return;
    let cancelled = false;
    setDetailLoading(true);
    setDetailError(null);
    api
      .getClusterDetail(activeId)
      .then((res) => {
        if (!cancelled) setDetail(res);
      })
      .catch((err) => {
        if (!cancelled) setDetailError(err.message);
      })
      .finally(() => {
        if (!cancelled) setDetailLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [activeId]);

  if (loading) return <LoadingState message="Loading recurring issue clusters..." />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!clusters || clusters.length === 0) {
    return <EmptyState message="No recurring clusters detected yet." />;
  }

  const filtered = clusters.filter(
    (c) =>
      c.label.toLowerCase().includes(search.toLowerCase()) ||
      c.issue_title.toLowerCase().includes(search.toLowerCase()) ||
      c.category.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="grid-explorer">
      <section className="card" aria-labelledby="clusters-list-heading" style={{ padding: 14 }}>
        <div style={{ marginBottom: 12 }}>
          <h2 id="clusters-list-heading" className="card-title" style={{ marginBottom: 8 }}>
            Detected Clusters ({clusters.length})
          </h2>
          <label htmlFor="cluster-filter-input" className="sr-only">
            Filter clusters or categories
          </label>
          <input
            id="cluster-filter-input"
            className="input"
            type="search"
            placeholder="Filter clusters or categories..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>

        <div className="cluster-list" role="group" aria-label="Recurring issue clusters">
          {filtered.length === 0 ? (
            <EmptyState message="No clusters match your search." />
          ) : (
            filtered.map((c) => {
              const isSel = c.id === activeId;
              return (
                <button
                  type="button"
                  key={c.id}
                  aria-pressed={isSel}
                  className={`cluster-item ${isSel ? "selected" : ""}`}
                  onClick={() => onSelectCluster(c.id)}
                >
                  <span style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, marginBottom: 4, flexWrap: "wrap" }}>
                    <strong style={{ fontSize: 13.5 }}>{c.label}</strong>
                    <SeverityBadge level={c.severity} />
                  </span>
                  <span style={{ display: "block", fontSize: 12, color: "var(--text-secondary)", marginBottom: 6 }}>
                    {c.category} · {c.count} complaints
                  </span>
                  <span style={{ display: "flex", gap: 12, fontSize: 11.5, color: "var(--text-secondary)", flexWrap: "wrap" }}>
                    <span>Repeat: {c.repeat_rate}%</span>
                    <span>Reopen: {c.reopen_rate}%</span>
                    <span>Shallow: {c.shallow_closure_rate}%</span>
                  </span>
                </button>
              );
            })
          )}
        </div>
      </section>

      <section
        aria-label="Selected cluster root-cause details"
        aria-live="polite"
        aria-busy={detailLoading}
        style={{ display: "flex", flexDirection: "column", gap: 18 }}
      >
        {detailLoading ? (
          <LoadingState message="Loading root-cause analysis..." />
        ) : detailError ? (
          <ErrorState message={detailError} />
        ) : !detail ? (
          <EmptyState message="Select a cluster on the left to inspect its root cause." />
        ) : (
          <ClusterDetailPanel detail={detail} />
        )}
      </section>
    </div>
  );
}

IssueExplorerPage.propTypes = {
  clusters: PropTypes.arrayOf(ClusterListItemShape),
  selectedClusterId: PropTypes.number,
  onSelectCluster: PropTypes.func.isRequired,
  loading: PropTypes.bool,
  error: PropTypes.string,
  onRetry: PropTypes.func.isRequired,
};
