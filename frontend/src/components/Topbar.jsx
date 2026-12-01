import React, { useRef } from "react";
import PropTypes from "prop-types";
import { Upload, RefreshCw } from "lucide-react";

export default function Topbar({ title, subtitle, busyAction, onUploadFile, onResetSeed }) {
  const fileInputRef = useRef(null);

  const handleFileChange = (e) => {
    const file = e.target.files && e.target.files[0];
    e.target.value = "";
    if (file) onUploadFile(file);
  };

  return (
    <header className="topbar">
      <div>
        <h1 className="topbar-title">{title}</h1>
        <p className="topbar-sub">{subtitle}</p>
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
          onClick={() => fileInputRef.current && fileInputRef.current.click()}
          disabled={busyAction}
        >
          <Upload size={15} aria-hidden="true" />
          <span>{busyAction ? "Processing..." : "Upload CSV"}</span>
        </button>
        <button
          type="button"
          className="btn"
          onClick={onResetSeed}
          disabled={busyAction}
          aria-label="Reset to 1,500 seeded grievances and re-run clustering"
        >
          <RefreshCw size={15} aria-hidden="true" />
          <span>Use Seed Dataset</span>
        </button>
      </div>
    </header>
  );
}

Topbar.propTypes = {
  title: PropTypes.string.isRequired,
  subtitle: PropTypes.string.isRequired,
  busyAction: PropTypes.bool.isRequired,
  onUploadFile: PropTypes.func.isRequired,
  onResetSeed: PropTypes.func.isRequired,
};

