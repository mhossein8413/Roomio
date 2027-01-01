import { apiClient } from "@/src/lib/api/client";

import { NOTIFICATION_ENDPOINTS } from "./constants";

import type {
  NotificationsResponse,
  UnreadCountResponse,
  MarkNotificationReadResponse,
  MarkAllNotificationsReadResponse,
  NotificationListParams,
} from "../types/notification.types";

export const notificationApi = {
  // دریافت فهرست اعلان‌ها
  async getNotifications(
    params: NotificationListParams = {}
  ): Promise<NotificationsResponse> {
    const { data } =
      await apiClient.get<NotificationsResponse>(
        NOTIFICATION_ENDPOINTS.list,
        {
          params: {
            page: params.page ?? 1,
            pageSize: params.pageSize ?? 20,
            unreadOnly: params.unreadOnly ?? false,
          },
        }
      );

    return data;
  },

  // دریافت تعداد اعلان‌های خوانده‌نشده
  async getUnreadCount(): Promise<UnreadCountResponse> {
    const { data } =
      await apiClient.get<UnreadCountResponse>(
        NOTIFICATION_ENDPOINTS.unreadCount
      );

    return data;
  },

  // خواندن یک اعلان
  async markAsRead(
    id: number
  ): Promise<MarkNotificationReadResponse> {
    const { data } =
      await apiClient.patch<MarkNotificationReadResponse>(
        NOTIFICATION_ENDPOINTS.read(id)
      );

    return data;
  },

  // خواندن تمام اعلان‌ها
  async markAllAsRead(): Promise<MarkAllNotificationsReadResponse> {
    const { data } =
      await apiClient.post<MarkAllNotificationsReadResponse>(
        NOTIFICATION_ENDPOINTS.readAll
      );

    return data;
  },
};