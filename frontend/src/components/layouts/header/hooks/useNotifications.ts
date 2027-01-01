
"use client";

import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import { notificationApi } from "../api/headerApi";

import type {
  StudentNotification,
} from "../types/notification.types";

interface UseNotificationsReturn {
  notifications: StudentNotification[];
  unreadCount: number;

  loading: boolean;
  markingAll: boolean;
  markingId: number | null;

  error: string | null;

  fetchNotifications: (force?: boolean) => Promise<void>;
  fetchUnreadCount: () => Promise<void>;

  markAsRead: (
    notification: StudentNotification
  ) => Promise<void>;

  markAllAsRead: () => Promise<void>;
}

function getErrorMessage(error: unknown): string {
  const err = error as {
    response?: {
      data?: {
        message?: string;
        detail?: string;
      };
    };
  };

  return (
    err.response?.data?.message ||
    err.response?.data?.detail ||
    (error instanceof Error
      ? error.message
      : "ارتباط با سرور با مشکل مواجه شد.")
  );
}

export function useNotifications(): UseNotificationsReturn {
  const [notifications, setNotifications] = useState<
    StudentNotification[]
  >([]);

  const [unreadCount, setUnreadCount] = useState(0);

  const [loading, setLoading] = useState(false);
  const [markingAll, setMarkingAll] = useState(false);

  const [markingId, setMarkingId] = useState<number | null>(
    null
  );

  const [error, setError] = useState<string | null>(null);

  const mountedRef = useRef(false);

  const listRequestRef = useRef(false);
  const unreadRequestRef = useRef(false);

  const listLoadedRef = useRef(false);

  const markingIdRef = useRef<number | null>(null);
  const markingAllRef = useRef(false);

  // دریافت تعداد اعلان‌های خوانده‌نشده
  const fetchUnreadCount = useCallback(async () => {
    if (unreadRequestRef.current) return;

    unreadRequestRef.current = true;

    try {
      const data = await notificationApi.getUnreadCount();

      if (!mountedRef.current) return;

      if (data.success) {
        setUnreadCount(data.unreadCount ?? 0);
      }
    } catch (error) {
      console.error(
        "Fetch unread notifications failed:",
        error
      );
    } finally {
      unreadRequestRef.current = false;
    }
  }, []);

  // دریافت فهرست اعلان‌ها
  const fetchNotifications = useCallback(
    async (force = false) => {
      if (listRequestRef.current) return;

      // جلوگیری از دریافت مجدد لیست در صورت دریافت موفق
      if (listLoadedRef.current && !force) return;

      listRequestRef.current = true;

      setLoading(true);
      setError(null);

      try {
        const data =
          await notificationApi.getNotifications({
            page: 1,
            pageSize: 20,
            unreadOnly: false,
          });

        if (!mountedRef.current) return;

        if (!data.success) {
          throw new Error(
            data.message || "دریافت اعلان‌ها ناموفق بود."
          );
        }

        setNotifications(data.notifications ?? []);

        setUnreadCount(data.unreadCount ?? 0);

        listLoadedRef.current = true;
      } catch (error) {
        if (mountedRef.current) {
          setError(getErrorMessage(error));
        }
      } finally {
        listRequestRef.current = false;

        if (mountedRef.current) {
          setLoading(false);
        }
      }
    },
    []
  );

  // دریافت خودکار اعلان‌ها هنگام ورود به پنل
useEffect(() => {
  mountedRef.current = true;

  // اجرای درخواست بعد از پایان اجرای effect
  void Promise.resolve().then(() => {
    if (mountedRef.current) {
      return fetchNotifications();
    }
  });

  return () => {
    mountedRef.current = false;
  };
}, [fetchNotifications]);

  // خواندن یک اعلان
  const markAsRead = useCallback(
    async (notification: StudentNotification) => {
      if (
        notification.kind !== "notification" ||
        notification.isRead ||
        markingIdRef.current !== null ||
        markingAllRef.current
      ) {
        return;
      }

      markingIdRef.current = notification.id;

      setMarkingId(notification.id);
      setError(null);

      try {
        const data = await notificationApi.markAsRead(
          notification.id
        );

        if (!mountedRef.current) return;

        if (!data.success) {
          throw new Error(
            data.message || "خواندن اعلان ناموفق بود."
          );
        }

        setNotifications((prev) =>
          prev.map((item) =>
            item.id === notification.id
              ? {
                  ...item,
                  isRead: true,
                  readAt:
                    data.readAt ?? new Date().toISOString(),
                }
              : item
          )
        );

        setUnreadCount((prev) =>
          Math.max(0, prev - 1)
        );
      } catch (error) {
        if (mountedRef.current) {
          setError(getErrorMessage(error));
        }
      } finally {
        markingIdRef.current = null;

        if (mountedRef.current) {
          setMarkingId(null);
        }
      }
    },
    []
  );

  // خواندن تمام اعلان‌ها
  const markAllAsRead = useCallback(async () => {
    if (
      markingAllRef.current ||
      markingIdRef.current !== null ||
      unreadCount === 0
    ) {
      return;
    }

    markingAllRef.current = true;

    setMarkingAll(true);
    setError(null);

    try {
      const data = await notificationApi.markAllAsRead();

      if (!mountedRef.current) return;

      if (!data.success) {
        throw new Error(
          data.message || "خواندن اعلان‌ها ناموفق بود."
        );
      }

      setNotifications((prev) =>
        prev.map((item) =>
          item.kind === "notification"
            ? {
                ...item,
                isRead: true,
                readAt:
                  item.readAt ?? new Date().toISOString(),
              }
            : item
        )
      );

      setUnreadCount(0);
    } catch (error) {
      if (mountedRef.current) {
        setError(getErrorMessage(error));
      }
    } finally {
      markingAllRef.current = false;

      if (mountedRef.current) {
        setMarkingAll(false);
      }
    }
  }, [unreadCount]);

  return {
    notifications,
    unreadCount,

    loading,
    markingAll,
    markingId,

    error,

    fetchNotifications,
    fetchUnreadCount,

    markAsRead,
    markAllAsRead,
  };
}
