"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { dashboardApi } from "../api/dashboardApi";
import type { StudentDashboard } from "../types/dashboard.types";

export function useStudentDashboard() {
  const [dashboard, setDashboard] =
    useState<StudentDashboard | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  const requestId = useRef(0);

  const refresh = useCallback(() => {
    setLoading(true);
    setError(null);
    setReloadKey((value) => value + 1);
  }, []);

  useEffect(() => {
    let active = true;
    const request = ++requestId.current;

    const fetchDashboard = async () => {
      try {
        const result = await dashboardApi.getOverview();

        if (!active || request !== requestId.current) return;

        setDashboard(result);
        setError(null);
      } catch (reason) {
        if (!active || request !== requestId.current) return;

        setError(
          reason instanceof Error
            ? reason.message
            : "دریافت اطلاعات داشبورد ناموفق بود.",
        );
      } finally {
        if (active && request === requestId.current) {
          setLoading(false);
        }
      }
    };

    void fetchDashboard();

    return () => {
      active = false;
    };
  }, [reloadKey]);

  return {
    dashboard,
    loading,
    error,
    refresh,
  };
}