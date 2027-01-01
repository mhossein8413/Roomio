import type { RequestStatus, TransferRequest } from "../types/request.types";

export const requestStatusMeta: Record<
  RequestStatus,
  { label: string; className: string; description: string }
> = {
  waiting_student: {
    label: "در انتظار پاسخ دانشجو",
    className: "bg-amber-500/10 text-amber-600",
    description: "پس از موافقت دانشجوی مقصد، درخواست برای مدیریت ارسال می‌شود.",
  },
  pending_admin: {
    label: "در انتظار بررسی مدیریت",
    className: "bg-blue-500/10 text-blue-600",
    description: "موافقت اولیه انجام شده و درخواست برای تأیید نهایی ارسال شده است.",
  },
  pending: {
    label: "در انتظار بررسی",
    className: "bg-amber-500/10 text-amber-600",
    description: "درخواست در صف بررسی مدیریت قرار دارد.",
  },
  approved: {
    label: "تأیید شده",
    className: "bg-emerald-500/10 text-emerald-600",
    description: "درخواست جابه‌جایی تأیید شده است.",
  },
  rejected: {
    label: "رد شده",
    className: "bg-rose-500/10 text-rose-600",
    description: "درخواست جابه‌جایی تأیید نشده است.",
  },
  cancelled: {
    label: "لغو شده",
    className: "bg-card-secondary text-muted-foreground",
    description: "این درخواست توسط ثبت‌کننده لغو شده است.",
  },
};

export function getRequestCounts(requests: TransferRequest[]) {
  return {
    all: requests.length,
    sent: requests.filter((request) => request.direction === "sent").length,
    received: requests.filter((request) => request.direction === "received").length,
    waiting: requests.filter(
      (request) =>
        request.status === "waiting_student" ||
        request.status === "pending_admin" ||
        request.status === "pending",
    ).length,
  };
}
