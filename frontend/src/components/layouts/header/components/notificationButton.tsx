"use client";

import { useState } from "react";

import {
  Bell,
  Check,
  CheckCheck,
  Loader2,
  Inbox,
  AlertCircle,
} from "lucide-react";

import { useNotifications } from "../hooks/useNotifications";

import type { StudentNotification } from "../types/notification.types";

function formatDate(value: string) {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "";
  }

  return new Intl.DateTimeFormat("fa-IR", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(date);
}

export default function NotificationButton() {
  const [open, setOpen] = useState(false);

  const {
    notifications,
    unreadCount,

    loading,
    markingAll,
    markingId,

    error,

    fetchNotifications,
    markAsRead,
    markAllAsRead,
  } = useNotifications();

  // باز و بسته کردن منو
const handleToggle = () => {
  setOpen((prev) => !prev);
};

  // خواندن یک اعلان
  const handleNotificationClick = (notification: StudentNotification) => {
    void markAsRead(notification);
  };

  return (
    <div className="relative">
      {/* Notification Button */}
      <button
        type="button"
        onClick={handleToggle}
        aria-label="اعلان‌ها"
        aria-expanded={open}
        className="
          relative flex h-10 w-10 shrink-0
          items-center justify-center
          rounded-xl border border-border
          bg-card text-muted-foreground
          transition-colors
          hover:bg-card-secondary hover:text-primary
        "
      >
        <Bell size={19} />

        {unreadCount > 0 && (
          <span
            className="
              absolute -right-1 -top-1
              flex h-[19px] min-w-[19px]
              items-center justify-center
              rounded-full border-2 border-card
              bg-red-500 px-1
              text-[9px] font-bold text-white
            "
          >
            {unreadCount > 99 ? "۹۹+" : unreadCount.toLocaleString("fa-IR")}
          </span>
        )}
      </button>

      {/* Notification Dropdown */}
      {open && (
        <>
          {/* Outside Click */}
          <button
            type="button"
            aria-label="بستن منوی اعلان‌ها"
            onClick={() => setOpen(false)}
            className="fixed inset-0 z-40 cursor-default"
          />

          <div
            dir="rtl"
            className="
              absolute left-0 top-12 z-50
              flex w-[340px]
              max-w-[calc(100vw-24px)]
              flex-col overflow-hidden
              rounded-2xl border border-border
              bg-card shadow-xl
            "
          >
            {/* Header */}
            <div className="flex items-center justify-between border-b border-border p-4">
              <div>
                <h3 className="text-sm font-bold text-foreground">اعلان‌ها</h3>

                <p className="mt-1 text-[11px] text-muted-foreground">
                  {unreadCount > 0
                    ? `${unreadCount.toLocaleString("fa-IR")} اعلان خوانده‌نشده`
                    : "همه اعلان‌ها خوانده شده‌اند"}
                </p>
              </div>

              <div className="flex items-center gap-2">
                {unreadCount > 0 && (
                  <button
                    type="button"
                    disabled={markingAll}
                    onClick={() => void markAllAsRead()}
                    className="
                      flex items-center gap-1
                      rounded-lg px-2 py-1.5
                      text-[10px] font-semibold
                      text-primary
                      transition-colors
                      hover:bg-primary/10
                      disabled:opacity-50
                    "
                  >
                    {markingAll ? (
                      <Loader2 size={13} className="animate-spin" />
                    ) : (
                      <CheckCheck size={13} />
                    )}
                    خواندن همه
                  </button>
                )}

                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  className="
                    rounded-lg px-2 py-1.5
                    text-[11px] text-muted-foreground
                    hover:bg-card-secondary
                  "
                >
                  بستن
                </button>
              </div>
            </div>

            {/* Content */}
            <div className="max-h-[380px] overflow-y-auto">
              {/* Loading */}
              {loading ? (
                <div className="flex flex-col items-center justify-center gap-3 py-12">
                  <Loader2 size={25} className="animate-spin text-primary" />

                  <span className="text-xs text-muted-foreground">
                    در حال دریافت اعلان‌ها...
                  </span>
                </div>
              ) : error ? (
                /* Error */
                <div className="flex flex-col items-center gap-3 px-4 py-10 text-center">
                  <AlertCircle size={28} className="text-red-500" />

                  <p className="text-xs text-muted-foreground">{error}</p>

                  <button
                    type="button"
                    onClick={() => void fetchNotifications()}
                    className="
                      rounded-lg bg-primary/10
                      px-4 py-2
                      text-xs font-semibold
                      text-primary
                      hover:bg-primary/20
                    "
                  >
                    تلاش مجدد
                  </button>
                </div>
              ) : notifications.length === 0 ? (
                /* Empty State */
                <div className="flex flex-col items-center gap-3 px-4 py-12 text-center">
                  <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10">
                    <Inbox size={23} className="text-primary" />
                  </div>

                  <div>
                    <p className="text-sm font-semibold text-foreground">
                      اعلان جدیدی ندارید
                    </p>

                    <p className="mt-1 text-[11px] text-muted-foreground">
                      در صورت ثبت اعلان جدید، اینجا نمایش داده می‌شود.
                    </p>
                  </div>
                </div>
              ) : (
                /* Notification List */
                <div className="divide-y divide-border">
                  {notifications.map((notification) => {
                    const unread =
                      notification.kind === "notification" &&
                      !notification.isRead;

                    return (
                      <button
                        key={`${notification.kind}-${notification.id}`}
                        type="button"
                        disabled={!unread || markingId === notification.id}
                        onClick={() => handleNotificationClick(notification)}
                        className={`
                          flex w-full items-start gap-3
                          p-4 text-right
                          transition-colors
                          ${
                            unread
                              ? "bg-primary/[0.035] hover:bg-primary/[0.08]"
                              : "bg-transparent hover:bg-card-secondary/50"
                          }
                        `}
                      >
                        {/* Icon */}
                        <div
                          className={`
                            mt-0.5 flex h-9 w-9 shrink-0
                            items-center justify-center
                            rounded-xl
                            ${
                              unread
                                ? "bg-primary/10 text-primary"
                                : "bg-card-secondary text-muted-foreground"
                            }
                          `}
                        >
                          {markingId === notification.id ? (
                            <Loader2 size={17} className="animate-spin" />
                          ) : unread ? (
                            <Bell size={17} />
                          ) : (
                            <Check size={17} />
                          )}
                        </div>

                        {/* Details */}
                        <div className="min-w-0 flex-1">
                          <div className="flex items-start justify-between gap-2">
                            <p
                              className={`
                                text-xs leading-6
                                ${
                                  unread
                                    ? "font-bold text-foreground"
                                    : "font-medium text-muted-foreground"
                                }
                              `}
                            >
                              {notification.title}
                            </p>

                            {unread && (
                              <span className="mt-2 h-2 w-2 shrink-0 rounded-full bg-primary" />
                            )}
                          </div>

                          <p className="mt-1 text-[11px] leading-6 text-muted-foreground">
                            {notification.body}
                          </p>

                          <div className="mt-2 flex flex-wrap items-center gap-2">
                            {notification.actorName && (
                              <span className="text-[10px] text-muted-foreground">
                                {notification.actorName}
                              </span>
                            )}

                            <span className="text-[10px] text-muted-foreground/70">
                              {formatDate(notification.createdAt)}
                            </span>
                          </div>
                        </div>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>

            {/* Footer */}
            {!loading && !error && notifications.length > 0 && (
              <div className="border-t border-border p-3 text-center">
                <p className="text-[10px] text-muted-foreground">
                  نمایش {notifications.length.toLocaleString("fa-IR")} اعلان
                  اخیر
                </p>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
