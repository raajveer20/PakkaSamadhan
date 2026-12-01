import React, { useId, useState } from "react";
import PropTypes from "prop-types";
import { Table } from "lucide-react";

/**
 * Wraps a Recharts visualization with an accessible summary and a toggleable data table
 * so screen-reader and keyboard users have full access to the underlying numbers.
 */
export default function ChartWithTable({
  title,
  summary,
  columns = [],
  rows = [],
  height = 290,
  children,
}) {
  const [showTable, setShowTable] = useState(false);
  const tableId = useId();
  const descId = useId();

  return (
    <div className="chart-block">
      <div className="chart-toolbar">
        <p id={descId} className="sr-only">
          {summary}
        </p>
        {rows.length > 0 && (
          <button
            type="button"
            className="btn btn-sm"
            aria-expanded={showTable}
            aria-controls={tableId}
            onClick={() => setShowTable((v) => !v)}
          >
            <Table size={14} aria-hidden="true" />
            <span>{showTable ? "Hide data table" : "View data table"}</span>
          </button>
        )}
      </div>

      <div
        role="img"
        aria-label={title}
        aria-describedby={descId}
        style={{ width: "100%", height }}
      >
        {children}
      </div>

      {showTable && rows.length > 0 && (
        <div id={tableId} className="table-wrap" role="region" tabIndex={0} aria-label={`${title} data table`} style={{ marginTop: 12 }}>
          <table className="data-table">
            <caption className="sr-only">{title} — tabular values</caption>
            <thead>
              <tr>
                {columns.map((col) => (
                  <th key={col.key} scope="col">
                    {col.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, idx) => (
                <tr key={idx}>
                  {columns.map((col, cIdx) =>
                    cIdx === 0 ? (
                      <th key={col.key} scope="row">
                        {row[col.key]}
                      </th>
                    ) : (
                      <td key={col.key}>{row[col.key]}</td>
                    )
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

ChartWithTable.propTypes = {
  title: PropTypes.string.isRequired,
  summary: PropTypes.string.isRequired,
  columns: PropTypes.arrayOf(
    PropTypes.shape({
      key: PropTypes.string.isRequired,
      label: PropTypes.string.isRequired,
    })
  ),
  rows: PropTypes.arrayOf(PropTypes.objectOf(PropTypes.oneOfType([PropTypes.string, PropTypes.number]))),
  height: PropTypes.number,
  children: PropTypes.node.isRequired,
};
