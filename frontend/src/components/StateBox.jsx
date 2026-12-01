import React from "react";
import PropTypes from "prop-types";
import { AlertTriangle, Info, Loader2 } from "lucide-react";

export function LoadingState({ message = "Loading grievance intelligence..." }) {
  return (
    <div className="state-box" role="status" aria-live="polite" aria-busy="true">
      <Loader2 size={18} className="spin-icon" aria-hidden="true" />
      <span>{message}</span>
    </div>
  );
}

export function EmptyState({ message = "No records found for this view." }) {
  return (
    <div className="state-box" role="status" aria-live="polite">
      <Info size={16} aria-hidden="true" />
      <span>{message}</span>
    </div>
  );
}

export function ErrorState({ id, message = "Something went wrong.", onRetry }) {
  return (
    <div id={id} className="state-box state-box-error" role="alert" aria-live="assertive">
      <div className="state-box-row">
        <AlertTriangle size={16} aria-hidden="true" />
        <span>Error: {message}</span>
      </div>
      {onRetry && (
        <button type="button" className="btn" onClick={onRetry} style={{ marginTop: 12 }}>
          Retry
        </button>
      )}
    </div>
  );
}

LoadingState.propTypes = { message: PropTypes.string };
EmptyState.propTypes = { message: PropTypes.string };
ErrorState.propTypes = {
  id: PropTypes.string,
  message: PropTypes.string,
  onRetry: PropTypes.func,
};
