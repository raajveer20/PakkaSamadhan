const BASE = `${import.meta.env.VITE_API_URL || ""}/api`;

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, options);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data && data.detail) detail = data.detail;
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  getSummary: () => request("/summary"),
  getClusters: () => request("/clusters"),
  getClusterDetail: (id) => request(`/clusters/${id}`),
  getHotspots: () => request("/hotspots"),
  getAlerts: () => request("/alerts"),
  getDepartments: () => request("/departments"),
  triageComplaint: (payload) =>
    request("/triage", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  uploadCsv: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/upload", { method: "POST", body: form });
  },
  reanalyze: (useSeed = false) =>
    request("/reanalyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ use_seed: useSeed }),
    }),
};

