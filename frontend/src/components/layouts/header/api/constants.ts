export const NOTIFICATION_ENDPOINTS = {
  list: "/accounts/api/v1/notifications/",

  unreadCount:
    "/accounts/api/v1/notifications/unread-count/",

  readAll:
    "/accounts/api/v1/notifications/read-all/",

  read: (id: number) =>
    `/accounts/api/v1/notifications/${id}/read/`,
} as const;