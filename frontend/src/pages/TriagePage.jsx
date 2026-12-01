import React, { useState } from "react";
import PropTypes from "prop-types";
import { api } from "../api/client";
import TriageResultPanel from "../components/TriageResultPanel";
import { EmptyState, ErrorState } from "../components/StateBox";
import { HotspotsShape } from "../constants/propTypes";

const SAMPLE_COMPLAINTS = [
  {
    label: "Low Water Pressure (Hinglish)",
    text: "Subah se paani ka pressure bilkul zero hai Ward 04 mein, booster pump fir trip ho gaya hai.",
    ward: "Ward 04",
  },
  {
    label: "Post-Rain Streetlights",
    text: "Street lights along Station Road went completely dark right after last night's rain shower.",
    ward: "Ward 06",
  },
  {
    label: "Sewer Overflow Surge",
    text: "Main sewer manhole overflowing onto Gandhi Chowk lane, construction debris blocked the drain again.",
    ward: "Ward 03",
  },
  {
    label: "Pension Verification Stuck",
    text: "Widow pension pending 4 months, submitted Aadhaar KYC twice at ward office still stuck in verification.",
    ward: "Ward 05",
  },
];

const CITIZEN_ID_PATTERN = /^[A-Za-z0-9_-]*$/;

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
    const trimmedText = complaintText.trim();
    const trimmedCitizen = citizenId.trim();

    if (trimmedText.length < 5) {
      setError("Please enter at least 5 characters describing the complaint.");
      return;
    }
    if (trimmedText.length > 2000) {
      setError("Complaint description cannot exceed 2,000 characters.");
      return;
    }
    if (trimmedCitizen.length > 40 || !CITIZEN_ID_PATTERN.test(trimmedCitizen)) {
      setError("Citizen ID may only contain letters, numbers, hyphens, and underscores (max 40 characters).");
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const res = await api.triageComplaint({
        complaint_text: trimmedText,
        ward: ward || undefined,
        citizen_id: trimmedCitizen || undefined,
      });
      setResult(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid-2" style={{ alignItems: "start" }}>
      <section className="card" aria-labelledby="triage-form-heading">
        <div className="card-header">
          <div>
            <h2 id="triage-form-heading" className="card-title">
              New Complaint Triage
            </h2>
            <p className="card-subtitle">
              Match an incoming grievance to its semantic root-cause cluster before dispatching a shallow fix
            </p>
          </div>
        </div>

        <div style={{ marginBottom: 14 }}>
          <div id="triage-samples-label" style={{ fontSize: 12, color: "var(--text-secondary)", marginBottom: 6 }}>
            Quick test examples:
          </div>
          <div className="pill-row" role="group" aria-labelledby="triage-samples-label">
            {SAMPLE_COMPLAINTS.map((s) => (
              <button
                type="button"
                key={s.label}
                className="btn btn-sm"
                onClick={() => {
                  setComplaintText(s.text);
                  setWard(s.ward);
                  setError(null);
                }}
              >
                {s.label}
              </button>
            ))}
          </div>
        </div>

        <form onSubmit={handleSubmit} noValidate style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div>
            <label htmlFor="triage-complaint" style={{ display: "block", fontSize: 12.5, fontWeight: 600, marginBottom: 6 }}>
              Complaint Description *
            </label>
            <textarea
              id="triage-complaint"
              className="textarea"
              rows={4}
              required
              minLength={5}
              maxLength={2000}
              aria-required="true"
              aria-invalid={Boolean(error)}
              aria-describedby={error ? "triage-complaint-hint triage-form-error" : "triage-complaint-hint"}
              placeholder="Type a new citizen complaint (English or Hinglish)..."
              value={complaintText}
              onChange={(e) => setComplaintText(e.target.value)}
            />
            <p id="triage-complaint-hint" className="form-hint">
              Enter 5 to 2,000 characters in English or Hinglish.
            </p>
          </div>

          <div className="grid-2" style={{ gap: 12 }}>
            <div>
              <label htmlFor="triage-ward" style={{ display: "block", fontSize: 12.5, fontWeight: 600, marginBottom: 6 }}>
                Ward (optional)
              </label>
              <select id="triage-ward" className="select" value={ward} onChange={(e) => setWard(e.target.value)}>
                <option value="">Auto-detect / Unspecified</option>
                {wardsList.map((w) => (
                  <option key={w} value={w}>
                    {w}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="triage-citizen" style={{ display: "block", fontSize: 12.5, fontWeight: 600, marginBottom: 6 }}>
                Citizen ID (optional)
              </label>
              <input
                id="triage-citizen"
                className="input"
                type="text"
                maxLength={40}
                aria-describedby="triage-citizen-hint"
                placeholder="e.g. CIT-R001"
                value={citizenId}
                onChange={(e) => setCitizenId(e.target.value)}
              />
              <p id="triage-citizen-hint" className="form-hint">
                Used only to check repeat filings; anonymized in outputs.
              </p>
            </div>
          </div>

          {error && <ErrorState id="triage-form-error" message={error} />}

          <div>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? "Analyzing & Matching..." : "Analyze & Match Root Cause"}
            </button>
          </div>
        </form>
      </section>

      <section className="card" aria-labelledby="triage-result-heading" aria-live="polite" aria-busy={loading}>
        <div className="card-header">
          <div>
            <h2 id="triage-result-heading" className="card-title">
              Triage Intelligence Result
            </h2>
            <p className="card-subtitle">Nearest cluster, repeat risk, and proven preventive fix</p>
          </div>
        </div>

        {!result ? (
          <EmptyState message="Submit a complaint on the left (or select a quick example) to see cluster match and suggested root-cause fix." />
        ) : (
          <TriageResultPanel result={result} onOpenCluster={onOpenCluster} />
        )}
      </section>
    </div>
  );
}

TriagePage.propTypes = {
  hotspots: HotspotsShape,
  onOpenCluster: PropTypes.func.isRequired,
};
