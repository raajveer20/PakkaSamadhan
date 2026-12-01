import React, { useState } from "react";
import { api } from "../api/client";
import { StatusBadge } from "../components/Badges";
import { EmptyState, ErrorState } from "../components/StateBox";

const SAMPLE_COMPLAINTS = [
  {
    label: "Low Water Pressure (Hinglish)",
    text: "Subah se paani ka pressure bilkul zero hai Ward 04 mein, booster pump fir trip ho gaya hai.",
    ward: "Ward 04",
    category: "Water Supply",
  },
  {
    label: "Post-Rain Streetlights",
    text: "Street lights along Station Road went completely dark right after last night's rain shower.",
    ward: "Ward 06",
    category: "Streetlights",
  },
  {
    label: "Sewer Overflow Surge",
    text: "Main sewer manhole overflowing onto Gandhi Chowk lane, construction debris blocked the drain again.",
    ward: "Ward 03",
    category: "Drainage & Sewerage",
  },
  {
    label: "Pension Verification Stuck",
    text: "Widow pension pending 4 months, submitted Aadhaar KYC twice at ward office still stuck in verification.",
    ward: "Ward 05",
    category: "Welfare & Pension",
  },
];

export default function TriagePage({ hotspots, onOpenCluster }) {
  const [complaintText, setComplaintText] = useState("");
  const [ward, setWard] = useState("");
  const [citizenId, setCitizenId] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  const wardsList = hotspots && hotspots.wards ? hotspots.wards.map((w) => w.ward) : [];

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!complaintText.trim() || complaintText.trim().length < 5) {
      setError("Please enter at least 5 characters describing the complaint.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await api.triageComplaint({
        complaint_text: complaintText.trim(),
        ward: ward || undefined,
        citizen_id: citizenId.trim() || undefined,
      });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const applySample = (sample) => {
    setComplaintText(sample.text);
    setWard(sample.ward);
    setError(null);
  };

  return (
    <div className="grid-2" style={{ alignItems: "start" }}>
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">New Complaint Triage</h2>
            <p className="card-subtitle">
              Match an incoming grievance to its semantic root-cause cluster before dispatching a shallow fix
            </p>
          </div>
        </div>

        <div style={{ marginBottom: 14 }}>
          <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 6 }}>
            Quick test examples:
          </div>
          <div className="pill-row">
            {SAMPLE_COMPLAINTS.map((s) => (
              <button
                type="button"
                key={s.label}
                className="btn"
                style={{ fontSize: 12, padding: "5px 10px" }}
                onClick={() => applySample(s)}
              >
                {s.label}
              </button>
            ))}
          </div>
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div>
            <label style={{ display: "block", fontSize: 12.5, fontWeight: 600, marginBottom: 6 }}>
              Complaint Description *
            </label>
            <textarea
              className="textarea"
              rows={4}
              placeholder="Type a new citizen complaint (English or Hinglish)..."
              value={complaintText}
              onChange={(e) => setComplaintText(e.target.value)}
            />
          </div>

          <div className="grid-2" style={{ gap: 12 }}>
            <div>
              <label style={{ display: "block", fontSize: 12.5, fontWeight: 600, marginBottom: 6 }}>
                Ward (optional)
              </label>
              <select className="select" value={ward} onChange={(e) => setWard(e.target.value)}>
                <option value="">Auto-detect / Unspecified</option>
                {wardsList.map((w) => (
                  <option key={w} value={w}>
                    {w}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label style={{ display: "block", fontSize: 12.5, fontWeight: 600, marginBottom: 6 }}>
                Citizen ID (optional)
              </label>
              <input
                className="input"
                type="text"
                placeholder="e.g. CIT-R001"
                value={citizenId}
                onChange={(e) => setCitizenId(e.target.value)}
              />
            </div>
          </div>

          {error && <ErrorState message={error} />}

          <div>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? "Analyzing & Matching..." : "Analyze & Match Root Cause"}
            </button>
          </div>
        </form>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Triage Intelligence Result</h2>
            <p className="card-subtitle">Nearest cluster, repeat risk, and proven preventive fix</p>
          </div>
        </div>

        {!result ? (
          <EmptyState message="Submit a complaint on the left (or click a quick example) to see cluster match and suggested root-cause fix." />
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <div className="pill-row">
              <span
                className={`badge ${
                  result.is_likely_repeat ? "badge-severity-high" : "badge-severity-low"
                }`}
              >
                {result.is_likely_repeat ? "Likely Repeat Complaint" : "Low Repeat Risk"}
              </span>
              <span className="tag">
                Similarity: {Math.round(result.similarity_score * 100)}%
              </span>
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
              <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                Matched Cluster: <strong>{result.matched_cluster_label}</strong> ({result.department})
              </div>
              <div style={{ fontSize: 16, fontWeight: 700, marginTop: 4 }}>{result.issue_title}</div>
              <div style={{ fontSize: 13, marginTop: 8, color: "var(--text-secondary)" }}>
                {result.root_cause}
              </div>
              <div style={{ marginTop: 10 }}>
                <button
                  type="button"
                  className="btn"
                  onClick={() => onOpenCluster(result.matched_cluster_id)}
                >
                  Open Full Cluster Profile
                </button>
              </div>
            </div>

            <div>
              <div style={{ fontSize: 12.5, fontWeight: 650, marginBottom: 6 }}>
                Repeat Risk Signals
              </div>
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
              <div style={{ fontSize: 11.5, fontWeight: 700, textTransform: "uppercase", marginBottom: 4 }}>
                Recommended Proven Fix (Do Not Just Close Ticket)
              </div>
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
              <div style={{ fontSize: 12.5, fontWeight: 650, marginBottom: 8 }}>
                Nearest Historical Complaints
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {result.similar_past_complaints.slice(0, 3).map((s) => (
                  <div
                    key={s.id}
                    style={{
                      padding: 10,
                      borderRadius: 8,
                      border: "1px solid var(--border-subtle)",
                      fontSize: 12.5,
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                      <strong>
                        {s.id} · {s.ward} ({s.date_filed})
                      </strong>
                      <StatusBadge status={s.status} />
                    </div>
                    <div style={{ color: "var(--text-secondary)" }}>{s.complaint_text}</div>
                    <div style={{ fontSize: 11.5, color: "var(--text-muted)", marginTop: 4 }}>
                      Closure remark: {s.resolution_remark} · Match {Math.round(s.similarity * 100)}%
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

