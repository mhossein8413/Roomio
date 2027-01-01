export type NotificationKind = "notification" | "activity";

export interface StudentNotification {
  id: number;
  kind: NotificationKind;

  eventType: string;

  title: string;
  body: string;

  actorUserId: number | null;
  actorName: string | null;

  organizationId: number | null;

  entityType: string | null;
  entityId: number | null;

  payload: Record<string, unknown> | null;

  isRead: boolean;
  readAt: string | null;

  createdAt: string;
}

export interface NotificationsResponse {
  success: boolean;
  message: string;
  code: string;

  count: number;
  page: number;
  pageSize: number;
  totalPages: number;

  nextPage: number | null;
  previousPage: number | null;

  unreadCount: number;

  notifications: StudentNotification[];
}

export interface UnreadCountResponse {
  success: boolean;
  code: string;
  unreadCount: number;
}

export interface MarkNotificationReadResponse {
  success: boolean;
  message?: string;
  code?: string;
  readAt?: string;
}

export interface MarkAllNotificationsReadResponse {
  success: boolean;
  message?: string;
  code?: string;
}

export interface NotificationListParams {
  page?: number;
  pageSize?: number;
  unreadOnly?: boolean;
}