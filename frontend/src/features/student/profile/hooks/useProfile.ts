
"use client";

import { useCallback, useEffect, useState } from "react";
import { profileApi } from "../api/profileApi";
import type {
  ProfilePageData,
  ProfileUpdatePayload,
} from "../types/profile.types";
import { toPageData } from "../utils/hooks.utils";



export function useProfile() {
  const [profileData, setProfileData] =
    useState<ProfilePageData | null>(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await profileApi.getProfile();
      setProfileData(toPageData(response));
    } catch (e) {
      const message =
        e instanceof Error
          ? e.message
          : "دریافت پروفایل ناموفق بود.";

      setError(message);
      throw e;
    } finally {
      setLoading(false);
    }
  }, []);

  // Initial profile loading
  useEffect(() => {
    let active = true;

    const loadProfile = async () => {
      try {
        const response = await profileApi.getProfile();

        if (!active) return;

        setProfileData(toPageData(response));
        setError("");
      } catch (e) {
        if (!active) return;

        setError(
          e instanceof Error
            ? e.message
            : "دریافت پروفایل ناموفق بود."
        );
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    void loadProfile();

    return () => {
      active = false;
    };
  }, []);

  const updateProfile = useCallback(
    async (updates: ProfileUpdatePayload) => {
      setSaving(true);
      setError("");

      try {
        await profileApi.updateProfile({
          profile: {
            description: updates.description,
          },
          lifestyle: updates.lifestyle,
        });

        await refresh();
      } catch (e) {
        const message =
          e instanceof Error
            ? e.message
            : "ذخیره پروفایل ناموفق بود.";

        setError(message);
        throw e;
      } finally {
        setSaving(false);
      }
    },
    [refresh]
  );

  const updateAvatar = useCallback(
    async (file: File) => {
      if (
        !["image/jpeg", "image/png", "image/webp"].includes(file.type)
      ) {
        throw new Error(
          "فقط تصویر JPEG، PNG یا WebP مجاز است."
        );
      }

      if (file.size > 5 * 1024 * 1024) {
        throw new Error(
          "حجم تصویر نباید بیشتر از ۵ مگابایت باشد."
        );
      }

      setSaving(true);
      setError("");

      try {
        await profileApi.updateAvatar(file);
        await refresh();
      } catch (e) {
        const message =
          e instanceof Error
            ? e.message
            : "بارگذاری تصویر ناموفق بود.";

        setError(message);
        throw e;
      } finally {
        setSaving(false);
      }
    },
    [refresh]
  );

  return {
    profileData,
    completion: profileData?.completion ?? 0,
    loading,
    saving,
    error,
    refresh,
    updateProfile,
    updateAvatar,
  };
}
