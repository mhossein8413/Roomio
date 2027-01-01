"use client";
import { useCallback, useEffect, useState } from "react";
import { dashboardApi } from "../api/dashboardApi";
import type { OrganizationDashboard } from "../types/dashboard.types";

export function useAdminDashboard() {
  const [dashboard, setDashboard] = useState<OrganizationDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  const refresh = useCallback(() => setRefreshKey((key) => key + 1), []);
  useEffect(() => {
    let active = true;
    dashboardApi.getOrganizationOverview().then((result) => {
      if (active) { setDashboard(result); setError(null); }
    }).catch((err: unknown) => {
      if (active) setError(err instanceof Error ? err.message : "دریافت اطلاعات داشبورد ناموفق بود.");
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [refreshKey]);

  return { dashboard, loading, error, refresh };
}
