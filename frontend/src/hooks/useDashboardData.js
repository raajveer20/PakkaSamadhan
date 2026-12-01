import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client";

export function useDashboardData() {
  const [summary, setSummary] = useState(null);
  const [clusters, setClusters] = useState([]);
  const [hotspots, setHotspots] = useState(null);
  const [alertsData, setAlertsData] = useState(null);
  const [departmentsData, setDepartmentsData] = useState(null);
  const [selectedClusterId, setSelectedClusterId] = useState(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [busyAction, setBusyAction] = useState(false);
  const [bannerMsg, setBannerMsg] = useState(null);

  const fetchAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sumRes, cluRes, hotRes, altRes, depRes] = await Promise.all([
        api.getSummary(),
        api.getClusters(),
        api.getHotspots(),
        api.getAlerts(),
        api.getDepartments(),
      ]);
      setSummary(sumRes);
      setClusters(cluRes);
      setHotspots(hotRes);
      setAlertsData(altRes);
      setDepartmentsData(depRes);
      if (cluRes && cluRes.length > 0) {
        setSelectedClusterId((prev) =>
          prev !== null && cluRes.some((c) => c.id === prev) ? prev : cluRes[0].id
        );
      }
    } catch (err) {
      setError(err.message || "Failed to connect to PakkaSamadhan backend.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  const uploadCsvFile = async (file) => {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".csv")) {
      setBannerMsg("Upload failed: please select a .csv file.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setBannerMsg("Upload failed: CSV file must be 5 MB or smaller.");
      return;
    }
    setBusyAction(true);
    setBannerMsg(null);
    try {
      const res = await api.uploadCsv(file);
      setBannerMsg(res.message);
      await fetchAll();
    } catch (err) {
      setBannerMsg(`Upload failed: ${err.message}`);
    } finally {
      setBusyAction(false);
    }
  };

  const resetToSeed = async () => {
    setBusyAction(true);
    setBannerMsg(null);
    try {
      const res = await api.reanalyze(true);
      setBannerMsg(res.message);
      await fetchAll();
    } catch (err) {
      setBannerMsg(`Reanalysis failed: ${err.message}`);
    } finally {
      setBusyAction(false);
    }
  };

  return {
    summary,
    clusters,
    hotspots,
    alertsData,
    departmentsData,
    selectedClusterId,
    setSelectedClusterId,
    loading,
    error,
    busyAction,
    bannerMsg,
    setBannerMsg,
    fetchAll,
    uploadCsvFile,
    resetToSeed,
  };
}

