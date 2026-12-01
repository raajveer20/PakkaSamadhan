import React from "react";

export function LoadingState({ message = "Loading grievance intelligence..." }) {
  return <div className="state-box">{message}</div>;
}

export function EmptyState({ message = "No records found for this view." }) {
  return <div className="state-box">{message}</div>;
}

export function ErrorState({ message = "Something went wrong.", onRetry }) {
  return (
    <div className="state-box">
      <div style={{ marginBottom: onRetry ? 10 : 0 }}>{message}</div>
      {onRetry && (
        <button type="button" className="btn" onClick={onRetry}>
          Retry
        </button>
      )}
    </div>
  );
}

