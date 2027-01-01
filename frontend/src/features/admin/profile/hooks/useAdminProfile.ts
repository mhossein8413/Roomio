
"use client";

import { useCallback, useEffect, useState } from "react";

import { authApi } from "@/src/features/auth/api/authApi";
import type { AdminProfileData } from "../types/adminProfile.types";

type AdminProfileStatus = "loading" | "success" | "error";

interface UseAdminProfileReturn {
  profile: AdminProfileData | null;
  status: AdminProfileStatus;
  error: string | null;
  refetch: () => Promise<void>;
}

export function useAdminProfile(): UseAdminProfileReturn {
  const [profile, setProfile] = useState<AdminProfileData | null>(null);
  const [status, setStatus] = useState<AdminProfileStatus>("loading");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    const loadProfile = async () => {
      try {
        const response = await authApi.getMe();

        if (!response.success || !response.user) {
          throw new Error("دریافت اطلاعات پروفایل ناموفق بود.");
        }

        if (response.user.role !== "ORGANIZATION_ADMIN") {
          throw new Error("دسترسی به پروفایل مدیر سازمان مجاز نیست.");
        }

        if (cancelled) return;

        setProfile({
          user: response.user,
          organization:
            response.context?.organization_admin?.primary_organization ?? null,
        });

        setStatus("success");
        setError(null);
      } catch (err) {
        if (cancelled) return;

        setError(
          err instanceof Error
            ? err.message
            : "خطا در دریافت اطلاعات پروفایل"
        );

        setStatus("error");
      }
    };

    void loadProfile();

    return () => {
      cancelled = true;
    };
  }, []);

  const refetch = useCallback(async () => {
    setStatus("loading");
    setError(null);

    try {
      const response = await authApi.getMe();

      if (!response.success || !response.user) {
        throw new Error("دریافت اطلاعات پروفایل ناموفق بود.");
      }

      if (response.user.role !== "ORGANIZATION_ADMIN") {
        throw new Error("دسترسی به پروفایل مدیر سازمان مجاز نیست.");
      }

      setProfile({
        user: response.user,
        organization:
          response.context?.organization_admin?.primary_organization ?? null,
      });

      setStatus("success");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "خطا در دریافت اطلاعات پروفایل"
      );

      setStatus("error");
    }
  }, []);

  return {
    profile,
    status,
    error,
    refetch,
  };
}
