import React from "react";
import PropTypes from "prop-types";
import { MatrixCellShape, WardHotspotShape } from "../constants/propTypes";

export function getHeatClass(value, maxVal) {
  if (!value || maxVal <= 0) return "heat-0";
  const ratio = value / maxVal;
  if (ratio >= 0.75) return "heat-4";
  if (ratio >= 0.5) return "heat-3";
  if (ratio >= 0.25) return "heat-2";
  return "heat-1";
}

export default function WardCategoryMatrix({ wards, categories, matrix }) {
  const maxMatrixCount = Math.max(...matrix.map((m) => m.count), 1);
  const cellLookup = {};
  matrix.forEach((m) => {
    cellLookup[`${m.ward}__${m.category}`] = m;
  });

  return (
    <section className="card" aria-labelledby="matrix-heading">
      <div className="card-header">
        <div>
          <h2 id="matrix-heading" className="card-title">
            Ward × Category Matrix
          </h2>
          <p className="card-subtitle">
            Complaint volume &amp; repeat concentration across every ward and service category
          </p>
        </div>
      </div>

      <div className="table-wrap" role="region" tabIndex={0} aria-label="Ward by Category complaint matrix">
        <table className="data-table">
          <caption className="sr-only">
            Ward by service category complaint count and repeat percentage matrix
          </caption>
          <thead>
            <tr>
              <th scope="col">Ward</th>
              {categories.map((cat) => (
                <th key={cat} scope="col">
                  {cat}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {wards.map((w) => (
              <tr key={w.ward}>
                <th scope="row" style={{ fontWeight: 600, whiteSpace: "nowrap" }}>
                  {w.ward}
                </th>
                {categories.map((cat) => {
                  const cell = cellLookup[`${w.ward}__${cat}`] || { count: 0, repeat_rate: 0 };
                  const cls = getHeatClass(cell.count, maxMatrixCount);
                  return (
                    <td
                      key={cat}
                      className={`matrix-cell ${cls}`}
                      aria-label={`${w.ward}, ${cat}: ${cell.count} complaints, ${cell.repeat_rate}% repeat`}
                    >
                      {cell.count > 0 ? (
                        <div>
                          <div>{cell.count}</div>
                          <div style={{ fontSize: 10 }}>{cell.repeat_rate}% rep</div>
                        </div>
                      ) : (
                        <span aria-hidden="true">—</span>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

WardCategoryMatrix.propTypes = {
  wards: PropTypes.arrayOf(WardHotspotShape).isRequired,
  categories: PropTypes.arrayOf(PropTypes.string).isRequired,
  matrix: PropTypes.arrayOf(MatrixCellShape).isRequired,
};

